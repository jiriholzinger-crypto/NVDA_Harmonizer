# -*- coding: UTF-8 -*-
"""Documentation templates (doc/<lang>/readme.html). Lists of presets are filled in by build.py."""

# Placeholders: __VERSION__, then %d/%s pairs: harmonies, environments, echoes
CS_DOC = """<!DOCTYPE html>
<html lang="cs"><head><meta charset="utf-8"><title>Harmonizér pro NVDA</title></head><body>
<h1>Harmonizér pro NVDA</h1>
<p>Verze __VERSION__, autor Jiří Holzinger, licence GNU GPL verze 2 nebo novější.</p>
<p>Harmonizér udělá z řeči NVDA dvojhlasy, trojhlasy, tercie, sexty, kvinty i celé akordy a umístí hlasy do stereofonního prostoru – od suchého širokého sterea přes místnosti, sály, kostel a katedrálu až po jeskyni, ozvěny v horách, binaurální prostor pro sluchátka nebo hlasy, které kolem vás krouží.</p>

<h2>Jak to funguje</h2>
<p>Každý hlas je kopie řeči syntézy posunutá o zvolený interval (posun výšky s hledáním periody hlasu, takže výška sedí přesně a nevzniká drnčení). Hlasy se rozmístí do sterea a pak projdou zvoleným prostředím: rané odrazy od stěn, stereo dozvuk, ozvěna nebo ping-pong ozvěna, dolní propust a šíře sterea.</p>
<p>Doplněk pracuje se všemi syntézami, které hrají přes zvukový výstup NVDA: eSpeak NG, Windows OneCore, SAPI 5 v aktuálních verzích NVDA, RHVoice a většina syntéz z doplňků. Je napsaný v čistém Pythonu, funguje ve 32bitovém i 64bitovém NVDA (2024.1 až 2026.x) a nepotřebuje žádné další knihovny. Spotřeba procesoru je podle počtu hlasů a prostředí zhruba 3 až 20 procent jednoho jádra jen v době, kdy NVDA mluví.</p>
<p>Po instalaci je nastaven <b>původní hlas</b> (preset „Jen původní hlas“ a prostředí „Bez prostoru“). V tomto stavu doplněk zvuk vůbec nemění a nepřidává žádné zpoždění – řeč zní přesně jako bez něj. Efekt zapnete výběrem jiného presetu v nastavení nebo zkratkami NVDA+Alt+J a NVDA+Alt+K.</p>
<p>Po načtení doplňku se syntéza jednou znovu spustí (krátké přerušení řeči při startu NVDA), aby se její výstup otevřel ve stereu.</p>

<h2>Klávesové zkratky</h2>
<ul>
<li><b>NVDA+Alt+H</b> – zapne nebo vypne harmonizér</li>
<li><b>NVDA+Alt+J</b> / <b>NVDA+Alt+Shift+J</b> – další / předchozí preset harmonie</li>
<li><b>NVDA+Alt+K</b> / <b>NVDA+Alt+Shift+K</b> – další / předchozí prostorové prostředí</li>
<li><b>NVDA+Alt+L</b> / <b>NVDA+Alt+Shift+L</b> – další / předchozí efekt ozvěny</li>
<li><b>NVDA+Alt+Shift+H</b> – oznámí stav, harmonii, prostředí a ozvěnu</li>
<li>Otevření nastavení harmonizéru – bez výchozí zkratky, lze přiřadit</li>
</ul>
<p>Přepnutí presetu zkratkou se projeví okamžitě: rozmluvená řeč se utne a název nového presetu už zazní s novým efektem.</p>
<p>Všechny zkratky lze změnit v NVDA menu, Možnosti, Klávesové příkazy, kategorie Harmonizér. Změna presetu zkratkou se rovnou uloží.</p>

<h2>Nastavení</h2>
<p>NVDA menu, Možnosti, Nastavení, kategorie <b>Harmonizér</b>.</p>
<p><b>Okamžitý náhled</b> (výchozí zapnuto): každá změna v dialogu se ihned použije. Stačí šipkami procházet seznam presetů harmonie nebo prostředí – NVDA přečte název každého presetu už v jeho zvuku. Stejně okamžitě se projeví i změna intervalu, hlasitosti, dozvuku a dalších hodnot. Tlačítko OK nebo Použít změny uloží, Zrušit vrátí původní zvuk.</p>
<h3>Harmonie – hlasy</h3>
<ul>
<li><b>Preset harmonie</b> – načte rozložení hlasů (viz seznam níže).</li>
<li><b>Upravovaný hlas</b> – výběr jednoho ze šesti hlasů. Seznam rovnou říká interval každého hlasu, například „Hlas 2: +4, velká tercie nahoru“. Hlas 1 je obvykle původní hlas (interval 0).</li>
<li><b>Hlas je aktivní</b>, <b>Interval v půltónech</b> (−24 až +24; 3 = malá tercie, 4 = velká tercie, 5 = kvarta, 7 = kvinta, 8 a 9 = sexty, 12 = oktáva), <b>Jemné ladění v centech</b>, <b>Hlasitost</b>, <b>Poloha</b> ve stereu, <b>Zpoždění</b> a <b>Vibrato</b> (přirozené kolísání, díky kterému hlasy zní jako živý sbor).</li>
<li>Tlačítka pro uložení a smazání vlastního presetu harmonie.</li>
</ul>
<h3>Prostor – stereo prostředí</h3>
<ul>
<li><b>Preset prostředí</b> a vlastní presety prostředí.</li>
<li>Úroveň přímého zvuku, množství dozvuku, velikost místnosti, tlumení dozvuku, předzpoždění, rané odrazy, šíře sterea (0 = mono, 100 = normální, 200 = extra široké), rozprostření hlasů, rychlost kroužení hlasů, ozvěna (zpoždění, opakování, hlasitost), dolní propust.</li>
<li><b>Režim pro sluchátka</b> – přidá časový rozdíl mezi ušima, takže hlasy jsou ve sluchátkách slyšet opravdu vlevo a vpravo v prostoru.</li>
<li><b>Ping-pong ozvěna</b> – ozvěna se střídá vlevo a vpravo.</li>
</ul>
<h3>Efekty ozvěny</h3>
<p>Ozvěna je samostatná vrstva, takže ji lze kombinovat s kteroukoli harmonií i kterýmkoli prostředím (například trojhlas v kostele s ping-pong ozvěnou). Ozvěna se přidá k hlasům ještě před prostředím, takže v kostele nebo v sále se rozezní i ozvěny.</p>
<ul>
<li><b>Preset ozvěny</b> a vlastní presety ozvěny.</li>
<li><b>Typ ozvěny</b>: jednoduchá ozvěna, ping-pong (střídavě vlevo a vpravo), tři páskové hlavy, rytmus triol, tečkovaný rytmus, skákající míček (opakování stále rychleji za sebou).</li>
<li><b>Čas ozvěny</b>, <b>opakování</b> (zpětná vazba – kolikrát se ozvěna vrací), <b>hlasitost</b>, <b>posun v pravém kanálu</b> (rozšíření do stran), <b>barva</b> (dolní a horní propust – tmavá dubová nebo tenká telefonní ozvěna), <b>kolísání pásku</b> (jako stará pásková ozvěna).</li>
<li><b>Změna výšky při každém zopakování</b> – ozvěna může stoupat nebo klesat o zvolený interval, třeba v terciích nebo kvintách, takže z ozvěn vzniká rozložený akord. Výška každého zopakování přesně odpovídá intervalu.</li>
</ul>
<p>Když je ozvěna zapnutá, doznívání po konci řeči se automaticky prodlouží tak, aby zazněla aspoň dvě opakování (nejvýše 4 sekundy). Hodnota 0 u maximálního doznívání doznívání vypne úplně.</p>
<h3>Obecné</h3>
<ul>
<li><b>Celková hlasitost</b> a <b>Automatická úroveň</b> (s více hlasy se hlasitost nezvětšuje a nepřebuzí).</li>
<li><b>Sladit původní hlas s harmonickými hlasy</b> – původní hlas se zpozdí o polovinu okna, aby zněl současně s posunutými hlasy (asi o 20 ms větší odezva). Kdo chce nejrychlejší odezvu, může tuto volbu vypnout.</li>
<li><b>Okno posunu výšky</b> – 40 ms je dobrý kompromis; větší okno je hladší u hlubokých hlasů, menší má menší zpoždění.</li>
<li><b>Maximální doznívání po konci řeči</b> – po konci promluvy se nechá doznít dozvuk a ozvěna. Doznívání se ukončí samo, jakmile je ticho, takže u suchých prostředí je velmi krátké. Při čtení všeho může dlouhé doznívání vytvářet pauzy mezi řádky; pak ho zkraťte nebo nastavte 0.</li>
<li><b>Vyzkoušet harmonizér</b> – přehraje ukázkovou větu s aktuálním (i neuloženým) nastavením. Zrušením dialogu se vrátí uložené nastavení.</li>
</ul>

<h2>Presety harmonie (%d)</h2>
%s
<h2>Prostorová prostředí (%d)</h2>
%s
<h2>Efekty ozvěny (%d)</h2>
%s
<h2>Poznámky</h2>
<ul>
<li>Posun výšky posouvá i barvu hlasu (formanty), proto hlasy o oktávu výš zní „dětsky“ a o oktávu níž „obrovsky“. U tercií a kvint je to přirozené.</li>
<li>Zpracovávají se jen mono 16bitové výstupy; stereo zvuky a pípání NVDA zůstávají beze změny.</li>
<li>Nastavení se ukládá do souboru harmonizer.json v uživatelské konfiguraci NVDA.</li>
</ul>
</body></html>
"""

EN_DOC = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Harmonizer for NVDA</title></head><body>
<h1>Harmonizer for NVDA</h1>
<p>Version __VERSION__, by Jiří Holzinger, GNU GPL v2 or later.</p>
<p>Turns NVDA speech into two-part and three-part harmonies, thirds, sixths, fifths and full chords, placed in a stereo / spatial environment. Every voice is a pitch-shifted copy of the synthesizer output (period-matched splice pitch shifter), panned in stereo and passed through early reflections, stereo reverb, echo or ping-pong echo, low-pass and stereo width. Works with all synthesizers playing through NVDA's own audio output. Pure Python, 32-bit and 64-bit NVDA 2024.1 to 2026.x.</p>
<p>After installation the original voice is used (preset "Original voice only" and environment "No space"): the audio passes through unchanged with no added latency. Choose another preset to hear the effect.</p>
<h2>Gestures</h2>
<ul>
<li>NVDA+Alt+H: toggle the harmonizer</li>
<li>NVDA+Alt+J / NVDA+Alt+Shift+J: next / previous harmony preset</li>
<li>NVDA+Alt+K / NVDA+Alt+Shift+K: next / previous environment</li>
<li>NVDA+Alt+L / NVDA+Alt+Shift+L: next / previous echo effect</li>
<li>NVDA+Alt+Shift+H: report state, harmony, environment and echo</li>
</ul>
<p>Instant preview: switching a preset (by gesture or in the settings dialog) is heard immediately, NVDA reads each preset name already with its sound. Cancel restores the saved sound.</p>
<p>Settings: NVDA menu, Preferences, Settings, Harmonizer. Edit up to six voices (interval, cents, volume, position, delay, vibrato), all environment parameters, save your own presets and use the Test button.</p>
<h2>Harmony presets (%d)</h2>
%s
<h2>Environments (%d)</h2>
%s
<h2>Echo effects (%d)</h2>
<p>A separate layer combinable with any harmony and environment: simple, ping-pong, three tape heads, triplet, dotted and bouncing-ball echoes with feedback, stereo offset, tone filters, tape wobble and pitch change on every repeat (echoes rising in thirds, fifths or octaves).</p>
%s
</body></html>
"""
