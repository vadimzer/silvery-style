#!/usr/bin/env bash
set -e # Останавливать скрипт при любой ошибке

SRC="$HOME/Source/silvery-style"

mkdir -p "$HOME/.local/bin"
cp -rf "$SRC/local/bin/"* "$HOME/.local/bin/"

mkdir -p "$HOME/.local/share/fonts"
cp -rf "$SRC/local/share/fonts/"* "$HOME/.local/share/fonts/"
fc-cache -f -v

mkdir -p "$HOME/.local/share/themes"
cp -rf "$SRC/local/share/themes/"* "$HOME/.local/share/themes/"

mkdir -p "$HOME/.local/share/lxqt/palettes"
cp -rf "$SRC/local/share/lxqt/palettes/"* "$HOME/.local/share/lxqt/palettes/"

mkdir -p "$HOME/.local/share/lxqt/themes"
cp -rf "$SRC/local/share/lxqt/themes/"* "$HOME/.local/share/lxqt/themes/"
