#!/usr/bin/env python3
"""Генератор тем Openbox для Silvery из единой палитры (tools/generate.toml).

Создаёт для каждой темы:
  local/share/themes/<Тема>/openbox-3/themerc
  local/share/themes/<Тема>/openbox-3/*.xbm

Запуск:    python3 tools/generate.py [--config FILE] [--out DIR]
Проверка:  python3 tools/generate.py --check   # для CI: local/ == generate.toml
Зависимости: только стандартная библиотека (Python >= 3.11).
"""

import argparse
import re
import sys
from pathlib import Path
import tomllib

ROOT = Path(__file__).resolve().parent.parent
HEX = re.compile(r"^#[0-9a-f]{6}$")


def die(msg: str) -> None:
    sys.exit(f"generate: {msg}")


# ---------- операции с цветом ----------

def rgb(h: str) -> tuple[int, int, int]:
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))  # type: ignore


def hx(c) -> str:
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(v))) for v in c)


def mix(a: str, b: str, t: float) -> str:
    """Линейная смесь цветов: t=0 -> a, t=1 -> b."""
    return hx(x + (y - x) * t for x, y in zip(rgb(a), rgb(b)))


def scale(h: str, k: float) -> str:
    """Яркость k: 1.0 — без изменений, 0 — чёрный."""
    return mix(h, "#000000", 1 - k)


def contrast(h: str) -> str:
    r, g, b = rgb(h)
    return "#000000" if 0.2126 * r + 0.7152 * g + 0.0722 * b > 150 else "#ffffff"


# ---------- шаблон themerc ----------

THEMERC = """\
# Сгенерировано tools/generate.py из generate.toml — не править вручную.

# General
border.width: 1
window.client.padding.width: 0
window.client.padding.height: 0
window.handle.width: 0


# Titlebar
window.label.text.justify: center
padding.width: 3
padding.height: 3


# Active window
window.active.border.color: {border}
window.active.title.separator.color: {border}

window.active.title.bg: Flat Solid
window.active.title.bg.color: {title}

window.active.label.bg: Parentrelative
window.active.label.text.color: {label}
window.active.label.text.font: shadow=y:shadowtint=0:shadowoffset=1


# Active Window Buttons
window.active.button.unpressed.bg: Parentrelative
window.active.button.unpressed.image.color: {button}

window.active.button.hover.bg: Parentrelative
window.active.button.hover.image.color: {button_hover}

window.active.button.pressed.bg: Parentrelative
window.active.button.pressed.image.color: {button_pressed}

window.active.button.toggled.bg: Parentrelative
window.active.button.toggled.image.color: {button}

window.active.button.toggled.hover.bg: Parentrelative
window.active.button.toggled.hover.image.color: {button_hover}

window.active.button.disabled.bg: Parentrelative
window.active.button.disabled.image.color: {button_disabled}


# Inactive Window
window.inactive.border.color: {border}
window.inactive.title.separator.color: {border}

window.inactive.title.bg: Flat Solid
window.inactive.title.bg.color: {title}

window.inactive.label.bg: Parentrelative
window.inactive.label.text.color: {label_inactive}
window.inactive.label.text.font: shadow=y:shadowtint=0:shadowoffset=1


# Inactive Window Buttons
window.inactive.button.unpressed.bg: Parentrelative
window.inactive.button.unpressed.image.color: {button_inactive}

window.inactive.button.hover.bg: Parentrelative
window.inactive.button.hover.image.color: {button}

window.inactive.button.toggled.bg: Flat Parentrelative
window.inactive.button.toggled.image.color: {button_inactive}

window.inactive.button.disabled.bg: Parentrelative
window.inactive.button.disabled.image.color: {button_disabled}

window.inactive.button.pressed.bg: Parentrelative
window.inactive.button.pressed.image.color: {button_pressed}


# Menus
menu.border.width: 1
menu.border.color: {menu_border}

menu.title.bg: Flat Solid
menu.title.bg.color: {menu_bg}
menu.title.text.color: {menu_text}
menu.title.text.justify: Left

menu.items.bg: Flat Solid
menu.items.bg.color: {menu_bg}
menu.items.text.color: {menu_text}
menu.items.disabled.text.color: {menu_disabled}
menu.items.active.padding.height: 20

menu.items.active.bg: Flat Vertical Gradient Border
menu.items.active.bg.color: {select}
menu.items.active.bg.colorTo: {select_to}
menu.items.active.bg.border.color: {select_border}
menu.items.active.text.color: {select_text}

menu.items.active.disabled.text.color: {menu_disabled}

menu.separator.width: 1
menu.separator.color: {menu_separator}
menu.separator.padding.height: 4

menu.overlap.x: 2


# OSD (Alt+Tab, переключение рабочих столов)
osd.border.width: 8
osd.border.color: {osd_bg}

osd.bg: Flat Solid
osd.bg.color: {osd_bg}

osd.label.text.color: {osd_text}
osd.label.text.font: shadow=n
osd.inactive.label.text.font: shadow=n
osd.active.label.text.color: {osd_active}

osd.hilight.bg: Flat Solid
osd.hilight.bg.color: {select}

osd.unhilight.bg: Flat Solid
osd.unhilight.bg.color: {osd_text}
"""

# ---------- сборка ----------

def build(cfg: dict) -> dict[Path, bytes]:
    tpl = ROOT / "templates"
    prefix = cfg.get("prefix", "Silvery")
    files: dict[Path, bytes] = {}

    for key, theme in cfg.items():
        if key in ("prefix",):
            continue
        
        full = f"{prefix} {theme['name']}"
        mode = theme["mode"]
        pal = theme.get("palette", {})
        
        # Валидация палитры
        for k, v in pal.items():
            if not (isinstance(v, str) and HEX.match(v)):
                die(f"тема '{full}': '{k}' должен быть #rrggbb, получено {v!r}")

        # Вывод производных цветов декораций
        light = mode == "light"
        base_color = pal.get("base_color", "#ffffff")
        text_color = pal.get("text_color", "#1c1c1c")
        window_color = pal.get("window_color", "#eeeeee")
        window_text_color = pal.get("window_text_color", "#080808")
        highlight_color = pal.get("highlight_color", "#dadada")
        highlighted_text_color = pal.get("highlighted_text_color", "#000000")
        
        d = {
            "border":          mix(window_color, text_color, 0.25),    # Как будто вместо text_color д.. window_text_color
            "title":           window_color,
            #"title_to":       scale(window_color, 0.93 if light else 0.98),
            "label":           window_text_color,
            "label_inactive":  mix(window_text_color, window_color, 0.50),

            "button":          mix(window_text_color, window_color, 0.25),
            "button_inactive": mix(window_text_color, window_color, 0.50),
            "button_hover":    window_text_color,
            "button_pressed":  highlight_color,
            "button_disabled": mix(window_text_color, window_color, 0.65),

            "menu_bg":         pal.get("base_color", "#ffffff"),
            "menu_text":       pal.get("text_color", "#000000"),
            "menu_disabled":   mix(pal.get("text_color", "#000000"), pal.get("base_color", "#ffffff"), 0.60),
            "menu_border":     mix(pal.get("base_color", "#ffffff"), pal.get("text_color", "#000000"), 0.25),
            "menu_separator":  mix(pal.get("base_color", "#ffffff"), pal.get("text_color", "#000000"), 0.12),

            "select":          highlight_color,
            "select_to":       scale(highlight_color, 0.82),
            "select_border":   scale(highlight_color, 0.70),
            "select_text":     highlighted_text_color,

            "osd_bg":          "#000000",
            "osd_text":        "#585858",
            "osd_active":      "#fafafa",
            "shadow":          -50 if light else 0,
        }

        odir = Path("share/themes") / full / "openbox-3"
        files[odir / "themerc"] = THEMERC.format(**d).encode()

    return files


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="generate", description=__doc__.splitlines()[0])
    ap.add_argument("--config", type=Path, default=ROOT / "tools" / "generate.toml")
    ap.add_argument("--out", type=Path, default=ROOT / "local")
    ap.add_argument("--check", action="store_true",
                    help="не записывать; код 1, если файлы расходятся с generate.toml")
    a = ap.parse_args(argv)
    
    cfg = tomllib.loads(a.config.read_text(encoding="utf-8"))
    files = build(cfg)
    
    changed = []
    for rel, data in sorted(files.items()):
        dst = a.out / rel
        if dst.is_file() and dst.read_bytes() == data:
            continue
        changed.append(rel)
        if not a.check:
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(data)  # запись на месте: inode сохраняется

    if a.check:
        if changed:
            print("generate: расхождение с generate.toml:", file=sys.stderr)
            for f in changed:
                print(f"  {f}", file=sys.stderr)
            return 1
        print(f"generate: OK, {len(files)} файлов соответствуют generate.toml")
        return 0
        
    print(f"generate: тем — {len([k for k in cfg if k != 'prefix'])}, файлов — {len(files)}, "
          f"обновлено — {len(changed)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())