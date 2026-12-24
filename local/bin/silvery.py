#!/usr/bin/env python3
"""silvery — переключатель цветовых тем LXQt (профили Silvery).

Профили:  $XDG_DATA_HOME/lxqt/themes/<Silvery ...>/lxqt.conf
Активный: $XDG_CONFIG_HOME/lxqt/lxqt.conf — перезаписывается на месте,
чтобы QFileSystemWatcher в запущенных компонентах LXQt увидел изменение.
"""

import argparse
import configparser
import os
import sys
from pathlib import Path

# Порядок от светлой к тёмной: короткое имя -> каталог профиля
THEMES = {
    "light":      "Silvery Light",
    "grey-light": "Silvery GreyLight",
    "grey-dark":  "Silvery GreyDark",
    "dark":       "Silvery Dark",
}
ORDER = list(THEMES)
FULL_TO_SHORT = {full: short for short, full in THEMES.items()}


def active_conf():
    base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / "lxqt" / "lxqt.conf"


def profile_conf(short):
    base = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local/share")
    return Path(base) / "lxqt" / "themes" / THEMES[short] / "lxqt.conf"


def read_theme(path):
    """Значение theme= из [General] INI-файла QSettings; None, если нет."""
    cp = configparser.ConfigParser(interpolation=None, strict=False)
    cp.optionxform = str  # не менять регистр ключей
    try:
        cp.read(path, encoding="utf-8")
    except (OSError, UnicodeDecodeError, configparser.Error):
        return None
    value = cp.get("General", "theme", fallback=None)
    if value is None:
        return None
    return value.strip().strip('"') or None


def current_full():
    return read_theme(active_conf())


def current_short():
    return FULL_TO_SHORT.get(current_full())


def die(msg):
    print(f"silvery: {msg}", file=sys.stderr)
    sys.exit(1)


def apply(short):
    src = profile_conf(short)
    if not src.is_file():
        die(f"нет профиля: {src}")
    full = THEMES[short]
    got = read_theme(src)
    if got != full:
        print(f"silvery: warning: в {src} theme={got!r}, ожидалось {full!r}",
              file=sys.stderr)
    dst = active_conf()
    dst.parent.mkdir(parents=True, exist_ok=True)
    data = src.read_bytes()
    with open(dst, "wb") as f:   # truncate+write: inode сохраняется
        f.write(data)
    print(short)


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="silvery",
        description="Switch LXQt color themes (Silvery profiles).",
        epilog="Order: light -> grey-light -> grey-dark -> dark. "
               "--next/--prev wrap around.",
    )
    parser.add_argument(
        'theme',
        nargs='?',
        choices=ORDER,
        help='Theme for use'
    )

    group = parser.add_mutually_exclusive_group()
    group.add_argument("--next", action="store_true", help="Switch to next darker theme")
    group.add_argument("--prev", action="store_true", help="Switch to next lighter theme")
    group.add_argument("--list", action="store_true", help="Show themes")
    group.add_argument("--current", action="store_true", help="Show current theme")

    args = parser.parse_args(argv)

    if args.theme and (args.next or args.prev or args.list or args.current):
        parser.error("theme cannot be combined with --next/--prev/--list/--current")

    if args.list:
        cur = current_short()
        for short in ORDER:
            mark = "*" if short == cur else " "
            print(f"{mark} {short:<10}  {THEMES[short]}")
        return 0

    if args.current:
        full = current_full()
        short = FULL_TO_SHORT.get(full)
        if short:
            print(short)
            return 0
        print(full or "unknown")   # чужая тема или конфига нет
        return 1

    if args.next or args.prev:
        cur = current_short()
        if cur is None:            # текущая тема не из профилей
            target = ORDER[-1] if args.next else ORDER[1]
            print(f"silvery: текущая тема не распознана, перехожу к {target}",
                  file=sys.stderr)
        else:
            i = ORDER.index(cur)

            step = 1 if args.next else -1 
            if args.next and i == len(ORDER) - 1:
                step = -1
            if args.prev and i == 0:
                step = 1

            target = ORDER[(i + step)]
    elif args.theme:
        target = args.theme
    else:
        parser.print_help()
        return 0

    apply(target)
    return 0


if __name__ == "__main__":
    sys.exit(main())