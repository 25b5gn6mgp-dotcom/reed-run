"""Проверка запуска Pygame, кнопок и сохранения при выходе."""

import json
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import pygame

from main import run
from reedrun.game import Game, Log, RunOptions, State
from reedrun.view import DIFFICULTY_BUTTONS, MENU_ACTION


class AppTests(unittest.TestCase):
    def test_menu_exit_does_not_record_session(self):
        game = Game(RunOptions())
        with TemporaryDirectory() as directory:
            with patch.dict(os.environ, {"SDL_VIDEODRIVER": "dummy", "SDL_AUDIODRIVER": "dummy"}):
                with patch("pygame.event.get", return_value=[pygame.event.Event(pygame.QUIT)]):
                    self.assertEqual(run(game, Path(directory)), 0)
            self.assertEqual(list(Path(directory).iterdir()), [])

    def test_click_start_pause_and_quit(self):
        game = Game(RunOptions())
        # Очередь состоит из кадров с конкретными вводами игрока.
        frames = [
            [],
            [pygame.event.Event(pygame.TEXTINPUT, text="Илья"),
             pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=DIFFICULTY_BUTTONS["hard"].center),
             pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=MENU_ACTION.center)],
            [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE)],
            [pygame.event.Event(pygame.QUIT)],
        ]
        with TemporaryDirectory() as directory:
            with patch.dict(os.environ, {"SDL_VIDEODRIVER": "dummy", "SDL_AUDIODRIVER": "dummy"}):
                with patch("pygame.event.get", side_effect=frames):
                    self.assertEqual(run(game, Path(directory)), 0)
            files = list(Path(directory).glob("session-*.json"))
            self.assertEqual(len(files), 1)
            result = json.loads(files[0].read_text(encoding="utf-8"))
            self.assertEqual(result["outcome"], "quit")
            self.assertEqual(result["player"], "Илья")
            self.assertEqual(result["difficulty"], "hard")
            self.assertEqual(result["attempts_total"], 2)
        self.assertIs(game.state, State.PAUSED)


    def test_empty_name_cannot_start_session(self):
        game = Game(RunOptions())
        # Очередь состоит из кадров с конкретными вводами игрока.
        frames = [
            [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)],
            [pygame.event.Event(pygame.QUIT)],
        ]
        with TemporaryDirectory() as directory:
            with patch.dict(os.environ, {"SDL_VIDEODRIVER": "dummy", "SDL_AUDIODRIVER": "dummy"}):
                with patch("pygame.event.get", side_effect=frames):
                    self.assertEqual(run(game, Path(directory)), 0)
            self.assertEqual(list(Path(directory).iterdir()), [])
        self.assertIs(game.state, State.MENU)


    def test_gameplay_saves_island_points_on_loss_and_returns_to_menu(self):
        game = Game(RunOptions(attempts=1))
        original_start = game.start

        def start_with_test_log(options):
            original_start(options)
            # Ставим одно бревно после острова для повторяемого сценария.
            game.logs = [Log(3, 5, 1, 0)]

        jump = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_UP)
        frames = [
            [pygame.event.Event(pygame.TEXTINPUT, text="Саша"),
             pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)],
            [jump], [jump], [jump], [jump],
            [jump],
            [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)],
            [pygame.event.Event(pygame.QUIT)],
        ]
        with TemporaryDirectory() as directory:
            driver = {"SDL_VIDEODRIVER": "dummy", "SDL_AUDIODRIVER": "dummy"}
            with patch.dict(os.environ, driver):
                with patch.object(game, "start", side_effect=start_with_test_log):
                    with patch("pygame.event.get", side_effect=frames):
                        self.assertEqual(run(game, Path(directory)), 0)
            files = list(Path(directory).glob("session-*.json"))
            self.assertEqual(len(files), 1)
            result = json.loads(files[0].read_text(encoding="utf-8"))
            self.assertEqual((result["player"], result["outcome"]), ("Саша", "lost"))
            self.assertEqual((result["score"], result["safe_zones"]), (200, 1))
        self.assertIs(game.state, State.MENU)
