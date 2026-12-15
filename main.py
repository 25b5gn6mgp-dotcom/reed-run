"""Точка входа Reed Run."""

import sys
from dataclasses import replace
from pathlib import Path

from reedrun.cli import parse_options
from reedrun.game import DIFFICULTIES, Game, State
from reedrun.results import load_leaderboard, save_result

RESULTS_DIR = Path(__file__).resolve().parent / "results"


def run(game: Game, results_dir: Path = RESULTS_DIR) -> int:
    """Запускает окно, обрабатывает события и сохраняет итоги сессий."""
    import pygame

    from reedrun.view import (
        ACTION, DIFFICULTY_BUTTONS, HEIGHT, LEADERBOARD_ROWS, MENU_ACTION, NAME_FIELD, WIDTH, GameView,
    )

    pygame.display.init()
    pygame.font.init()
    try:
        screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Reed Run — Камышовая переправа")
        view = GameView(screen)
        clock = pygame.time.Clock()
        # Каждая клавиша движения даёт смещение на одну клетку.
        moves = {
            pygame.K_LEFT: (-1, 0), pygame.K_a: (-1, 0),
            pygame.K_RIGHT: (1, 0), pygame.K_d: (1, 0),
            pygame.K_UP: (0, -1), pygame.K_w: (0, -1),
            pygame.K_DOWN: (0, 1), pygame.K_s: (0, 1),
        }
        difficulties = tuple(DIFFICULTIES)
        # Настройки меню применяются только после ввода имени и старта.
        draft = game.options
        name = "" if draft.player == "Игрок" else draft.player
        leaderboard = load_leaderboard(results_dir)
        leaderboard_offset = 0
        # TEXTINPUT передаёт ввод с текущей раскладки, включая кириллицу.
        pygame.key.set_text_input_rect(NAME_FIELD)
        pygame.key.start_text_input()

        saved = False
        status = ""
        running = True
        # Один проход цикла обрабатывает события, обновляет игру и рисует кадр.
        while running:
            seconds = min(clock.tick(60) / 1000, 0.05)
            active_at_frame_start = game.state is State.PLAYING
            retry_save = False
            for event in pygame.event.get():
                key = event.key if event.type == pygame.KEYDOWN else None
                click = (event.pos if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
                         else None)
                if event.type == pygame.QUIT or (key == pygame.K_q and game.state is not State.MENU):
                    running = False
                    break
                # Таблицу можно прокручивать в меню и на итоговом экране.
                if game.state is State.MENU or game.state.finished:
                    scroll = 0
                    if event.type == pygame.MOUSEWHEEL:
                        scroll = -event.y
                    elif key == pygame.K_PAGEUP:
                        scroll = -LEADERBOARD_ROWS
                    elif key == pygame.K_PAGEDOWN:
                        scroll = LEADERBOARD_ROWS
                    if scroll:
                        last_offset = max(0, len(leaderboard) - LEADERBOARD_ROWS)
                        leaderboard_offset = max(0, min(last_offset, leaderboard_offset + scroll))
                # Меню принимает текст имени и выбор сложности.
                if game.state is State.MENU:
                    if key == pygame.K_ESCAPE:
                        running = False
                        break
                    if event.type == pygame.TEXTINPUT:
                        name = (name + "".join(char for char in event.text if char.isprintable()))[:32]
                    elif key == pygame.K_BACKSPACE:
                        name = name[:-1]
                    elif key in (pygame.K_TAB, pygame.K_RIGHT, pygame.K_LEFT):
                        delta = -1 if key == pygame.K_LEFT else 1
                        index = (difficulties.index(draft.difficulty) + delta) % len(difficulties)
                        draft = replace(draft, difficulty=difficulties[index])
                    if click is not None:
                        for difficulty, rect in DIFFICULTY_BUTTONS.items():
                            if rect.collidepoint(click):
                                draft = replace(draft, difficulty=difficulty)
                                break
                    starts = key == pygame.K_RETURN or (click is not None and MENU_ACTION.collidepoint(click))
                    if starts and name.strip():
                        game.start(replace(draft, player=name.strip()))
                        pygame.key.stop_text_input()
                        saved = False
                        status = ""
                    continue

                # После старта Enter и пробел работают как кнопка экрана.
                activate = key in (pygame.K_RETURN, pygame.K_SPACE) or (
                    click is not None and ACTION.collidepoint(click)
                )
                retry_save = retry_save or activate
                if game.state.finished:
                    if saved and (activate or key == pygame.K_ESCAPE):
                        game.state = State.MENU
                        status = ""
                        pygame.key.start_text_input()
                elif key == pygame.K_ESCAPE or (activate and game.state is State.PAUSED):
                    game.toggle_pause()
                elif key in moves:
                    game.hop(*moves[key])

            # Таймер и брёвна продвигаются только в активной игре.
            if running and active_at_frame_start:
                game.update(seconds)
            # Каждая начатая сессия сохраняется один раз при поражении или выходе.
            if game.state is not State.MENU and not saved and (game.state.finished or not running):
                if not status or retry_save or not running:
                    try:
                        save_result(game, results_dir)
                    except OSError as error:
                        print(f"Не удалось сохранить результат: {error}", file=sys.stderr)
                        status = "Enter · повторить запись"
                    else:
                        saved = True
                        leaderboard = load_leaderboard(results_dir)
                        leaderboard_offset = 0
                        status = "Результат сохранён"
            if running:
                view.draw(game, status, name, draft, leaderboard, leaderboard_offset)
                pygame.display.flip()
        return 1 if game.state is not State.MENU and not saved else 0
    finally:
        pygame.quit()


def main() -> int:
    """Читает параметры запуска и передаёт управление игровому циклу."""
    return run(Game(parse_options()))


if __name__ == "__main__":
    raise SystemExit(main())
