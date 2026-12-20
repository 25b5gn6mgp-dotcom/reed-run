"""Проверки механики прыжков, столкновений и прохождения."""

import unittest

from reedrun.game import COLUMNS, LAST_ROW, Frog, Game, Log, RunOptions, State


class FrogTests(unittest.TestCase):
    def test_boundary_and_one_cell_step(self):
        frog = Frog(0, LAST_ROW)
        frog.hop(-1, 0)
        frog.hop(0, 1)
        self.assertEqual((frog.column, frog.row), (0, LAST_ROW))
        frog.hop(0, -1)
        self.assertEqual((frog.column, frog.row), (0, LAST_ROW - 1))
        with self.assertRaises(ValueError):
            frog.hop(1, 1)


class LogTests(unittest.TestCase):
    def test_wrap_and_collision_on_both_edges(self):
        log = Log(1, COLUMNS - 0.8, 1.5, 1.0)
        self.assertTrue(log.hits(Frog(0, 1)))
        self.assertTrue(log.hits(Frog(COLUMNS - 1, 1)))
        self.assertFalse(log.hits(Frog(0, 2)))
        log.advance(1.0)
        self.assertAlmostEqual(log.x, 0.2)
        self.assertFalse(log.hits(Frog(COLUMNS - 1, 1)))

    def test_leftward_wrap(self):
        log = Log(1, 0.25, 1.0, -1.0)
        log.advance(0.75)
        self.assertAlmostEqual(log.x, COLUMNS - 0.5)


class GameTests(unittest.TestCase):
    def setUp(self):
        self.game = Game(RunOptions())

    def test_menu_ignores_movement_and_time(self):
        self.game.hop(0, -1)
        self.game.update(1)
        self.assertEqual(self.game.frog.row, LAST_ROW)
        self.assertEqual(self.game.elapsed, 0)

    def test_pause_freezes_game_and_resume_moves_logs(self):
        self.game.start()
        initial_x = self.game.logs[0].x
        self.game.toggle_pause()
        self.game.update(1)
        self.game.hop(0, -1)
        self.assertEqual(self.game.frog.row, LAST_ROW)
        self.assertEqual(self.game.logs[0].x, initial_x)
        self.assertEqual(self.game.elapsed, 0)
        self.game.toggle_pause()
        self.game.update(0.2)
        self.assertNotEqual(self.game.logs[0].x, initial_x)
        self.assertAlmostEqual(self.game.elapsed, 0.2)

    def test_collision_on_hop_decrements_attempts(self):
        self.game.start()
        self.game.logs = [Log(7, 5, 1, 0)]
        self.game.hop(0, -1)
        self.assertEqual(self.game.attempts_left, 2)
        self.assertEqual(self.game.frog, Frog())

    def test_moving_log_hits_waiting_frog(self):
        self.game.start()
        self.game.frog = Frog(5, 7)
        self.game.logs = [Log(7, 3, 1, 2)]
        self.game.update(1)
        self.assertEqual(self.game.attempts_left, 2)
        self.assertEqual(self.game.frog, Frog())

    def test_island_checkpoint_and_loss(self):
        self.game.start()
        # Единственное бревно лежит сразу над островом.
        self.game.logs = [Log(3, 5, 1, 0)]
        for _ in range(4):
            self.game.hop(0, -1)
        self.assertEqual(self.game.checkpoint, 4)
        for remaining in (2, 1, 0):
            self.game.hop(0, -1)
            self.assertEqual(self.game.attempts_left, remaining)
            if remaining:
                self.assertEqual(self.game.frog.row, 4)
        self.assertIs(self.game.state, State.LOST)
        self.game.update(1)
        self.assertEqual(self.game.attempts_left, 0)

    def test_safe_zone_scores_once_even_after_leaving_and_returning(self):
        self.game.start()
        self.game.logs = []
        for _ in range(4):
            self.game.hop(0, -1)
        self.assertEqual((self.game.safe_zones, self.game.score), (1, 200))
        self.game.hop(0, 1)
        self.game.hop(0, -1)
        self.assertEqual((self.game.safe_zones, self.game.score), (1, 200))

    def test_scoring_for_every_difficulty(self):
        for difficulty, points in (("easy", 100), ("normal", 200), ("hard", 300)):
            with self.subTest(difficulty=difficulty):
                game = Game(RunOptions(difficulty=difficulty))
                game.start()
                game.logs = []
                for _ in range(4):
                    game.hop(0, -1)
                self.assertEqual(game.score, points)
                for _ in range(4):
                    game.hop(0, -1)
                self.assertEqual((game.crossings, game.safe_zones, game.score), (1, 2, points * 2))

    def test_crossings_continue_and_restart_resets_run(self):
        self.game.start()
        initial_velocity = abs(self.game.logs[0].velocity)
        for crossing in range(1, 9):
            # Убираем препятствия, чтобы проверить именно переход к новому полю.
            self.game.logs = []
            for _ in range(LAST_ROW):
                self.game.hop(0, -1)
            self.assertEqual((self.game.crossings, self.game.score), (crossing, crossing * 400))
            self.assertEqual(self.game.frog.row, LAST_ROW)
            self.assertGreater(abs(self.game.logs[0].velocity), initial_velocity)
            self.assertIs(self.game.state, State.PLAYING)
        self.game.start(RunOptions("Новый игрок", "hard"))
        self.assertEqual(self.game.options.player, "Новый игрок")
        self.assertEqual((self.game.score, self.game.elapsed, self.game.attempts_left), (0, 0, 2))
