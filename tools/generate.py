#!/usr/bin/env python3
"""Генератор тем Silvery из единой палитры (palettes.toml).

Создаёт для каждой темы:
  local/share/themes/<Тема>/openbox-3/              themerc + кнопки *.xbm

Запуск:    python3 tools/generate.py [--config FILE] [--out DIR]
Проверка:  python3 tools/generate.py --check   # для CI: local/ == palettes.toml
Шаблоны:   templates/lxqt-panel.qss, templates/mainmenu.svg (плейсхолдер @TEXT@),
           templates/openbox-3/*.xbm — если существуют, имеют приоритет.
Зависимости: только стандартная библиотека (Python >= 3.11).
"""

import tomllib
