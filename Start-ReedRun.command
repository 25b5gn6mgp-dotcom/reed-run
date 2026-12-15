#!/bin/zsh
# Переходим в папку самого проекта независимо от того, откуда открыли файл.
cd -- "${0:A:h}" || exit 1
if [[ ! -x .venv/bin/python ]]; then
    print -u2 'Окружение не найдено. Команды установки находятся в README.md.'
    exit 1
fi
exec .venv/bin/python main.py "$@"
