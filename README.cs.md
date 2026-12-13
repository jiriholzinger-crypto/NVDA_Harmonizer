# Harmonizér pro NVDA

[English](README.md) | Čeština

Doplněk pro čtečku obrazovky [NVDA](https://www.nvaccess.org/), který z řeči syntézy udělá dvojhlasy, trojhlasy, tercie a akordy, umístí hlasy do prostorového stereo prostředí a přidá efekty ozvěny.

- 60 presetů harmonie, editor až šesti hlasů (interval, ladění, hlasitost, poloha, zpoždění, vibrato)
- 30 prostorových prostředí (místnosti, sály, kostel, katedrála, jeskyně, binaurální prostor pro sluchátka, kroužící hlasy)
- 31 efektů ozvěny včetně ozvěn, které při každém zopakování stoupají v terciích nebo kvintách
- okamžitý náhled změn, vlastní presety, klávesové zkratky, český překlad
- čistý Python, NVDA 2024.1 až 2026.x (32 i 64 bitů), bez dalších knihoven

Autor: Jiří Holzinger. Licence: GNU GPL verze 2 nebo novější (viz `COPYING.txt`).

## Instalace

Stáhněte `harmonizer-X.Y.Z.nvda-addon` z [Releases](../../releases) a otevřete ho se spuštěným NVDA. Po instalaci zní původní hlas; efekty se zapínají v NVDA menu › Možnosti › Nastavení › Harmonizér nebo zkratkami:

| Zkratka | Akce |
|---|---|
| NVDA+Alt+H | zapnout / vypnout harmonizér |
| NVDA+Alt+J, NVDA+Alt+Shift+J | další / předchozí harmonie |
| NVDA+Alt+K, NVDA+Alt+Shift+K | další / předchozí prostředí |
| NVDA+Alt+L, NVDA+Alt+Shift+L | další / předchozí ozvěna |
| NVDA+Alt+Shift+H | oznámit aktuální stav |

## Struktura repozitáře

```
addon/                      zdroj doplňku (manifest, globalPlugins/harmonizer, locale/*/nvda.po)
buildTools/build.py         sestavení balíčku (bez SCons a gettextu, stačí Python 3.8+)
buildTools/release.py       vydání nové verze (manifest, commit, tag, push)
buildTools/docs.py          šablony dokumentace (seznamy presetů se doplní při sestavení)
buildTools/stubs/           náhražky modulů NVDA pro sestavení a testy
tests/run_tests.py          automatické testy (výška hlasů a ozvěn, původní hlas, presety, napojení na přehrávač)
.github/workflows/build.yml GitHub Actions: testy, sestavení, release
build.bat / build.sh        sestavení na Windows / Linuxu
test.bat / test.sh          testy
release.bat / release.sh    vydání verze
```

## Sestavení na vlastním počítači

Windows: poklepejte na `build.bat` (nebo `build.bat --version 3.2`). Linux/macOS: `./build.sh`.

Výsledek je ve složce `dist/`:

- `harmonizer-X.Y.Z.nvda-addon` – instalační balíček
- `harmonizer-X.Y.Z.nvda-addon.sha256` – kontrolní součet (pro Add-on Store)
- `harmonizer.pot` – šablona pro překladatele

`--strict` ukončí sestavení chybou, když v některém překladu chybí řetězec.

Testy: `py -3 -m pip install numpy` a pak `test.bat` (nebo `./test.sh`).

## Překlady

Řetězce jsou v angličtině, překlady v `addon/locale/<jazyk>/LC_MESSAGES/nvda.po`. Nový jazyk: zkopírujte `dist/harmonizer.pot` do `addon/locale/<kód>/LC_MESSAGES/nvda.po`, přeložte (např. v Poeditu) a sestavte; `.mo` se vytvoří automaticky. Popis doplňku v Add-on manageru je v `addon/locale/<kód>/manifest.ini`.
