"""Проверки аргументов запуска."""

import io
import unittest
from contextlib import redirect_stderr

from reedrun.cli import parse_options
from reedrun.game import RunOptions


class OptionsTests(unittest.TestCase):
    def test_difficulty_defaults_and_overrides(self):
        self.assertEqual(parse_options([]), RunOptions())
        self.assertEqual(parse_options(["--difficulty", "easy"]).starting_attempts, 5)
        self.assertEqual(parse_options(["--difficulty", "hard"]).starting_attempts, 2)
        options = parse_options(["--player", " Илья ", "--difficulty", "hard",
                                 "--speed", "1.25", "--attempts", "4"])
        self.assertEqual(options, RunOptions("Илья", "hard", 1.25, 4))

    def test_invalid_inputs(self):
        for arguments in (["--player", " "], ["--speed", "nan"], ["--speed", "4"],
                          ["--attempts", "0"], ["--difficulty", "extreme"]):
            with self.subTest(arguments=arguments), redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as error:
                    parse_options(arguments)
                self.assertEqual(error.exception.code, 2)
