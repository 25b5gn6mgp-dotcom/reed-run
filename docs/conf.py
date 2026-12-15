"""Настройки сборки документации Sphinx."""

import sys
from pathlib import Path

# Добавляем корень проекта, чтобы Sphinx мог импортировать игровые модули.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

project = "Reed Run"
language = "ru"
extensions = ["sphinx.ext.autodoc"]
exclude_patterns = ["_build"]
html_theme = "alabaster"
autodoc_member_order = "bysource"
