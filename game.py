"""Правила переправы, движение брёвен и состояние игры."""

from dataclasses import dataclass
from enum import Enum
from math import isfinite
from typing import List, Optional, Tuple

# Координаты считаются от верхнего левого угла. Верхний берег имеет строку 0.
COLUMNS = 11
LAST_ROW = 8
CHECKPOINT_ROW = 4


@dataclass(frozen=True)
class Difficulty:
    """Параметры движения, попыток и награды за безопасную зону."""

    velocity: float
    attempts: int
    points: int
    label: str


DIFFICULTIES = {
    "easy": Difficulty(0.75, 5, 100, "Лёгкая"),
    "normal": Difficulty(1.0, 3, 200, "Обычная"),
    "hard": Difficulty(1.2, 2, 300, "Сложная"),
}

# Начала брёвен, длина в клетках и скорость для каждой полосы реки.
LANES = (
    (1, (0.1, 4.2, 8.0), 1.6, -1.15),
    (2, (1.2, 6.8), 2.0, 1.50),
    (3, (0.5, 4.6, 8.1), 1.5, -0.85),
    (5, (2.0, 7.5), 2.0, 0.95),
    (6, (0.0, 3.5, 7.2), 1.5, -1.25),
    (7, (2.1, 7.7), 1.7, 1.00),
)


class State(Enum):
    """Режим игры или итог прохождения."""

    MENU = "menu"
    PLAYING = "playing"
    PAUSED = "paused"
    LOST = "lost"

    @property
    def finished(self) -> bool:
        """Показывает, достигнут ли финал."""
        return self is State.LOST


@dataclass(frozen=True)
class RunOptions:
    """Имя игрока, сложность, множитель скорости и число попыток."""

    player: str = "Игрок"
    difficulty: str = "normal"
    speed: float = 1.0
    attempts: Optional[int] = None

    def __post_init__(self) -> None:
        """Проверяет ограничения, общие для CLI и игрового пакета."""
        if not self.player.strip() or len(self.player) > 32 or not self.player.isprintable():
            raise ValueError("Имя должно содержать от 1 до 32 печатных символов.")
        if self.difficulty not in DIFFICULTIES:
            raise ValueError("Неизвестный уровень сложности.")
        if not isfinite(self.speed) or not 0.5 <= self.speed <= 2.0:
            raise ValueError("Скорость должна быть от 0.5 до 2.0.")
        if self.attempts is not None and not 1 <= self.attempts <= 9:
            raise ValueError("Число попыток должно быть от 1 до 9.")

    @property
    def starting_attempts(self) -> int:
        """Возвращает заданное вручную или стандартное число попыток."""
        if self.attempts is None:
            return DIFFICULTIES[self.difficulty].attempts
        return self.attempts


@dataclass
class Frog:
    """Лягушка, занимающая одну из клеток поля."""

    column: int = COLUMNS // 2
    row: int = LAST_ROW

    def hop(self, dx: int, dy: int) -> None:
        """Делает один прыжок по горизонтали или вертикали внутри поля."""
        if (dx, dy) not in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            raise ValueError("Прыжок возможен на одну соседнюю клетку.")
        # Ограничиваем новую клетку границами поля.
        self.column = max(0, min(COLUMNS - 1, self.column + dx))
        self.row = max(0, min(LAST_ROW, self.row + dy))


@dataclass
class Log:
    """Бревно в одной полосе с циклическим движением."""

    row: int
    x: float
    length: float
    velocity: float

    def advance(self, seconds: float) -> None:
        """Обновляет положение начала бревна."""
        # Остаток от деления переносит бревно на противоположную сторону.
        self.x = (self.x + self.velocity * seconds) % COLUMNS

    def spans(self) -> List[Tuple[float, float]]:
        """Возвращает видимые отрезки бревна в пределах поля."""
        end = self.x + self.length
        spans = [(self.x, min(end, COLUMNS))]
        # Если конец вышел за правый край, часть бревна видна слева.
        if end > COLUMNS:
            spans.append((0.0, end - COLUMNS))
        return spans

    def hits(self, frog: Frog) -> bool:
        """Проверяет пересечение бревна с телом лягушки."""
        if self.row != frog.row:
            return False
        # Тело занимает центральную часть клетки.
        frog_left, frog_right = frog.column + 0.22, frog.column + 0.78
        return any(start < frog_right and end > frog_left for start, end in self.spans())


class Game:
    """Управляет бесконечной серией переправ с общей суммой попыток."""

    def __init__(self, options: RunOptions) -> None:
        """Открывает меню и готовит начальное поле."""
        self.options = options
        self._reset_run()
        self.state = State.MENU

    @property
    def score(self) -> int:
        """Начисляет очки за каждую впервые достигнутую безопасную зону."""
        return self.safe_zones * DIFFICULTIES[self.options.difficulty].points

    def _reset_run(self) -> None:
        # Счётчики относятся ко всей сессии и сбрасываются только при новом старте.
        self.crossings = 0
        self.safe_zones = 0
        self.attempts_left = self.options.starting_attempts
        self.elapsed = 0.0
        self._reset_board()

    def _reset_board(self) -> None:
        # Новая переправа сбрасывает положение лягушки и брёвен.
        self.checkpoint = LAST_ROW
        self.frog = Frog()
        difficulty_speed = DIFFICULTIES[self.options.difficulty].velocity
        # Скорость растёт первые пять переправ и потом остаётся на этом уровне.
        growth = min(self.crossings, 5) * 0.12
        speed = self.options.speed * difficulty_speed * (1 + growth)
        self.logs = [
            Log(row, (start + self.crossings * row * 0.31) % COLUMNS, length, velocity * speed)
            for row, starts, length, velocity in LANES
            for start in starts
        ]

    def start(self, options: Optional[RunOptions] = None) -> None:
        """Начинает новую сессию с первой переправы."""
        if options is not None:
            self.options = options
        self._reset_run()
        self.state = State.PLAYING

    def toggle_pause(self) -> None:
        """Ставит активную сессию на паузу или возобновляет её."""
        if self.state is State.PLAYING:
            self.state = State.PAUSED
        elif self.state is State.PAUSED:
            self.state = State.PLAYING

    def update(self, seconds: float) -> None:
        """Двигает брёвна и проверяет столкновения в активной сессии."""
        if self.state is not State.PLAYING:
            return
        self.elapsed += seconds
        for log in self.logs:
            log.advance(seconds)
        self._check_collision()

    def hop(self, dx: int, dy: int) -> None:
        """Обрабатывает прыжок, контрольную точку и финиш."""
        if self.state is not State.PLAYING:
            return
        self.frog.hop(dx, dy)
        # Дальний берег приносит очки и открывает следующую переправу.
        if self.frog.row == 0:
            self.safe_zones += 1
            self.crossings += 1
            self._reset_board()
        elif self.frog.row == CHECKPOINT_ROW:
            # Остров даёт очки только при первом посещении на этой переправе.
            if self.checkpoint != CHECKPOINT_ROW:
                self.safe_zones += 1
                self.checkpoint = CHECKPOINT_ROW
        else:
            self._check_collision()

    def _check_collision(self) -> None:
        if not any(log.hits(self.frog) for log in self.logs):
            return
        self.attempts_left -= 1
        if self.attempts_left == 0:
            self.state = State.LOST
        else:
            # После удара возвращаемся на ближайшую сохранённую безопасную зону.
            self.frog = Frog(row=self.checkpoint)
