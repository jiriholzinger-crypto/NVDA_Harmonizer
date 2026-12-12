# -*- coding: UTF-8 -*-
# Harmonizer for NVDA - harmony and environment presets
# Copyright (C) 2026 Jiří Holzinger
# This file is covered by the GNU General Public License version 2 or later.

import copy
import addonHandler

addonHandler.initTranslation()

MAX_VOICES = 6


def V(semi, gain=65, pan=0, delay=0, cents=0, vib=0):
	return dict(on=True, semi=semi, cents=cents, gain=gain, pan=pan, delay=delay, vib=vib)


def OFF():
	return dict(on=False, semi=0, cents=0, gain=65, pan=0, delay=0, vib=0)


def ORIG(gain=100, pan=0):
	return V(0, gain, pan)


def chord(*semis, **kw):
	"""Original voice in the centre plus harmony voices spread across the stereo field."""
	gain = kw.get("gain", 62)
	vib = kw.get("vib", 4)
	width = kw.get("width", 70)
	voices = [ORIG(kw.get("orig", 100))]
	n = len(semis)
	if n == 1:
		pans = [width * 0.6]
	else:
		pans = [-width + 2.0 * width * i / (n - 1) for i in range(n)]
	for i, s in enumerate(semis):
		voices.append(V(s, gain, int(round(pans[i])), delay=3 + (i * 7) % 17, vib=vib))
	return voices


def E(**kw):
	env = dict(
		dry=100, rev=0, size=50, damp=50, pre=0, er=0, width=100, spread=100,
		rotate=0, binaural=False, echo=0, echofb=0, echomix=0, pingpong=False, lowpass=0,
	)
	env.update(kw)
	return env


def _harmonies():
	return [
		# --- basics
		("none", _("Original voice only (no harmony)"), [ORIG()]),
		("double", _("Double voice (unison doubling)"), [
			ORIG(100, -30), V(0, 85, 40, delay=17, cents=9, vib=6)]),
		("double_wide", _("Wide double voice (left and right)"), [
			V(0, 90, -75, delay=0, cents=-6, vib=5), V(0, 90, 75, delay=23, cents=7, vib=6)]),
		("unison_choir", _("Unison choir (ensemble)"), [
			ORIG(), V(0, 55, -70, 12, -12, 8), V(0, 55, 70, 21, 11, 9),
			V(0, 45, -35, 29, -6, 7), V(0, 45, 35, 36, 6, 8)]),
		# --- two voices (intervals)
		("octave_up", _("Two voices: octave up"), chord(12)),
		("octave_down", _("Two voices: octave down"), chord(-12, gain=70)),
		("octaves", _("Three voices: octave up and down"), chord(-12, 12)),
		("major_third_up", _("Two voices: major third up"), chord(4)),
		("minor_third_up", _("Two voices: minor third up"), chord(3)),
		("major_third_down", _("Two voices: major third down"), chord(-4)),
		("minor_third_down", _("Two voices: minor third down"), chord(-3)),
		("thirds_both", _("Three voices: thirds above and below"), chord(-3, 4)),
		("second_up", _("Two voices: major second up"), chord(2)),
		("fourth_up", _("Two voices: perfect fourth up"), chord(5)),
		("fourth_down", _("Two voices: perfect fourth down"), chord(-5)),
		("fifth_up", _("Two voices: perfect fifth up"), chord(7)),
		("fifth_down", _("Two voices: perfect fifth down"), chord(-7)),
		("minor_sixth_up", _("Two voices: minor sixth up"), chord(8)),
		("major_sixth_up", _("Two voices: major sixth up"), chord(9)),
		("sixth_down", _("Two voices: major sixth down"), chord(-9)),
		("seventh_up", _("Two voices: minor seventh up"), chord(10)),
		("tritone", _("Two voices: tritone (devil's interval)"), chord(6)),
		("tenth_up", _("Two voices: tenth (third plus octave) up"), chord(16)),
		# --- triads
		("major_triad", _("Triad: major chord"), chord(4, 7)),
		("minor_triad", _("Triad: minor chord"), chord(3, 7)),
		("major_below", _("Triad: major chord below the voice"), chord(-8, -5)),
		("minor_below", _("Triad: minor chord below the voice"), chord(-9, -5)),
		("major_inv1", _("Triad: major chord, first inversion"), chord(3, 8)),
		("major_inv2", _("Triad: major chord, second inversion"), chord(5, 9)),
		("diminished", _("Triad: diminished chord"), chord(3, 6)),
		("augmented", _("Triad: augmented chord"), chord(4, 8)),
		("sus2", _("Triad: suspended second (sus2)"), chord(2, 7)),
		("sus4", _("Triad: suspended fourth (sus4)"), chord(5, 7)),
		("power", _("Power chord (fifth and octave down)"), chord(-12, 7, gain=70)),
		("quartal", _("Quartal chord (stacked fourths)"), chord(5, 10)),
		("quintal", _("Quintal chord (stacked fifths)"), chord(7, 14)),
		# --- four and more voices
		("major7", _("Chord: major seventh (maj7)"), chord(4, 7, 11, gain=55)),
		("minor7", _("Chord: minor seventh (m7)"), chord(3, 7, 10, gain=55)),
		("dominant7", _("Chord: dominant seventh (7)"), chord(4, 7, 10, gain=55)),
		("dim7", _("Chord: diminished seventh"), chord(3, 6, 9, gain=55)),
		("halfdim", _("Chord: half-diminished (m7b5)"), chord(3, 6, 10, gain=55)),
		("major6", _("Chord: major sixth (6)"), chord(4, 7, 9, gain=55)),
		("add9", _("Chord: added ninth (add9)"), chord(4, 7, 14, gain=55)),
		("major9", _("Chord: major ninth (maj9)"), chord(4, 7, 11, 14, gain=50)),
		("minor9", _("Chord: minor ninth (m9)"), chord(3, 7, 10, 14, gain=50)),
		("minor_add9", _("Chord: minor with added ninth"), chord(3, 7, 14, gain=55)),
		("open_major", _("Chord: open major voicing"), chord(-12, 7, 16, gain=55)),
		("jazz13", _("Chord: jazz thirteenth"), chord(-12, 4, 10, 21, gain=48)),
		("cluster", _("Cluster (seconds close together)"), chord(-1, 1, 2, gain=50)),
		# --- choirs and characters
		("barbershop", _("Barbershop quartet"), chord(-12, -5, 4, gain=60)),
		("monks", _("Gregorian monks (octave and fifth down)"), chord(-12, -5, gain=70, vib=3)),
		("deep_choir", _("Deep male choir"), chord(-24, -12, -5, gain=60, vib=5)),
		("angels", _("Angelic choir (high voices)"), chord(7, 12, 19, gain=50, vib=7)),
		("organ", _("Organ chord (octaves and fifths)"), chord(-12, 7, 12, 19, gain=48, vib=0)),
		("robot", _("Robot chord (no vibrato)"), chord(7, 12, gain=65, vib=0)),
		("chipmunks", _("Chipmunk trio"), [OFF(), V(12, 90, -60), V(16, 75, 0, 9, vib=6), V(19, 75, 60, 14, vib=6)]),
		("giants", _("Giants (very deep voices)"), [OFF(), V(-12, 90, -50, vib=3), V(-17, 80, 50, 11, vib=3), V(-24, 70, 0, 19, vib=2)]),
		("horror", _("Horror (tritone and minor second)"), chord(1, 6, gain=60, vib=12)),
		("drunk_choir", _("Drunk choir (out of tune)"), [
			ORIG(), V(4, 60, -60, 15, 35, 25), V(7, 60, 60, 25, -30, 30), V(-12, 50, 0, 40, 20, 20)]),
		("bells", _("Bells (high octaves)"), chord(12, 24, 31, gain=45, vib=0)),
	]


def _environments():
	return [
		("dry", _("No space (dry sound, voices panned)"), E()),
		("mono", _("Mono (everything in the centre)"), E(spread=0, width=0)),
		("narrow", _("Narrow stereo"), E(spread=40, width=80)),
		("wide", _("Wide stereo"), E(width=150, er=10, size=20)),
		("extra_wide", _("Extra wide stereo"), E(width=200, er=20, size=25)),
		("binaural", _("Headphones: binaural space"), E(binaural=True, width=130, er=25, size=30, rev=8)),
		("sphere", _("Headphones: 3D sphere"), E(binaural=True, width=170, er=35, rev=15, size=45, rotate=4)),
		("small_room", _("Small room"), E(rev=18, size=25, damp=60, pre=3, er=35)),
		("living_room", _("Living room"), E(rev=22, size=35, damp=70, pre=5, er=40, width=120)),
		("studio", _("Recording studio"), E(rev=12, size=30, damp=50, pre=8, er=20, width=120)),
		("bathroom", _("Bathroom (tiles)"), E(rev=35, size=30, damp=15, pre=2, er=60)),
		("plate", _("Plate reverb"), E(rev=35, size=55, damp=30, pre=10, width=130)),
		("club", _("Music club"), E(rev=25, size=45, damp=55, pre=12, er=30, width=130)),
		("hall", _("Concert hall"), E(rev=40, size=75, damp=45, pre=25, er=35, width=130)),
		("church", _("Church"), E(rev=50, size=85, damp=35, pre=30, er=30, width=130)),
		("cathedral", _("Cathedral"), E(rev=60, size=95, damp=30, pre=45, er=25, width=140)),
		("cave", _("Cave"), E(rev=50, size=80, damp=20, pre=15, er=55, echo=220, echofb=25, echomix=15)),
		("tunnel", _("Tunnel"), E(rev=45, size=70, damp=10, pre=8, er=70, echo=90, echofb=45, echomix=20)),
		("stadium", _("Stadium"), E(rev=35, size=90, damp=55, pre=60, er=20, echo=380, echofb=20, echomix=20, width=150)),
		("canyon", _("Canyon (distant echo)"), E(rev=20, size=60, damp=40, echo=450, echofb=40, echomix=35, width=140)),
		("mountains", _("Mountains (echo bouncing left and right)"), E(rev=15, size=60, echo=520, echofb=45, echomix=35, pingpong=True, width=150)),
		("forest", _("Forest"), E(rev=10, size=40, damp=80, pre=10, er=20, width=150, lowpass=9000)),
		("slapback", _("Slapback echo"), E(echo=110, echofb=0, echomix=35)),
		("pingpong", _("Ping-pong echo"), E(echo=250, echofb=45, echomix=35, pingpong=True, width=140)),
		("space", _("Outer space (endless)"), E(rev=70, size=100, damp=20, pre=80, width=180, echo=600, echofb=50, echomix=20, pingpong=True)),
		("underwater", _("Underwater"), E(rev=40, size=60, damp=80, lowpass=700, rotate=6, width=130)),
		("behind_wall", _("Behind the wall"), E(dry=60, rev=30, size=40, damp=80, lowpass=1200, width=60)),
		("far_away", _("Far away"), E(dry=35, rev=55, size=70, er=40, pre=20, lowpass=5000)),
		("circle", _("Voices circling around (slow)"), E(rotate=12, binaural=True, er=20, size=30, rev=10)),
		("whirl", _("Whirlwind (fast rotation)"), E(rotate=60, binaural=True, er=15, size=30)),
	]


def X(**kw):
	fx = dict(type="off", time=300, fb=0, mix=35, spread=0, lowpass=0, highpass=0, wobble=0, pitch=0)
	fx.update(kw)
	return fx


def _echoes():
	return [
		("off", _("No echo"), X(mix=0)),
		# --- classic
		("short", _("Short echo"), X(type="delay", time=180, fb=20, mix=30)),
		("medium", _("Medium echo"), X(type="delay", time=320, fb=35, mix=35)),
		("long", _("Long echo"), X(type="delay", time=600, fb=40, mix=35, lowpass=6000)),
		("slapback", _("Slapback (one quick repeat)"), X(type="delay", time=100, fb=0, mix=40)),
		("haas", _("Haas doubling (widens to the sides)"), X(type="delay", time=22, spread=14, fb=0, mix=60)),
		("stereo_wide", _("Wide stereo echo"), X(type="delay", time=280, spread=140, fb=35, mix=35)),
		("valley", _("Echo in a valley"), X(type="delay", time=700, spread=60, fb=35, mix=35, lowpass=4000, highpass=200)),
		("well", _("Deep well"), X(type="delay", time=140, fb=60, mix=35, lowpass=2000)),
		# --- stereo / rhythm
		("pingpong_short", _("Ping-pong echo, fast"), X(type="pingpong", time=180, fb=45, mix=40)),
		("pingpong_long", _("Ping-pong echo, slow"), X(type="pingpong", time=420, fb=50, mix=35, lowpass=7000)),
		("triplet", _("Triplet rhythm echo"), X(type="triplet", time=450, fb=25, mix=35)),
		("dotted", _("Dotted rhythm echo"), X(type="dotted", time=500, fb=30, mix=35)),
		("bounce", _("Bouncing ball (faster and faster)"), X(type="bounce", time=900, fb=0, mix=45)),
		("stutter", _("Stutter (rapid repeats)"), X(type="delay", time=70, fb=55, mix=45)),
		# --- vintage
		("tape", _("Tape echo (wow and warm tone)"), X(type="delay", time=320, fb=50, mix=35, lowpass=3200, highpass=150, wobble=35)),
		("space_echo", _("Space echo with three tape heads"), X(type="heads", time=450, fb=45, mix=35, lowpass=3500, wobble=25)),
		("dub", _("Dub delay (dark, long, left and right)"), X(type="pingpong", time=375, fb=70, mix=35, lowpass=1600, highpass=200, wobble=15)),
		("analog", _("Analog bucket brigade echo"), X(type="delay", time=250, fb=45, mix=35, lowpass=2500, wobble=10)),
		("telephone", _("Telephone echo (thin sound)"), X(type="delay", time=300, fb=40, mix=40, lowpass=3000, highpass=900)),
		("radio", _("Old radio echo"), X(type="delay", time=220, fb=35, mix=40, lowpass=2200, highpass=500, wobble=50)),
		# --- special
		("metallic", _("Metallic echo (comb filter)"), X(type="delay", time=12, fb=80, mix=40)),
		("tube", _("Echo in a tube"), X(type="delay", time=25, fb=70, mix=45, lowpass=5000)),
		("infinite", _("Endless echo"), X(type="pingpong", time=500, fb=90, mix=30, lowpass=4000)),
		# --- echoes in harmony (every repeat changes pitch)
		("rise_octave", _("Rising echo (an octave higher each time)"), X(type="delay", time=300, fb=55, mix=30, pitch=12, lowpass=7000)),
		("fall_octave", _("Falling echo (an octave lower each time)"), X(type="delay", time=300, fb=50, mix=35, pitch=-12)),
		("rise_fifths", _("Echo rising in fifths"), X(type="pingpong", time=280, fb=55, mix=35, pitch=7)),
		("rise_thirds", _("Echo rising in thirds"), X(type="pingpong", time=250, fb=60, mix=35, pitch=4)),
		("fall_thirds", _("Echo falling in minor thirds"), X(type="pingpong", time=250, fb=60, mix=35, pitch=-3)),
		("canon", _("Canon (voice repeats an octave higher)"), X(type="delay", time=800, fb=20, mix=50, pitch=12)),
		("shimmer", _("Shimmer (bright rising tail)"), X(type="pingpong", time=150, fb=75, mix=25, pitch=12, lowpass=6000, highpass=300)),
	]


ECHO_TYPE_NAMES = (
	("off", _("off")),
	("delay", _("simple echo")),
	("pingpong", _("ping-pong")),
	("heads", _("three tape heads")),
	("triplet", _("triplet rhythm")),
	("dotted", _("dotted rhythm")),
	("bounce", _("bouncing ball")),
)

HARMONIES = _harmonies()
ENVIRONMENTS = _environments()
ECHOES = _echoes()
_ECHO = {i: (n, x) for i, n, x in ECHOES}
_HARM = {i: (n, v) for i, n, v in HARMONIES}
_ENV = {i: (n, e) for i, n, e in ENVIRONMENTS}
CUSTOM = "custom:"


def normalizeVoices(voices):
	res = []
	for v in (voices or [])[:MAX_VOICES]:
		d = OFF()
		d.update(v)
		res.append(d)
	while len(res) < MAX_VOICES:
		res.append(OFF())
	return res


def normalizeEnv(env):
	e = E()
	e.update(env or {})
	return e


def harmonyList(cfg):
	"""[(id, display name)] including custom presets."""
	res = [(i, n) for i, n, v in HARMONIES]
	for name in sorted(cfg.get("customHarmonies", {})):
		res.append((CUSTOM + name, _("{name} (custom)").format(name=name)))
	return res


def environmentList(cfg):
	res = [(i, n) for i, n, e in ENVIRONMENTS]
	for name in sorted(cfg.get("customEnvironments", {})):
		res.append((CUSTOM + name, _("{name} (custom)").format(name=name)))
	return res


def normalizeEcho(fx):
	x = X(mix=0)
	x.update(fx or {})
	return x


def echoList(cfg):
	res = [(i, n) for i, n, x in ECHOES]
	for name in sorted(cfg.get("customEchoes", {})):
		res.append((CUSTOM + name, _("{name} (custom)").format(name=name)))
	return res


def echo(pid, cfg):
	if pid.startswith(CUSTOM):
		x = cfg.get("customEchoes", {}).get(pid[len(CUSTOM):])
	else:
		x = _ECHO.get(pid, (None, None))[1]
	return normalizeEcho(copy.deepcopy(x)) if x is not None else None


def harmonyVoices(pid, cfg):
	if pid.startswith(CUSTOM):
		v = cfg.get("customHarmonies", {}).get(pid[len(CUSTOM):])
	else:
		v = _HARM.get(pid, (None, None))[1]
	return normalizeVoices(copy.deepcopy(v)) if v is not None else None


def environment(pid, cfg):
	if pid.startswith(CUSTOM):
		e = cfg.get("customEnvironments", {}).get(pid[len(CUSTOM):])
	else:
		e = _ENV.get(pid, (None, None))[1]
	return normalizeEnv(copy.deepcopy(e)) if e is not None else None


def name(pid, items):
	for i, n in items:
		if i == pid:
			return n
	return pid


def intervalName(semi):
	names = (
		_("unison"), _("minor second"), _("major second"), _("minor third"),
		_("major third"), _("perfect fourth"), _("tritone"), _("perfect fifth"),
		_("minor sixth"), _("major sixth"), _("minor seventh"), _("major seventh"),
	)
	a = abs(int(semi))
	octaves, rest = divmod(a, 12)
	if a == 0:
		return names[0]
	if rest == 0:
		base = _("octave") if octaves == 1 else _("{n} octaves").format(n=octaves)
	elif octaves:
		base = _("{interval} plus {n} octave(s)").format(interval=names[rest], n=octaves)
	else:
		base = names[rest]
	return (_("{interval} up") if semi > 0 else _("{interval} down")).format(interval=base)


def voiceLabel(index, v):
	if not v.get("on"):
		state = _("off")
	else:
		semi = int(v.get("semi", 0))
		state = "{0:+d}, {1}".format(semi, intervalName(semi)) if semi else intervalName(0)
	return _("Voice {n}: {state}").format(n=index + 1, state=state)
