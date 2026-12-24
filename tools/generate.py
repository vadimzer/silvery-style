#!/usr/bin/env python3
"""Генератор тем Silvery из единой палитры (/tools/generate.toml).

Создаёт для каждой темы:
  local/share/themes/<Тема>/openbox-3/              themerc

Запуск:    python3 tools/generate.py [--config FILE] [--out DIR]
Проверка:  python3 tools/generate.py --check   # для CI: local/ == palettes.toml
Зависимости: только стандартная библиотека (Python >= 3.11).
"""

import tomllib
