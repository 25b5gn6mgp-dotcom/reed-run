"""Сохранение сессий и локальная таблица лидеров."""

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import List
from uuid import uuid4

from .game import DIFFICULTIES, Game, State


@dataclass(frozen=True)
class LeaderboardEntry:
    """Лучший локальный результат одного игрока."""

    player: str
    score: int
    difficulty: str


def load_leaderboard(directory: Path) -> List[LeaderboardEntry]:
    """Читает историю, оставляет лучший результат на имя и сортирует по очкам."""
    # Ключ словаря — имя без учёта регистра, значение — лучший результат.
    best = {}
    for path in sorted(directory.glob("session-*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        # Пропускаем повреждённые записи, чтобы остальные результаты были доступны.
        if not isinstance(data, dict):
            continue
        player, score, difficulty = (data.get(key) for key in ("player", "score", "difficulty"))
        if not isinstance(player, str) or not player.strip() or not player.isprintable():
            continue
        if type(score) is not int or score < 0:
            continue
        if not isinstance(difficulty, str) or difficulty not in DIFFICULTIES:
            continue
        player = player.strip()
        key = player.casefold()
        if key not in best or score > best[key].score:
            best[key] = LeaderboardEntry(player, score, difficulty)
    # Минус перед очками задаёт сортировку от большего результата к меньшему.
    return sorted(best.values(), key=lambda entry: (-entry.score, entry.player.casefold()))


def save_result(game: Game, directory: Path) -> Path:
    """Атомарно сохраняет итог начатой сессии и возвращает путь к файлу."""
    if game.state is State.MENU:
        raise ValueError("Сессию из главного меню сохранять нельзя.")
    now = datetime.now(timezone.utc)
    result = {
        "player": game.options.player,
        "finished_at": now.isoformat(timespec="seconds"),
        "difficulty": game.options.difficulty,
        "speed": game.options.speed,
        "score": game.score,
        "attempts_total": game.options.starting_attempts,
        "attempts_left": game.attempts_left,
        "crossings": game.crossings,
        "safe_zones": game.safe_zones,
        "play_seconds": round(game.elapsed, 2),
        "outcome": game.state.value if game.state.finished else "quit",
    }
    directory.mkdir(parents=True, exist_ok=True)
    # У каждой сессии своё имя, поэтому старые результаты сохраняются.
    timestamp = now.strftime("%Y%m%dT%H%M%SZ")
    destination = directory / f"session-{timestamp}-{uuid4().hex}.json"
    # Готовый JSON появляется только после завершения записи временного файла.
    temporary = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", suffix=".tmp",
                                dir=directory, delete=False) as file:
            temporary = Path(file.name)
            json.dump(result, file, ensure_ascii=False, indent=2)
            file.write("\n")
        temporary.replace(destination)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return destination
