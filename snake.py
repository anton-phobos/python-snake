"""
Snake game — "Изгиб Питона".
Классическая змейка, написанная с использованием ООП.

Запуск:
    python main.py

Требования:
    - pygame
"""

from __future__ import annotations

import random
import sys
from typing import List, Tuple

import pygame


# ----- Константы игры -----
SCREEN_WIDTH = 640
SCREEN_HEIGHT = 480
CELL_SIZE = 20

CELLS_X = SCREEN_WIDTH // CELL_SIZE  # 32
CELLS_Y = SCREEN_HEIGHT // CELL_SIZE  # 24

# Цвета (R, G, B)
BLACK = (0, 0, 0)
SNAKE_COLOR = (0, 255, 0)
APPLE_COLOR = (255, 0, 0)

FPS = 20  # ограничение скорости игры (tick)


# ----- Типы -----
Position = Tuple[int, int]


# ----- Базовый класс игровых объектов -----


class GameObject:
    """
    Базовый класс для игровых объектов.

    Атрибуты:
        position: позиция в пикселях (координата верхнего левого угла клетки)
        body_color: цвет объекта (RGB кортеж)
    """

    def __init__(self, position: Position, body_color: Tuple[int, int, int]):
        self.position: Position = position
        self.body_color = body_color

    def draw(self, surface: pygame.Surface) -> None:
        """
        Нарисовать объект на поверхности. Должен быть переопределён в дочерних классах.
        """
        pass


# ----- Класс яблока -----


class Apple(GameObject):
    """
    Яблоко — появляется в случайной клетке, хранит позицию.

    position — координаты верхнего левого угла клетки в пикселях.
    """

    def __init__(self):
        # временно позиция в центре, затем сгенерируем случайную
        super().__init__((SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2), APPLE_COLOR)
        self.randomize_position()

    def randomize_position(self, exclude: List[Position] = ()) -> None:
        """
        Поместить яблоко в случайную клетку игрового поля.
        Параметр exclude — список позиций (в пикселях), в которые яблоко не должно попадать
                        (например, позиции сегментов змейки).
        """
        # Переводим exclude в набор клеток для быстрого сравнения
        exclude_cells = {((x // CELL_SIZE), (y // CELL_SIZE)) for (x, y) in exclude}

        attempts = 0
        while True:
            attempts += 1
            cell_x = random.randrange(CELLS_X)
            cell_y = random.randrange(CELLS_Y)
            if (cell_x, cell_y) not in exclude_cells:
                self.position = (cell_x * CELL_SIZE, cell_y * CELL_SIZE)
                return
            # Защита от бесконечного цикла (теоретически не нужна при нормальных данных)
            if attempts > 1000:
                # в крайне редком случае просто примем любую позицию
                self.position = (cell_x * CELL_SIZE, cell_y * CELL_SIZE)
                return

    def draw(self, surface: pygame.Surface) -> None:
        """Отрисовать яблоко как заполненный квадрат одного CELL_SIZE."""
        rect = pygame.Rect(self.position[0], self.position[1], CELL_SIZE, CELL_SIZE)
        pygame.draw.rect(surface, self.body_color, rect)


# ----- Класс змейки -----


class Snake(GameObject):
    """
    Класс змейки.

    Атрибуты:
        length: текущая длина змейки (количество сегментов)
        positions: список позиций сегментов (каждая позиция — кортеж пикселей верхнего левого угла клетки)
                   positions[0] — голова.
        direction: текущее направление как кортеж смещения (dx, dy) в клетках
        next_direction: отложенное направление для применения (предотвращение разворота на 180 градусов)
    """

    # Направления как (dx, dy) в клетках (не в пикселях)
    DIR_UP = (0, -1)
    DIR_DOWN = (0, 1)
    DIR_LEFT = (-1, 0)
    DIR_RIGHT = (1, 0)

    def __init__(self):
        # стартовая позиция — центр игрового поля
        start_x = (CELLS_X // 2) * CELL_SIZE
        start_y = (CELLS_Y // 2) * CELL_SIZE
        super().__init__((start_x, start_y), SNAKE_COLOR)
        self.length: int = 1
        self.positions: List[Position] = [(start_x, start_y)]
        # по умолчанию движемся вправо
        self.direction = Snake.DIR_RIGHT
        self.next_direction = None  # type: ignore

    def get_head_position(self) -> Position:
        """Вернуть пиксельную позицию головы змейки."""
        return self.positions[0]

    def update_direction(self) -> None:
        """
        Применить next_direction к текущему направлению, если он допустим.
        Запрещено совершать разворот на 180 градусов.
        """
        if self.next_direction is None:
            return

        ndx, ndy = self.next_direction
        cdx, cdy = self.direction
        # Запрет на разворот: новое направление не должно быть обратным текущему
        if (ndx, ndy) == (-cdx, -cdy):
            # Игрок пытался развернуться — игнорируем
            self.next_direction = None
            return

        self.direction = (ndx, ndy)
        self.next_direction = None

    def set_direction(self, direction: Tuple[int, int]) -> None:
        """
        Установить желаемое следующее направление ходом игрока.
        Это не применяется сразу — применяется в update_direction.
        """
        self.next_direction = direction

    def move(self) -> None:
        """
        Сдвинуть змейку на одну клетку в направлении self.direction.
        Реализован перенос через границы (wrap-around).
        После перемещения длина списка positions может быть больше self.length;
        тогда удаляется последний (хвост).
        """
        dx, dy = self.direction
        head_x, head_y = self.get_head_position()
        # Переводим в координаты клеток
        head_cell_x = head_x // CELL_SIZE
        head_cell_y = head_y // CELL_SIZE

        new_cell_x = (head_cell_x + dx) % CELLS_X
        new_cell_y = (head_cell_y + dy) % CELLS_Y

        new_head = (new_cell_x * CELL_SIZE, new_cell_y * CELL_SIZE)
        # Вставляем новую голову в начало списка
        self.positions.insert(0, new_head)

        # Если текущая длина списка больше требуемой длины, удаляем хвост
        while len(self.positions) > self.length:
            self.positions.pop()

    def draw(self, surface: pygame.Surface) -> None:
        """Отрисовать все сегменты змейки."""
        for pos in self.positions:
            rect = pygame.Rect(pos[0], pos[1], CELL_SIZE, CELL_SIZE)
            pygame.draw.rect(surface, self.body_color, rect)

    def grow(self, amount: int = 1) -> None:
        """Увеличить длину змейки на amount сегментов."""
        if amount > 0:
            self.length += amount

    def check_self_collision(self) -> bool:
        """
        Проверить, пересекла ли голова тела змейки (самостолкновение).
        Возвращает True при столкновении.
        """
        head = self.get_head_position()
        # Если голова совпадает с любым другим сегментом (кроме индекса 0) — столкновение
        return head in self.positions[1:]

    def reset(self) -> None:
        """
        Сбросить змейку в начальное состояние (центр, длина 1, движение вправо).
        """
        start_x = (CELLS_X // 2) * CELL_SIZE
        start_y = (CELLS_Y // 2) * CELL_SIZE
        self.length = 1
        self.positions = [(start_x, start_y)]
        self.direction = Snake.DIR_RIGHT
        self.next_direction = None


# ----- Обработка нажатий клавиш -----


def handle_keys(snake: Snake) -> None:
    """
    Обработать все события нажатия клавиш и установить направление движения змейки.
    Принимает объект змейки и устанавливает его next_direction через set_direction.
    """
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()
        elif event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_UP, pygame.K_w):
                snake.set_direction(Snake.DIR_UP)
            elif event.key in (pygame.K_DOWN, pygame.K_s):
                snake.set_direction(Snake.DIR_DOWN)
            elif event.key in (pygame.K_LEFT, pygame.K_a):
                snake.set_direction(Snake.DIR_LEFT)
            elif event.key in (pygame.K_RIGHT, pygame.K_d):
                snake.set_direction(Snake.DIR_RIGHT)
            elif event.key == pygame.K_ESCAPE:
                pygame.quit()
                sys.exit()


# ----- Основная функция (игровой цикл) -----


def main() -> None:
    """Запустить игру. Инициализация Pygame, создание объектов и основной цикл."""
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption('Изгиб Питона — Snake')
    clock = pygame.time.Clock()

    # Создаём объекты
    snake = Snake()
    apple = Apple()

    # Установим начальную позицию яблока, не совпадающую со змейкой
    apple.randomize_position(exclude=snake.positions)

    # Основной цикл игры
    while True:
        clock.tick(FPS)

        # Обработка входных событий (кнопки)
        handle_keys(snake)

        # Применяем отложенное направление (если оно есть и допустимо)
        snake.update_direction()

        # Перед перемещением запомним хвост (для потенциальной "зачистки" если понадобилось)
        # Но мы тут полностью перерисовываем фон, так что это необязательно.

        # Переместим змейку
        snake.move()

        # Проверяем, съела ли змейка яблоко
        if snake.get_head_position() == apple.position:
            # Увеличим длину змейки и переместим яблоко
            snake.grow(1)
            # Сгенерируем новое яблоко в клетке, где нет сегментов змейки
            apple.randomize_position(exclude=snake.positions)

        # Проверим самостолкновение
        if snake.check_self_collision():
            # Сброс игры
            snake.reset()
            apple.randomize_position(exclude=snake.positions)

        # Отрисовка: заливаем фон, отрисовываем объекты
        screen.fill(BLACK)
        apple.draw(screen)
        snake.draw(screen)

        # Обновляем экран
        pygame.display.update()


if __name__ == '__main__':
    main()
