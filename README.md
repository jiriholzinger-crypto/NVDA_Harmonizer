# Harmonizer for NVDA

English | [Čeština](README.cs.md)

An add-on for the [NVDA](https://www.nvaccess.org/) screen reader that turns synthesizer speech into two-part and three-part harmonies, thirds and chords, places the voices in a spatial stereo environment and adds echo effects.

- 60 harmony presets, editor for up to six voices (interval, fine tuning, volume, position, delay, vibrato)
- 30 spatial environments (rooms, halls, church, cathedral, cave, binaural headphone space, voices circling around you)
- 31 echo effects, including echoes that rise in thirds or fifths on every repeat
- instant preview of changes, custom presets, keyboard shortcuts, Czech translation
- pure Python, NVDA 2024.1 to 2026.x (32-bit and 64-bit), no extra libraries

Author: Jiří Holzinger. License: GNU GPL version 2 or later (see `COPYING.txt`).

## Installation

Download `harmonizer-X.Y.Z.nvda-addon` from [Releases](../../releases) and open it while NVDA is running. After installation the original voice is used; the effects are turned on in NVDA menu › Preferences › Settings › Harmonizer or with these shortcuts:

| Shortcut | Action |
|---|---|
| NVDA+Alt+H | turn the harmonizer on / off |
| NVDA+Alt+J, NVDA+Alt+Shift+J | next / previous harmony |
| NVDA+Alt+K, NVDA+Alt+Shift+K | next / previous environment |
| NVDA+Alt+L, NVDA+Alt+Shift+L | next / previous echo |
| NVDA+Alt+Shift+H | report the current state |

## Repository layout

```
addon/                      add-on source (manifest, globalPlugins/harmonizer, locale/*/nvda.po)
buildTools/build.py         builds the package (no SCons or gettext needed, Python 3.8+ is enough)
buildTools/release.py       publishes a new version (manifest, commit, tag, push)
buildTools/docs.py          documentation templates (preset lists are filled in at build time)
buildTools/stubs/           stand-ins for NVDA modules used by the build and the tests
tests/run_tests.py          automatic tests (voice and echo pitch, original voice, presets, audio player hook)
.github/workflows/build.yml GitHub Actions: tests, build, release
build.bat / build.sh        build on Windows / Linux
test.bat / test.sh          run the tests
release.bat / release.sh    publish a version
```

## Building on your own computer

Windows: double-click `build.bat` (or run `build.bat --version 3.2`). Linux/macOS: `./build.sh`.

The output is in the `dist/` folder:

- `harmonizer-X.Y.Z.nvda-addon` – the installation package
- `harmonizer-X.Y.Z.nvda-addon.sha256` – checksum (for the Add-on Store)
- `harmonizer.pot` – template for translators

`--strict` makes the build fail when a string is missing in any translation.

Tests: `py -3 -m pip install numpy`, then `test.bat` (or `./test.sh`).

## Translations

Strings are written in English; translations are in `addon/locale/<language>/LC_MESSAGES/nvda.po`. To add a language, copy `dist/harmonizer.pot` to `addon/locale/<code>/LC_MESSAGES/nvda.po`, translate it (for example in Poedit) and build; the `.mo` file is created automatically. The add-on description shown in the Add-on Store and add-on manager is in `addon/locale/<code>/manifest.ini`.
