#!/bin/zsh
# Переходим в папку самого проекта независимо от того, откуда открыли файл.
cd -- "${0:A:h}" || exit 1
if [[ ! -x .venv/bin/python ]]; then
    print -u2 'Окружение не найдено. Команды установки находятся в README.md.'
    exit 1
fi

# При первом запуске устанавливаем Sphinx в окружение проекта.
if ! .venv/bin/python -c 'import sphinx' 2>/dev/null; then
    .venv/bin/python -m pip install --disable-pip-version-check --no-cache-dir \
        --retries 1 --timeout 8 -r requirements-docs.txt || exit 1
fi

# Собираем актуальную справку из исходников и открываем её в браузере.
.venv/bin/python -m sphinx -W -b html docs docs/_build/html || exit 1
exec open docs/_build/html/index.html
