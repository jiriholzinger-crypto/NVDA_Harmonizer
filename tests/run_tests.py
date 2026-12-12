# -*- coding: UTF-8 -*-
"""Automatic tests of the Harmonizer add-on, runnable without NVDA (uses buildTools/stubs).

    pip install numpy
    python tests/run_tests.py
"""
import ctypes
import os
import sys
import tempfile
import threading
import time
import traceback

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "buildTools", "stubs"))
sys.path.insert(0, os.path.join(ROOT, "addon", "globalPlugins"))

import globalVars  # noqa: E402
globalVars.appArgs.configPath = tempfile.mkdtemp()
import nvwave  # noqa: E402
from harmonizer import dsp, presets, patching, settings as st  # noqa: E402

SR = 22050
_results = []


def test(fn):
	_results.append(fn)
	return fn


def cfg(voices=None, env=None, echo=None, **kw):
	c = dict(enabled=True, voices=voices or presets.harmonyVoices("none", {}),
		env=env or presets.environment("dry", {}), echoFx=presets.normalizeEcho(echo),
		window=40, autoLevel=True, alignDry=True, masterGain=100, tailMax=1000)
	c.update(kw)
	return c


def run(c, sig):
	dsp.setConfig(c)
	e = dsp.Engine(SR)
	return e, np.frombuffer(e.process(sig.astype(np.int16).tobytes()), dtype=np.int16).reshape(-1, 2).astype(float)


def peakHz(x):
	n = len(x)
	return np.argmax(np.abs(np.fft.rfft(x * np.hanning(n), 8 * n))) * SR / (8 * n)


def sine(f, sec, amp=8000):
	return np.sin(2 * np.pi * f * np.arange(int(SR * sec)) / SR) * amp


def near(a, b, cents=15):
	return abs(1200 * np.log2(a / b)) <= cents


@test
def voicePitch():
	for semi in (3, 4, 7, 12, -5, -12, 19):
		e, o = run(cfg([presets.V(semi, 100)]), sine(220, 2))
		f = peakHz(o[SR // 2:, 0])
		assert near(f, 220 * 2 ** (semi / 12)), (semi, f)


@test
def originalVoiceIsBitExact():
	sig = np.random.default_rng(0).normal(0, 4000, SR).astype(np.int16)
	e, o = run(cfg(), sig)
	assert e.bypass and (o[:, 0] == sig).all() and (o[:, 1] == sig).all()
	assert e.tail(1000) == b""


@test
def defaultsAreOriginalVoice():
	st.load()
	c = st.get()
	assert c["harmonyPreset"] == "none" and c["environmentPreset"] == "dry" and c["echoPreset"] == "off"


@test
def echoTiming():
	imp = np.zeros(SR * 2)
	imp[100] = 20000
	e, o = run(cfg(echo=dict(type="delay", time=300, fb=50, mix=50)), imp)
	first = next(i for i in range(200, len(o)) if abs(o[i, 0]) > 500)
	assert abs((first - 100) / SR * 1000 - 300) < 2


@test
def pingPongAlternates():
	imp = np.zeros(SR * 2)
	imp[100] = 20000
	e, o = run(cfg(echo=dict(type="pingpong", time=200, fb=60, mix=60)), imp)
	a = 100 + int(0.2 * SR)
	b = 100 + int(0.4 * SR)
	assert abs(o[a - 3:a + 4, 0]).max() > 1000 and abs(o[a - 3:a + 4, 1]).max() < 50
	assert abs(o[b - 3:b + 4, 1]).max() > 1000 and abs(o[b - 3:b + 4, 0]).max() < 50


@test
def echoPitchPerRepeat():
	for semi in (7, 4, 12, -12, -3):
		sig = np.zeros(SR * 2)
		burst = sine(220, 0.15, 10000)
		sig[:len(burst)] = burst
		e, o = run(cfg(echo=dict(type="delay", time=400, fb=70, mix=80, pitch=semi)), sig)
		x = o[:, 0]
		env = np.convolve(np.abs(x), np.ones(441) / 441, "same")
		for k in (1, 2):
			s0 = int((0.4 * k - 0.06) * SR)
			w = env[s0:s0 + int(0.3 * SR)]
			on = np.where(w > w.max() * 0.5)[0]
			f = peakHz(x[s0 + on[0] + 300:s0 + on[-1] - 300])
			assert near(f, 220 * 2 ** (semi * k / 12), 20), (semi, k, f)


@test
def allPresetsRunWithoutClipping():
	noise = np.random.default_rng(1).normal(0, 6000, SR * 2)
	base = st.get()
	for pid, name in presets.harmonyList(base):
		e, o = run(cfg(presets.harmonyVoices(pid, base)), noise)
		assert np.isfinite(o).all() and np.abs(o).max() <= 32767
	for pid, name in presets.environmentList(base):
		e, o = run(cfg(env=presets.environment(pid, base)), noise)
		e.tail(500)
	for pid, name in presets.echoList(base):
		e, o = run(cfg(echo=presets.echo(pid, base)), noise)
		assert np.isfinite(o).all()
	e, o = run(cfg(echo=dict(type="pingpong", time=60, fb=95, mix=100, pitch=12)), noise)
	assert np.abs(o).max() <= 32767


@test
def switchInsideLongChunk():
	c0 = cfg([presets.V(0, 90)])
	dsp.setConfig(c0)
	e = dsp.Engine(SR)
	t = threading.Timer(0.02, lambda: dsp.setConfig(cfg([presets.V(12, 100)])))
	t.start()
	o = np.frombuffer(e.process(sine(220, 30).astype(np.int16).tobytes()), dtype=np.int16).reshape(-1, 2)
	t.join()
	assert near(peakHz(o[-SR // 2:, 0].astype(float)), 440)


@test
def playerHook():
	st.load()
	st.apply()
	patching.install()
	patching.install()  # second install must not wrap twice
	p = nvwave.WavePlayer(channels=1, samplesPerSec=SR, bitsPerSample=16)
	assert p.channels == 2 and p._harmEngine is not None
	stereo = nvwave.WavePlayer(2, 44100, 16)
	assert stereo._harmEngine is None
	sig = sine(200, 1, 5000).astype(np.int16)
	buf = ctypes.create_string_buffer(sig.tobytes())
	done = []
	p.feed(ctypes.c_void_p(ctypes.addressof(buf)), size=len(sig) * 2, onDone=lambda: done.append(1))
	p.feed(sig.tobytes()[:1001])  # odd number of bytes
	p.idle()
	assert done == [1] and len(p.fed[0]) == len(sig) * 4
	c = st.get()
	c["enabled"] = False
	st.apply()
	p.fed.clear()
	p.feed(sig.tobytes())
	a = np.frombuffer(p.fed[0], dtype=np.int16).reshape(-1, 2)
	assert (a[:, 0] == sig).all() and (a[:, 1] == sig).all()
	c["enabled"] = True
	st.apply()
	p.stop()
	assert p._harmEngine.pendingReset


@test
def settingsRoundTrip():
	c = st.get()
	c["harmonyPreset"] = "major_triad"
	c["voices"] = presets.harmonyVoices("major_triad", c)
	c["customEchoes"] = {"Moje": presets.echo("dub", c)}
	st.save()
	st.load()
	assert st.get()["harmonyPreset"] == "major_triad" and "Moje" in st.get()["customEchoes"]


@test
def realtimeSpeed():
	noise = np.random.default_rng(2).normal(0, 6000, SR * 4).astype(np.int16).tobytes()
	dsp.setConfig(cfg(presets.harmonyVoices("major_triad", {}), presets.environment("church", {}), presets.echo("tape", {})))
	e = dsp.Engine(SR)
	t0 = time.perf_counter()
	for i in range(0, len(noise), 8820):
		e.process(noise[i:i + 8820])
	load = (time.perf_counter() - t0) / 4
	print("    CPU load (triad + church + tape echo): %.0f %%" % (load * 100))
	assert load < 0.8, load


def main():
	failed = 0
	for fn in _results:
		try:
			fn()
			print("OK    %s" % fn.__name__)
		except Exception:
			failed += 1
			print("FAIL  %s" % fn.__name__)
			traceback.print_exc()
	print("%d tests, %d failed" % (len(_results), failed))
	sys.exit(1 if failed else 0)


if __name__ == "__main__":
	main()
