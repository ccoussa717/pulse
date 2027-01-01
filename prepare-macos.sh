#!/bin/sh
# Blood isolates native tools from CPATH and LIBRARY_PATH. Stage the Homebrew
# inputs inside the package, retaining the dylibs' original install names.
set -eu
cd "$(dirname "$0")"
ncurses=${1:-$(brew --prefix ncurses)}
sqlite=${2:-$(brew --prefix sqlite)}
mkdir -p vendor/include/ncursesw vendor/lib
cp -L "$ncurses"/include/ncursesw/*.h vendor/include/ncursesw/
cp -L "$sqlite/include/sqlite3.h" vendor/include/
cp -L "$ncurses/lib/libncursesw.dylib" "$sqlite/lib/libsqlite3.dylib" vendor/lib/
test -s vendor/include/ncursesw/curses.h
