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

Windows: double-click `build.bat` (or run `build.bat --version 1.4.0`). Linux/macOS: `./build.sh`.

The output is in the `dist/` folder:

- `harmonizer-X.Y.Z.nvda-addon` – the installation package
- `harmonizer-X.Y.Z.nvda-addon.sha256` – checksum (for the Add-on Store)
- `harmonizer.pot` – template for translators

`--strict` makes the build fail when a string is missing in any translation.

Tests: `py -3 -m pip install numpy`, then `test.bat` (or `./test.sh`).

## Publishing on GitHub

### One-time setup

1. Create an empty repository named `harmonizer` on GitHub.
2. In this folder:
   ```
   git init -b main
   git add .
   git commit -m "Harmonizer 1.3.0"
   git remote add origin https://github.com/USERNAME/harmonizer.git
   git push -u origin main
   git tag -a v1.3.0 -m "Harmonizer 1.3.0"
   git push origin v1.3.0
   ```
3. In the repository, leave Settings › Actions › General › Workflow permissions at the default; the workflow requests the permission to create releases itself.

### Every new version

1. Add a section `## 1.4.0` with the list of changes at the top of `changelog.md` and commit everything.
2. Run `release.bat 1.4.0` (or `./release.sh 1.4.0`). The script writes the version into the manifest, builds and tests the add-on, creates a commit and the tag `v1.4.0` and pushes them.
3. GitHub Actions runs the tests, builds the package and creates a **Release** with the `.nvda-addon`, its checksum and the notes from the changelog.

Every push and pull request is tested and built automatically; the finished package is attached to the run in the Actions tab (Artifacts). The *Run workflow* button builds a test package with any version number.

When the add-on is built on GitHub, the add-on URL in the manifest is set to the repository the workflow runs in.

### NVDA Add-on Store

After publishing a release, open the *Add-on registration* form at [nvaccess/addon-datastore](https://github.com/nvaccess/addon-datastore) (Issues › New issue) and enter the link to the `.nvda-addon` file from the release. The checksum is in the `.sha256` file and in the release notes.

## Translations

Strings are written in English; translations are in `addon/locale/<language>/LC_MESSAGES/nvda.po`. To add a language, copy `dist/harmonizer.pot` to `addon/locale/<code>/LC_MESSAGES/nvda.po`, translate it (for example in Poedit) and build; the `.mo` file is created automatically. The add-on description shown in the Add-on Store and add-on manager is in `addon/locale/<code>/manifest.ini`.
