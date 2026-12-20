"""Отрисовка поля, счёта и экранов игры средствами Pygame."""

from typing import Optional, Sequence

import pygame

from .game import CHECKPOINT_ROW, COLUMNS, DIFFICULTIES, LAST_ROW, Game, RunOptions, State
from .results import LeaderboardEntry

WIDTH, HEIGHT = 936, 684
# Один шаг по модели игры соответствует 56 пикселям в окне.
TILE = 56
BOARD = pygame.Rect(26, 108, COLUMNS * TILE, (LAST_ROW + 1) * TILE)
SIDEBAR = pygame.Rect(664, 108, 246, BOARD.height)
LEADERBOARD_ROWS = 7
ACTION = pygame.Rect(BOARD.centerx - 142, BOARD.centery + 46, 284, 52)
MENU_BOX = pygame.Rect(BOARD.centerx - 256, BOARD.centery - 186, 512, 372)
NAME_FIELD = pygame.Rect(MENU_BOX.x + 28, MENU_BOX.y + 123, MENU_BOX.width - 56, 43)
MENU_ACTION = pygame.Rect(NAME_FIELD.x, MENU_BOX.y + 267, NAME_FIELD.width, 48)
DIFFICULTY_BUTTONS = {
    key: pygame.Rect(NAME_FIELD.x + index * 155, MENU_BOX.y + 193, 146, 55)
    for index, key in enumerate(DIFFICULTIES)
}

BACKGROUND = "#102423"
PANEL = "#172e2c"
BORDER = "#34504b"
TEXT = "#edf5df"
MUTED = "#adc2b9"
ACCENT = "#d8ef91"
INK = "#17271d"

STATE_TEXT = {
    State.PAUSED: ("Пауза", "Брёвна остановились.", "Продолжить"),
    State.LOST: ("Попытки закончились", "Результат этой сессии учтён в истории.", "В главное меню"),
}


class GameView:
    """Рисует игру в переданное окно."""

    def __init__(self, screen: pygame.Surface) -> None:
        """Создаёт шрифты и фон для игрового поля."""
        self.screen = screen
        family = ("arial", "dejavusans", "liberationsans")
        self.small = pygame.font.SysFont(family, 15)
        self.medium = pygame.font.SysFont(family, 18)
        self.bold = pygame.font.SysFont(family, 18, bold=True)
        self.large = pygame.font.SysFont(family, 34, bold=True)
        self.title = pygame.font.SysFont(family, 38, bold=True)
        self.board = pygame.Surface(BOARD.size)
        self.shade = pygame.Surface(BOARD.size, pygame.SRCALPHA)
        self.shade.fill((9, 22, 21, 178))
        # Неподвижный фон рисуем один раз, а брёвна и лягушку — каждый кадр.
        self.terrain = self._make_terrain()

    def _text(self, value, point, font, color=TEXT, center=False):
        surface = font.render(value, True, color)
        rect = surface.get_rect(center=point) if center else surface.get_rect(topleft=point)
        self.screen.blit(surface, rect)

    def _make_terrain(self) -> pygame.Surface:
        surface = pygame.Surface(BOARD.size)
        for row in range(LAST_ROW + 1):
            # Зелёные полосы — берега и остров, синие полосы — вода.
            y = row * TILE
            if row in (0, CHECKPOINT_ROW, LAST_ROW):
                color = "#42604a"
            else:
                color = ("#255052", "#29585a")[row % 2]
            pygame.draw.rect(surface, color, (0, y, BOARD.width, TILE))
            for column in range(COLUMNS):
                x = column * TILE
                pygame.draw.rect(surface, BORDER, (x, y, TILE, TILE), width=1)
        return surface

    def _draw_board(self, game: Game) -> None:
        self.board.blit(self.terrain, (0, 0))

        # Бревно может быть видно с двух краёв, поэтому берём его отрезки из модели.
        for log in game.logs:
            for start, end in log.spans():
                left = round(start * TILE)
                width = round(end * TILE) - left
                if width > 0:
                    body = pygame.Rect(left, log.row * TILE + 16, width, 24)
                    pygame.draw.rect(self.board, "#b57a51", body, border_radius=6)

        # Столбец и строка лягушки переводятся в координаты центра клетки.
        x = game.frog.column * TILE + TILE // 2
        y = game.frog.row * TILE + TILE // 2
        pygame.draw.circle(self.board, "#a8d578", (x, y), 15)
        for eye in (x - 6, x + 6):
            pygame.draw.circle(self.board, "#e3f1b4", (eye, y - 6), 5)
            pygame.draw.circle(self.board, INK, (eye, y - 7), 2)
        self.screen.blit(self.board, BOARD.topleft)

    def _label(self, value, width, font):
        # Длинное имя не должно заходить на соседнюю колонку с очками.
        if font.size(value)[0] <= width:
            return value
        while value and font.size(value + "…")[0] > width:
            value = value[:-1]
        return value + "…"

    def _draw_sidebar(self, game: Game, status: str, leaderboard: Sequence[LeaderboardEntry],
                      leaderboard_offset: int) -> None:
        panel = SIDEBAR
        pygame.draw.rect(self.screen, PANEL, panel, border_radius=14)
        pygame.draw.rect(self.screen, BORDER, panel, width=1, border_radius=14)
        x = panel.x + 20
        # На старте и после игры показываем рейтинг, во время игры — текущий счёт.
        if game.state is State.MENU or game.state.finished:
            self._text("Таблица лидеров", (x, 132), self.bold)
            if not leaderboard:
                self._text("Результаты появятся", (x, 175), self.medium, MUTED)
                self._text("после первой игры.", (x, 200), self.medium, MUTED)
            visible_entries = leaderboard[leaderboard_offset:leaderboard_offset + LEADERBOARD_ROWS]
            for row, entry in enumerate(visible_entries):
                index = leaderboard_offset + row + 1
                y = 161 + row * 51
                rank = f"{index:02d}"
                self._text(rank, (x, y + 8), self.small, ACCENT)
                self._text(self._label(entry.player, 116, self.bold), (x + 30, y + 3), self.bold)
                level = DIFFICULTIES[entry.difficulty].label
                self._text(level, (x + 30, y + 25), self.small, MUTED)
                score = self.bold.render(self._label(str(entry.score), 57, self.bold), True, ACCENT)
                self.screen.blit(score, score.get_rect(topright=(panel.right - 20, y + 3)))
            if len(leaderboard) > LEADERBOARD_ROWS:
                first = leaderboard_offset + 1
                last = leaderboard_offset + len(visible_entries)
                self._text(f"{first}–{last} из {len(leaderboard)}  ·  PgUp / PgDn",
                           (x, 535), self.small, MUTED)
        else:
            self._text("ПЕРЕПРАВА", (x, 131), self.small, MUTED)
            self._text(str(game.crossings + 1), (x, 151), self.large)
            self._text("ОЧКИ", (x, 216), self.small, MUTED)
            self._text(str(game.score), (x, 235), self.large, ACCENT)
            self._text("ПОПЫТКИ", (x, 300), self.small, MUTED)
            self._text(str(game.attempts_left), (x, 320), self.large)
            pygame.draw.line(self.screen, BORDER, (x, 384), (panel.right - 20, 384))
            self._text("Стрелки / WASD", (x, 405), self.medium)
            self._text("Esc · пауза", (x, 440), self.medium)
            self._text("Q · выход", (x, 475), self.medium)
        if status:
            self._text(status, (x, panel.bottom - 38), self.small, ACCENT)

    def _draw_menu(self, name: str, options: RunOptions) -> None:
        self.screen.blit(self.shade, BOARD.topleft)
        box = MENU_BOX
        pygame.draw.rect(self.screen, BACKGROUND, box, border_radius=18)
        pygame.draw.rect(self.screen, BORDER, box, width=1, border_radius=18)
        x = NAME_FIELD.x
        self._text("Камышовая переправа", (x, box.y + 24), self.large)
        self._text("Уворачивайся от брёвен и поднимайся выше.", (x, box.y + 69), self.medium, MUTED)
        self._text("Имя игрока", (x, box.y + 101), self.small, MUTED)
        pygame.draw.rect(self.screen, PANEL, NAME_FIELD, border_radius=8)
        pygame.draw.rect(self.screen, ACCENT, NAME_FIELD, width=1, border_radius=8)
        self._text(self._label(name, NAME_FIELD.width - 26, self.medium) if name else "Введи имя",
                   (x + 13, NAME_FIELD.y + 11), self.medium, TEXT if name else MUTED)
        self._text("Сложность  ·  очки за безопасную зону", (x, box.y + 174), self.small, MUTED)
        # Подсветка показывает, какая сложность будет применена при старте.
        for key, rect in DIFFICULTY_BUTTONS.items():
            selected = key == options.difficulty
            difficulty = DIFFICULTIES[key]
            pygame.draw.rect(self.screen, "#34483a" if selected else PANEL, rect, border_radius=8)
            pygame.draw.rect(self.screen, ACCENT if selected else BORDER, rect, width=1, border_radius=8)
            self._text(difficulty.label, (rect.centerx, rect.y + 17), self.bold, center=True)
            self._text(f"+{difficulty.points}", (rect.centerx, rect.y + 40), self.small, ACCENT, center=True)
        enabled = bool(name.strip())
        pygame.draw.rect(self.screen, ACCENT if enabled else "#42534a", MENU_ACTION, border_radius=8)
        self._text("Начать переправу", MENU_ACTION.center, self.bold,
                   INK if enabled else TEXT, center=True)
        self._text("Tab · сложность     Enter · старт", (box.centerx, box.y + 339),
                   self.small, MUTED, center=True)

    def _draw_overlay(self, game: Game) -> None:
        self.screen.blit(self.shade, BOARD.topleft)
        box = pygame.Rect(BOARD.centerx - 252, BOARD.centery - 134, 504, 268)
        pygame.draw.rect(self.screen, BACKGROUND, box, border_radius=18)
        pygame.draw.rect(self.screen, BORDER, box, width=1, border_radius=18)
        title, detail, button = STATE_TEXT[game.state]
        if game.state.finished:
            detail = f"Очки за эту сессию  ·  {game.score}"
        self._text(title, (box.centerx, box.y + 57), self.large, center=True)
        self._text(detail, (box.centerx, box.y + 111), self.medium, MUTED, center=True)
        hovered = ACTION.collidepoint(pygame.mouse.get_pos())
        pygame.draw.rect(self.screen, "#ecfab5" if hovered else ACCENT, ACTION, border_radius=9)
        self._text(button, ACTION.center, self.bold, INK, center=True)
        self._text("Enter / пробел", (box.centerx, box.bottom - 19), self.small, MUTED, center=True)

    def draw(self, game: Game, status: str = "", name: str = "",
             draft: Optional[RunOptions] = None,
             leaderboard: Sequence[LeaderboardEntry] = (), leaderboard_offset: int = 0) -> None:
        """Рисует поле и текущий экран, включая паузу и итог сессии."""
        self.screen.fill(BACKGROUND)
        self._text("Reed Run", (26, 23), self.title)
        if game.state is not State.MENU:
            player = self._label(game.options.player, 440, self.medium)
            difficulty = DIFFICULTIES[game.options.difficulty].label
            label = self.medium.render(f"{player}  ·  {difficulty}", True, MUTED)
            self.screen.blit(label, label.get_rect(topright=(WIDTH - 26, 45)))
        self._draw_board(game)
        self._draw_sidebar(game, status, leaderboard, leaderboard_offset)
        self._text("Камышовый остров в центре сохраняет точку возврата.",
                   (26, HEIGHT - 46), self.small, MUTED)
        if game.state is State.MENU:
            self._draw_menu(name, draft or game.options)
        elif game.state is not State.PLAYING:
            self._draw_overlay(game)
