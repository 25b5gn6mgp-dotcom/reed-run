"""Разбор аргументов запуска."""

import argparse
from typing import Optional, Sequence

from .game import DIFFICULTIES, RunOptions


def parse_options(argv: Optional[Sequence[str]] = None) -> RunOptions:
    """Возвращает настройки сессии или показывает причину ошибки ввода."""
    # argparse разбирает флаги и показывает встроенную справку по --help.
    parser = argparse.ArgumentParser(description="Reed Run — Камышовая переправа")
    parser.add_argument("--player", default="Игрок", help="имя игрока")
    parser.add_argument("--difficulty", choices=DIFFICULTIES, default="normal",
                        help="сложность игры (по умолчанию normal)")
    parser.add_argument("--speed", type=float, default=1.0,
                        help="множитель скорости брёвен (0.5–2.0)")
    parser.add_argument("--attempts", type=int,
                        help="число попыток (1–9, по умолчанию зависит от сложности)")
    args = parser.parse_args(argv)
    # RunOptions проверяет имя и диапазоны чисел после разбора командной строки.
    try:
        return RunOptions(args.player.strip(), args.difficulty, args.speed, args.attempts)
    except ValueError as error:
        parser.error(str(error))
