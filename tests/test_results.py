"""Проверки файлов результатов и таблицы лидеров."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from reedrun.game import Game, Log, RunOptions
from reedrun.results import load_leaderboard, save_result


class ResultTests(unittest.TestCase):
    def test_session_files_are_valid_and_do_not_overwrite(self):
        game = Game(RunOptions("Илья"))
        game.start()
        game.update(0.5)
        with TemporaryDirectory() as directory:
            results = Path(directory) / "results"
            first = save_result(game, results)
            second = save_result(game, results)
            self.assertNotEqual(first, second)
            self.assertEqual(sorted(results.iterdir()), sorted([first, second]))
            data = json.loads(first.read_text(encoding="utf-8"))
        self.assertEqual(data["player"], "Илья")
        self.assertEqual(data["play_seconds"], 0.5)
        self.assertEqual(data["outcome"], "quit")
        self.assertEqual(data["attempts_left"], 3)
        self.assertEqual(data["safe_zones"], 0)
        self.assertTrue(data["finished_at"].endswith("+00:00"))

    def test_finished_game_records_loss(self):
        game = Game(RunOptions(attempts=1))
        game.start()
        game.logs = [Log(7, 5, 1, 0)]
        game.hop(0, -1)
        with TemporaryDirectory() as directory:
            data = json.loads(save_result(game, Path(directory)).read_text(encoding="utf-8"))
        self.assertEqual(data["outcome"], "lost")
        self.assertEqual(data["attempts_left"], 0)

    def test_menu_does_not_create_results(self):
        with TemporaryDirectory() as directory:
            results = Path(directory) / "results"
            with self.assertRaises(ValueError):
                save_result(Game(RunOptions()), results)
            self.assertFalse(results.exists())

    def test_leaderboard_uses_best_score_and_ignores_examples_and_bad_files(self):
        # Две записи одного игрока, одинаковые очки и файлы, которые надо пропустить.
        records = (
            ("session-1.json", "Лена", 300, "hard"),
            ("session-2.json", "лена", 100, "easy"),
            ("session-3.json", "Илья", 400, "normal"),
            ("session-4.json", "Катя", 300, "hard"),
            ("session-5.json", "Миша", True, "easy"),
            ("example-high.json", "Демо", 5000, "hard"),
        )
        with TemporaryDirectory() as directory:
            root = Path(directory)
            for filename, player, score, difficulty in records:
                row = {"player": player, "score": score, "difficulty": difficulty}
                (root / filename).write_text(json.dumps(row), encoding="utf-8")
            (root / "session-bad.json").write_text("{", encoding="utf-8")
            (root / "session-bad-level.json").write_text(
                '{"player":"Bad","score":2000,"difficulty":[]}', encoding="utf-8"
            )
            ranking = [(entry.player, entry.score) for entry in load_leaderboard(root)]
        self.assertEqual(ranking, [("Илья", 400), ("Катя", 300), ("Лена", 300)])
