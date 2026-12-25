#!/usr/bin/env python3
"""silvery — переключатель цветовых тем LXQt и Openbox (профили Silvery).

Профили:  $XDG_DATA_HOME/lxqt/themes/<Silvery ...>/lxqt.conf
Активный: $XDG_CONFIG_HOME/lxqt/lxqt.conf — перезаписывается на месте,
чтобы QFileSystemWatcher в запущенных компонентах LXQt увидел изменение.
Openbox:  имя темы в <theme><name> его rc.xml (в сессии LXQt — lxqt-rc.xml),
затем openbox --reconfigure.
"""

import argparse
import configparser
import os
import re
import subprocess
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


def openbox_rc():
    """Конфиг работающего Openbox: --config-file из cmdline, иначе стандартный."""
    base = Path(os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")) / "openbox"
    for cmdline in Path("/proc").glob("[0-9]*/cmdline"):
        try:
            args = cmdline.read_bytes().split(b"\0")
        except OSError:
            continue
        if not args or Path(os.fsdecode(args[0])).name != "openbox":
            continue
        for i, arg in enumerate(args[:-1]):
            if arg == b"--config-file":
                return Path(os.fsdecode(args[i + 1]))
        return base / "rc.xml"          # запущен без --config-file
    for name in ("lxqt-rc.xml", "rc.xml"):   # не запущен: порядок для сессии LXQt
        if (base / name).is_file():
            return base / name
    return None


def apply_openbox(full):
    rc = openbox_rc()
    if rc is None or not rc.is_file():
        print("silvery: warning: конфиг Openbox не найден, пропускаю",
              file=sys.stderr)
        return
    xml = rc.read_text(encoding="utf-8")
    block = re.search(r"<theme>.*?</theme>", xml, re.DOTALL)
    if block is None:
        print(f"silvery: warning: нет секции <theme> в {rc}", file=sys.stderr)
        return
    new_block, n = re.subn(r"<name>.*?</name>",
                           lambda m: f"<name>{full}</name>",
                           block.group(0), count=1, flags=re.DOTALL)
    if n == 0:
        print(f"silvery: warning: нет <name> в секции <theme> файла {rc}",
              file=sys.stderr)
        return
    if new_block == block.group(0):
        return                          # уже эта тема
    xml = xml[:block.start()] + new_block + xml[block.end():]
    with open(rc, "w", encoding="utf-8") as f:   # truncate+write: inode сохраняется
        f.write(xml)
    try:
        subprocess.run(["openbox", "--reconfigure"], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    except FileNotFoundError:
        print("silvery: warning: openbox не найден в PATH", file=sys.stderr)
    except subprocess.CalledProcessError as e:
        err = (e.stderr or b"").decode(errors="replace").strip()
        print(f"silvery: warning: openbox --reconfigure: {err}", file=sys.stderr)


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
    apply_openbox(full)
    print(short)


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="silvery",
        description="Switch LXQt and Openbox color themes (Silvery profiles).",
        epilog="Order: light -> grey-light -> grey-dark -> dark. "
            "--next/--prev stop at the ends.",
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
            target = "grey-dark" if args.next else "grey-light"
            print(f"silvery: текущая тема не распознана, перехожу к {target}",
                  file=sys.stderr)
        else:
            i = ORDER.index(cur)

            step = 1 if args.next else -1
            if args.next and i == len(ORDER) - 1:
                step = 0
            if args.prev and i == 0:
                step = 0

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