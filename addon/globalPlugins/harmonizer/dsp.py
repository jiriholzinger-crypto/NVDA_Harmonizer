# -*- coding: UTF-8 -*-
# Harmonizer for NVDA - DSP engine
# Pure Python (no numpy), works in 32-bit and 64-bit NVDA.
# Copyright (C) 2026 Jiří Holzinger
# This file is covered by the GNU General Public License version 2 or later.

"""Real-time harmonizer engine.

Input: mono 16-bit PCM. Output: stereo 16-bit PCM with the same number of frames.
Every voice is a pitch-shifted copy of the input (delay-line pitch shifter with
two cross-faded read taps), panned in the stereo field (optionally with interaural
time difference for headphones). The mix then goes through a spatial environment:
early reflections, stereo reverb, echo / ping-pong echo, low-pass, stereo width.
"""

import math
from array import array
from operator import mul

TWO_PI = 2.0 * math.pi
SQRT2 = math.sqrt(2.0)
RING = 32768
MASK = RING - 1
ENV_RING = 65536
ENV_MASK = ENV_RING - 1
BLOCK = 256
MAX_VOICES = 6
# Freeverb-like tunings at 44.1 kHz (4 combs and 2 all-passes per channel)
COMB_TUNING = (1116, 1277, 1422, 1557)
ALLPASS_TUNING = (556, 341)
STEREO_SPREAD = 23
# Early reflections: (time in ms, gain, pan)
ER_PATTERN = (
	(7.1, 0.85, -0.8), (11.3, 0.76, 0.7), (16.9, 0.64, -0.35), (23.1, 0.56, 0.9),
	(29.7, 0.46, -0.9), (37.3, 0.38, 0.3), (44.9, 0.30, -0.2), (53.1, 0.22, 0.6),
)
REVERB_INPUT = 0.1
# Echo effect multi-tap patterns: (fraction of the echo time, gain, pan)
ECHO_TAPS = {
	"heads": ((0.333, 0.75, -0.6), (0.667, 0.65, 0.6), (1.0, 0.6, 0.0)),
	"triplet": ((0.333, 0.8, -0.7), (0.667, 0.7, 0.7), (1.0, 0.6, 0.0)),
	"dotted": ((0.75, 0.85, -0.6), (1.0, 0.7, 0.6)),
	"bounce": (
		(0.30, 0.90, -0.8), (0.53, 0.75, 0.8), (0.70, 0.60, -0.6), (0.82, 0.47, 0.6),
		(0.90, 0.36, -0.4), (0.95, 0.27, 0.4), (0.98, 0.19, 0.0), (1.0, 0.13, 0.0)),
}
ECHO_TYPES = ("off", "delay", "pingpong", "heads", "triplet", "dotted", "bounce")
LIMIT_T = 24000.0
LIMIT_K = 32767.0 - LIMIT_T

_config = None
_version = 0


def setConfig(cfg):
	"""Install a new configuration (dict). Engines pick it up at the next block."""
	global _config, _version
	_config = cfg
	_version += 1


def getConfig():
	return _config


def _clamp(v, lo, hi):
	return lo if v < lo else hi if v > hi else v


def panGains(p):
	"""Constant power panning, normalised so that centre = 1.0 on both channels."""
	a = (_clamp(p, -1.0, 1.0) + 1.0) * math.pi / 4.0
	return math.cos(a) * SQRT2, math.sin(a) * SQRT2


class _Voice(object):
	__slots__ = (
		"index", "unity", "ratio", "base", "gain", "pan", "vib",
		"lfoInc", "lfoPhase", "d", "od", "fade", "fadeLen", "fadeMax", "hist",
	)


class Engine(object):

	def __init__(self, sampleRate):
		self.sr = int(sampleRate) if sampleRate else 22050
		self._ver = -1
		self._carry = b""
		self.pendingReset = False
		self.dirty = False
		self.lastPeak = 0
		self._voices = []
		self.combL = []
		self.combR = []
		self.apL = []
		self.apR = []
		self.echoL = [0.0]
		self.echoR = [0.0]
		self.eidx = 0
		self.W = 512
		self.corrStep = 2
		self.corrN = 154
		self.itdMax = 0.0
		self.itdInt = 0
		self.ring = [0.0] * RING
		self.w = 0
		self.envRing = [0.0] * ENV_RING
		self.ew = 0
		self.t = 0
		self.lpL = 0.0
		self.lpR = 0.0
		self.latency = 0
		self.ramp = 0
		self.bypass = False
		self.fxOn = False
		self.fxGap = 0

	# ---------------------------------------------------------------- setup
	def _compile(self, cfg):
		sr = self.sr
		env = cfg.get("env", {})
		self.W = W = max(32, int(_clamp(cfg.get("window", 40), 10, 120) * sr / 1000.0))
		self.corrStep = max(1, sr // 11025)
		self.corrN = max(32, int(0.007 * sr))
		spread = _clamp(env.get("spread", 100), 0, 100) / 100.0
		align = cfg.get("alignDry", True)
		if env.get("binaural"):
			self.itdMax = 0.00066 * sr
			self.itdInt = int(math.ceil(self.itdMax)) + 1
		else:
			self.itdMax = 0.0
			self.itdInt = 0
		old = {v.index: v for v in self._voices}
		shifted = any(
			vc.get("on") and vc.get("gain", 0) > 0 and (
				abs(float(vc.get("semi", 0)) + float(vc.get("cents", 0)) / 100.0) > 1e-9 or vc.get("vib", 0))
			for vc in cfg.get("voices", [])[:MAX_VOICES])
		align = align and shifted
		voices = []
		gsum = 0.0
		maxBase = 0
		for i, vc in enumerate(cfg.get("voices", [])[:MAX_VOICES]):
			if not vc.get("on") or vc.get("gain", 0) <= 0:
				continue
			semi = float(vc.get("semi", 0)) + float(vc.get("cents", 0)) / 100.0
			vib = float(_clamp(vc.get("vib", 0), 0, 100))
			v = _Voice()
			v.index = i
			v.ratio = 2.0 ** (semi / 12.0)
			v.unity = abs(semi) < 1e-9 and vib == 0
			delay = int(_clamp(vc.get("delay", 0), 0, 200) * sr / 1000.0)
			if v.unity:
				v.base = delay + (W // 2 if align else 0)
			else:
				v.base = delay + 1
			maxBase = max(maxBase, v.base + (0 if v.unity else W))
			v.vib = vib
			v.lfoInc = TWO_PI * (4.6 + 0.41 * i) / sr
			v.lfoPhase = i * 1.3
			v.gain = _clamp(vc.get("gain", 100), 0, 200) / 100.0
			v.pan = _clamp(vc.get("pan", 0) / 100.0 * spread, -1.0, 1.0)
			prev = old.get(i)
			if prev is not None and not prev.unity and prev.base == v.base:
				v.d = min(max(prev.d, v.base), v.base + W)
			else:
				v.d = v.base + W * 0.5
			v.od = v.d
			v.fade = 0
			v.fadeLen = 1
			inc = abs(1.0 - v.ratio)
			fmax = int(0.008 * sr)
			if inc > 1e-6:
				fmax = min(fmax, int(0.35 * 0.45 * W / inc))
			v.fadeMax = max(8, fmax)
			v.hist = [0.0] * self.itdInt
			gsum += v.gain * v.gain
			voices.append(v)
		self._voices = voices
		self.latency = maxBase
		master = _clamp(cfg.get("masterGain", 100), 0, 300) / 100.0
		if cfg.get("autoLevel", True) and gsum > 1.0:
			master /= math.sqrt(gsum)
		self.master = master
		# environment
		self.dry = _clamp(env.get("dry", 100), 0, 100) / 100.0
		size = _clamp(env.get("size", 50), 0, 100) / 100.0
		self.wet = _clamp(env.get("rev", 0), 0, 100) / 100.0
		self.fb = 0.70 + 0.275 * size
		self.damp = _clamp(env.get("damp", 50), 0, 100) / 100.0 * 0.7
		scale = sr / 44100.0 * (0.55 + 0.9 * size)
		self.combL = [[[0.0] * max(16, int(t * scale)), 0, 0.0] for t in COMB_TUNING]
		self.combR = [[[0.0] * max(16, int((t + STEREO_SPREAD) * scale)), 0, 0.0] for t in COMB_TUNING]
		apScale = sr / 44100.0
		self.apL = [[[0.0] * max(8, int(t * apScale)), 0] for t in ALLPASS_TUNING]
		self.apR = [[[0.0] * max(8, int((t + STEREO_SPREAD) * apScale)), 0] for t in ALLPASS_TUNING]
		self.pre = int(_clamp(env.get("pre", 0), 0, 300) * sr / 1000.0)
		er = _clamp(env.get("er", 0), 0, 100) / 100.0
		self.er = er
		erScale = 0.5 + 1.5 * size
		taps = []
		if er > 0:
			for ms, g, p in ER_PATTERN:
				gl, gr = panGains(p)
				d = max(1, int(ms * erScale * sr / 1000.0))
				taps.append((d, gl * g * er * 0.55, gr * g * er * 0.55))
		self.erTaps = taps
		echoMs = _clamp(env.get("echo", 0), 0, 1500)
		self.echoMix = _clamp(env.get("echomix", 0), 0, 100) / 100.0 if echoMs > 0 else 0.0
		n = max(1, int(echoMs * sr / 1000.0))
		self.echoL = [0.0] * n
		self.echoR = [0.0] * n
		self.eidx = 0
		self.efb = _clamp(env.get("echofb", 0), 0, 90) / 100.0
		self.ping = bool(env.get("pingpong"))
		self.rotRate = _clamp(env.get("rotate", 0), 0, 100) / 50.0
		self.width = _clamp(env.get("width", 100), 0, 200) / 100.0
		lp = env.get("lowpass", 0) or 0
		self.lpA = math.exp(-TWO_PI * lp / sr) if 0 < lp < sr / 2.0 else 0.0
		# Pure original voice (one unshifted centred voice, no space): pass the audio through untouched
		self.bypass = (
			len(voices) == 1 and voices[0].unity and voices[0].base == 0
			and abs(voices[0].pan) < 1e-9 and abs(voices[0].gain * self.master - 1.0) < 1e-9
			and self.dry == 1.0 and not self.wet and not self.erTaps and not self.echoMix
			and not self.rotRate and not self.lpA
		)
		self._compileEcho(cfg.get("echoFx") or {})
		if self.fxOn:
			self.bypass = False
		self._ver = _version

	def _compileEcho(self, fx):
		"""Echo effect layer (independent from the environment)."""
		sr = self.sr
		etype = fx.get("type", "off")
		mix = _clamp(fx.get("mix", 0), 0, 100) / 100.0
		self.fxOn = etype in ECHO_TYPES and etype != "off" and mix > 0
		self.fxGap = 0
		if not self.fxOn:
			self.fxL = self.fxR = [0.0]
			return
		self.fxType = etype
		self.fxMix = mix
		self.fxFb = _clamp(fx.get("fb", 0), 0, 95) / 100.0
		pitch = _clamp(float(fx.get("pitch", 0)), -24, 24)
		self.fxPitch = pitch != 0
		self.fxWp = Wp = int(0.05 * sr)
		self.fxStep = (1.0 - 2.0 ** (pitch / 12.0)) / Wp  # kept for fade length
		self.fxInc = 1.0 - 2.0 ** (pitch / 12.0)
		minMs = 60 if self.fxPitch else 2
		D = _clamp(fx.get("time", 300), minMs, 2000) * sr / 1000.0
		self.fxD = D
		self.fxSpread = _clamp(fx.get("spread", 0), 0, 300) * sr / 1000.0
		self.fxWob = _clamp(fx.get("wobble", 0), 0, 100) / 100.0 * 0.004 * sr
		self.fxWobInc = TWO_PI * 0.7 / sr
		lp = fx.get("lowpass", 0) or 0
		self.fxLpA = math.exp(-TWO_PI * lp / sr) if 0 < lp < sr / 2.0 else 0.0
		hp = fx.get("highpass", 0) or 0
		if 0 < hp < sr / 2.0:
			rc = 1.0 / (TWO_PI * hp)
			self.fxHpA = rc / (rc + 1.0 / sr)
		else:
			self.fxHpA = 0.0
		taps = []
		for f, g, p in ECHO_TAPS.get(etype, ()):
			gl, gr = panGains(p)
			taps.append((f, gl * g * 0.75, gr * g * 0.75))
		self.fxTaps = taps
		need = int(D + self.fxSpread + self.fxWob + BLOCK + 8)
		size = 1024
		while size < need:
			size *= 2
		self.fxSize = size
		self.fxMask = size - 1
		self.fxL = [0.0] * size
		self.fxR = [0.0] * size
		self.fxW = 0
		self.fxO = Wp * 0.5
		self.fxOo = self.fxO
		self.fxFade = 0
		self.fxFadeMax = max(8, min(int(0.008 * sr), int(0.35 * 0.45 * Wp / abs(self.fxStep * Wp)) if self.fxStep else int(0.008 * sr)))
		self.fxPh = 0.0
		self.fxWobPh = getattr(self, "fxWobPh", 0.0)
		self.fxZ = [0.0] * 6  # lowpass L/R, highpass y L/R, highpass x L/R
		self.fxGap = int(D + self.fxSpread) + 1

	def _clear(self):
		self.ring = [0.0] * RING
		self.envRing = [0.0] * ENV_RING
		for v in self._voices:
			v.hist = [0.0] * self.itdInt
		for c in self.combL + self.combR:
			c[0] = [0.0] * len(c[0])
			c[1] = 0
			c[2] = 0.0
		for a in self.apL + self.apR:
			a[0] = [0.0] * len(a[0])
			a[1] = 0
		if getattr(self, "fxOn", False):
			self.fxL = [0.0] * self.fxSize
			self.fxR = [0.0] * self.fxSize
			self.fxW = 0
			self.fxZ = [0.0] * 6
		self.echoL = [0.0] * len(self.echoL)
		self.echoR = [0.0] * len(self.echoR)
		self.eidx = 0
		self.lpL = self.lpR = 0.0
		self._carry = b""
		self.dirty = False
		self.pendingReset = False

	def _seg(self, start, n):
		start &= MASK
		ring = self.ring
		if start + n <= RING:
			return ring[start:start + n]
		return ring[start:] + ring[:start + n - RING]

	def _corrJump(self, buf, mask, p, W, up):
		"""Like _findJump, for an arbitrary ring buffer (used by the echo pitch shifter)."""
		N = self.corrN
		st = self.corrStep
		size = mask + 1

		def seg(start, n):
			start &= mask
			if start + n <= size:
				return buf[start:start + n]
			return buf[start:] + buf[:start + n - size]
		ref = seg(p - N + 1, N)[::st]
		lo = int(W * 0.45)
		hi = int(W * 0.9)
		if sum(map(mul, ref, ref)) < 1e3:
			return (lo + hi) // 2
		sign = -1 if up else 1
		best = -1e30
		bestJ = (lo + hi) // 2
		sqrt = math.sqrt
		for J in range(lo, hi, st * 2):
			c = seg(p + sign * J - N + 1, N)[::st]
			sc = sum(map(mul, ref, c)) / sqrt(sum(map(mul, c, c)) + 1.0)
			if sc > best:
				best = sc
				bestJ = J
		for J in (bestJ - st, bestJ + st):
			if lo <= J <= hi:
				c = seg(p + sign * J - N + 1, N)[::st]
				sc = sum(map(mul, ref, c)) / sqrt(sum(map(mul, c, c)) + 1.0)
				if sc > best:
					best = sc
					bestJ = J
		return bestJ

	def _findJump(self, pos, d, up):
		"""Find the jump (in samples) between 0.45 and 0.9 window that best
		preserves the waveform (normalised cross-correlation)."""
		W = self.W
		N = self.corrN
		st = self.corrStep
		p = int(pos - d)
		ref = self._seg(p - N + 1, N)[::st]
		lo = int(W * 0.45)
		hi = int(W * 0.9)
		if sum(map(mul, ref, ref)) < 1e3:
			return (lo + hi) // 2
		seg = self._seg
		sign = -1 if up else 1
		best = -1e30
		bestJ = (lo + hi) // 2
		sqrt = math.sqrt
		for J in range(lo, hi, st * 2):
			c = seg(p + sign * J - N + 1, N)[::st]
			sc = sum(map(mul, ref, c)) / sqrt(sum(map(mul, c, c)) + 1.0)
			if sc > best:
				best = sc
				bestJ = J
		for J in (bestJ - st, bestJ + st):
			if lo <= J <= hi:
				c = seg(p + sign * J - N + 1, N)[::st]
				sc = sum(map(mul, ref, c)) / sqrt(sum(map(mul, c, c)) + 1.0)
				if sc > best:
					best = sc
					bestJ = J
		return bestJ

	def _applyRamp(self, li, ri):
		"""Short fade-in after a preset change, so the switch does not click."""
		total = int(0.012 * self.sr) or 1
		r = self.ramp
		for j in range(len(li)):
			if r <= 0:
				break
			g = 1.0 - r / float(total)
			li[j] = int(li[j] * g)
			ri[j] = int(ri[j] * g)
			r -= 1
		self.ramp = max(0, r)

	def requestReset(self):
		self.pendingReset = True

	def endOfUtterance(self):
		self._carry = b""

	# ---------------------------------------------------------------- processing
	def process(self, data, active=True):
		"""Process mono 16-bit bytes, return stereo 16-bit bytes."""
		if self._carry:
			data = self._carry + data
			self._carry = b""
		if len(data) & 1:
			self._carry = data[-1:]
			data = data[:-1]
		inp = array("h")
		inp.frombytes(data)
		n = len(inp)
		if not n:
			return b""
		out = array("h", bytes(4 * n))
		cfg = _config
		if not active or cfg is None:
			if self.dirty or self.pendingReset:
				self._clear()
			out[0::2] = inp
			out[1::2] = inp
			self.lastPeak = 0
			return out.tobytes()
		if self.pendingReset:
			self._clear()
		peak = 0
		for s in range(0, n, BLOCK):
			if self._ver != _version:
				# a new preset takes effect immediately, even inside a long chunk
				wasBypass = self.bypass or self._ver < 0
				cfg = _config or cfg
				self._compile(cfg)
				self.ramp = 0 if (wasBypass or self.bypass) else int(0.012 * self.sr)
			if self.bypass:
				# original voice: copy unchanged, only keep the history for a later switch
				blk = inp[s:s + BLOCK]
				m = len(blk)
				out[2 * s:2 * (s + m):2] = blk
				out[2 * s + 1:2 * (s + m):2] = blk
				w = self.w
				if w + m <= RING:
					self.ring[w:w + m] = blk.tolist()
				else:
					k = RING - w
					self.ring[w:] = blk[:k].tolist()
					self.ring[:m - k] = blk[k:].tolist()
				self.w = (w + m) & MASK
				continue
			self.dirty = True
			li, ri, pk = self._block(inp[s:s + BLOCK])
			if self.ramp:
				self._applyRamp(li, ri)
			m = len(li)
			out[2 * s:2 * (s + m):2] = array("h", li)
			out[2 * s + 1:2 * (s + m):2] = array("h", ri)
			if pk > peak:
				peak = pk
		self.lastPeak = peak
		return out.tobytes()

	def tail(self, maxMs):
		"""Render the decay (reverb, echo, delayed voices) after the input ended."""
		if not self.dirty or _config is None or self._ver != _version:
			self._clear()
			return b""
		if self.fxOn:
			# let at least two repeats of the echo effect sound out
			maxMs = max(maxMs, min(4000.0, 2.0 * self.fxGap * 1000.0 / self.sr + 300.0))
		maxFrames = int(self.sr * maxMs / 1000.0)
		minFrames = self.latency + BLOCK
		chunk = 1024
		gap = max(self.fxGap if self.fxOn else 0, len(self.echoL) if self.echoMix else 0)
		quietNeeded = 2 + gap // chunk
		zero = bytes(2 * chunk)
		out = bytearray()
		done = 0
		quiet = 0
		ended = False
		while done < maxFrames:
			if self.pendingReset:
				return b""
			out += self.process(zero)
			done += chunk
			if done >= minFrames and self.lastPeak < 24:
				quiet += 1
				if quiet >= quietNeeded:
					ended = True
					break
			else:
				quiet = 0
		if not ended and out:
			# fade out the last chunk so the cut is not audible
			a = array("h")
			a.frombytes(bytes(out[-4 * chunk:]))
			total = len(a)
			for i in range(total):
				a[i] = int(a[i] * (1.0 - i / float(total)))
			out[-4 * chunk:] = a.tobytes()
		self._clear()
		return bytes(out)

	def _block(self, blk):
		m = len(blk)
		ring = self.ring
		w0 = self.w
		for j in range(m):
			ring[(w0 + j) & MASK] = blk[j]
		L = [0.0] * m
		R = [0.0] * m
		W = self.W
		sr = self.sr
		voices = self._voices
		nv = len(voices) or 1
		rot = self.rotRate
		itdMax = self.itdMax
		rng = range(m)
		for k, v in enumerate(voices):
			# ---- pitch shifting
			if v.unity:
				off = w0 + RING - v.base
				y = [ring[(off + j) & MASK] for j in rng]
			else:
				ratio = v.ratio
				if v.vib:
					ratio *= 2.0 ** (v.vib * math.sin(v.lfoPhase) / 1200.0)
					v.lfoPhase = (v.lfoPhase + v.lfoInc * m) % TWO_PI
				inc = 1.0 - ratio
				d = v.d
				od = v.od
				fade = v.fade
				fl = v.fadeLen
				dmin = v.base
				dmax = v.base + W
				pos0 = w0 + RING
				y = [0.0] * m
				for j in rng:
					pos = pos0 + j
					rp = pos - d
					ip = int(rp)
					a = ring[ip & MASK]
					s = a + (ring[(ip + 1) & MASK] - a) * (rp - ip)
					if fade:
						rp = pos - od
						ip = int(rp)
						a = ring[ip & MASK]
						so = a + (ring[(ip + 1) & MASK] - a) * (rp - ip)
						s += (so - s) * (fade / fl)
						od += inc
						fade -= 1
					y[j] = s
					d += inc
					if d < dmin or d > dmax:
						# splice: jump by a lag that matches the waveform period
						up = d < dmin
						J = self._findJump(pos, d, up)
						od = d
						d = d + J if up else d - J
						fl = v.fadeMax
						fade = fl
				v.d = d
				v.od = od
				v.fade = fade
				v.fadeLen = fl
			# ---- position in space
			if rot:
				base = TWO_PI * rot / sr
				off = k * TWO_PI / nv
				p0 = math.sin(base * self.t + off) * 0.95
				p1 = math.sin(base * (self.t + m) + off) * 0.95
				pm = (p0 + p1) * 0.5
			else:
				p0 = p1 = pm = v.pan
			gl0, gr0 = panGains(p0)
			gl1, gr1 = panGains(p1)
			gn = v.gain
			gl0 *= gn
			gr0 *= gn
			gl1 *= gn
			gr1 *= gn
			yl = yr = y
			if itdMax:
				h = v.hist
				H = len(h)
				full = h + y
				itd = int(abs(pm) * itdMax + 0.5)
				far = full[H - itd:H - itd + m]
				v.hist = full[-H:] if H else []
				if pm > 0:
					yl = far
				elif pm < 0:
					yr = far
			dgl = (gl1 - gl0) / m
			dgr = (gr1 - gr0) / m
			gl = gl0
			gr = gr0
			for j in rng:
				L[j] += yl[j] * gl
				R[j] += yr[j] * gr
				gl += dgl
				gr += dgr
		self.w = (w0 + m) & MASK
		self.t += m
		if self.fxOn:
			self._echo(L, R, m)
		# ---- environment
		dry = self.dry
		if dry != 1.0:
			oL = [x * dry for x in L]
			oR = [x * dry for x in R]
		else:
			oL = L[:]
			oR = R[:]
		wet = self.wet
		taps = self.erTaps
		if wet or taps:
			er = self.envRing
			e0 = self.ew
			for j in rng:
				er[(e0 + j) & ENV_MASK] = (L[j] + R[j]) * 0.5
			eoff = e0 + ENV_RING
			for d, tl, tr in taps:
				o = eoff - d
				for j in rng:
					x = er[(o + j) & ENV_MASK]
					oL[j] += x * tl
					oR[j] += x * tr
			if wet:
				o = eoff - self.pre
				x = [er[(o + j) & ENV_MASK] * REVERB_INPUT for j in rng]
				rl = self._reverb(x, self.combL, self.apL)
				rr = self._reverb(x, self.combR, self.apR)
				for j in rng:
					oL[j] += rl[j] * wet
					oR[j] += rr[j] * wet
			self.ew = (e0 + m) & ENV_MASK
		mix = self.echoMix
		if mix:
			bl = self.echoL
			br = self.echoR
			idx = self.eidx
			n = len(bl)
			fb = self.efb
			ping = self.ping
			for j in rng:
				a = bl[idx]
				b = br[idx]
				if ping:
					bl[idx] = (L[j] + R[j]) * 0.5 + b * fb
					br[idx] = a * fb
				else:
					bl[idx] = L[j] + a * fb
					br[idx] = R[j] + b * fb
				oL[j] += a * mix
				oR[j] += b * mix
				idx += 1
				if idx == n:
					idx = 0
			self.eidx = idx
		# ---- master: width, low-pass, gain, limiter
		master = self.master
		width = self.width
		lpA = self.lpA
		lpB = 1.0 - lpA
		zl = self.lpL
		zr = self.lpR
		li = [0] * m
		ri = [0] * m
		tanh = math.tanh
		T = LIMIT_T
		K = LIMIT_K
		for j in rng:
			l = oL[j] * master
			r = oR[j] * master
			if width != 1.0:
				mid = (l + r) * 0.5
				side = (l - r) * 0.5 * width
				l = mid + side
				r = mid - side
			if lpA:
				zl = l * lpB + zl * lpA
				zr = r * lpB + zr * lpA
				l = zl
				r = zr
			if l > T:
				l = T + K * tanh((l - T) / K)
			elif l < -T:
				l = -T - K * tanh((-l - T) / K)
			if r > T:
				r = T + K * tanh((r - T) / K)
			elif r < -T:
				r = -T - K * tanh((-r - T) / K)
			li[j] = int(l)
			ri[j] = int(r)
		self.lpL = zl
		self.lpR = zr
		pk = max(max(li), -min(li), max(ri), -min(ri))
		return li, ri, pk

	def _echo(self, L, R, m):
		bl = self.fxL
		br = self.fxR
		mask = self.fxMask
		size = self.fxSize
		w = self.fxW
		D = self.fxD
		sp = self.fxSpread
		fb = self.fxFb
		mix = self.fxMix
		ping = self.fxType == "pingpong"
		taps = self.fxTaps
		pitch = self.fxPitch
		Wp = self.fxWp
		o = self.fxO
		oo = self.fxOo
		fade = self.fxFade
		fl = self.fxFadeMax
		inc = self.fxInc
		lpA = self.fxLpA
		lpB = 1.0 - lpA
		hpA = self.fxHpA
		zl, zr, hyl, hyr, hxl, hxr = self.fxZ
		# tape wow: delay modulation interpolated across the block
		wob = self.fxWob
		if wob:
			w0 = math.sin(self.fxWobPh) * wob
			self.fxWobPh = (self.fxWobPh + self.fxWobInc * m) % TWO_PI
			w1 = math.sin(self.fxWobPh) * wob
		else:
			w0 = w1 = 0.0
		dw = (w1 - w0) / m
		wo = w0
		for j in range(m):
			pos = w + size
			dl = D + wo
			dr = dl + sp
			wo += dw
			if pitch:
				# pitch shifter inside the echo (period-matched splices):
				# every repeat moves by the chosen interval
				rp = pos - (dl - Wp + o)
				ip = int(rp)
				a = bl[ip & mask]
				el = a + (bl[(ip + 1) & mask] - a) * (rp - ip)
				rp = pos - (dr - Wp + o)
				ip = int(rp)
				a = br[ip & mask]
				er = a + (br[(ip + 1) & mask] - a) * (rp - ip)
				if fade:
					k = fade / fl
					rp = pos - (dl - Wp + oo)
					ip = int(rp)
					a = bl[ip & mask]
					el += (a + (bl[(ip + 1) & mask] - a) * (rp - ip) - el) * k
					rp = pos - (dr - Wp + oo)
					ip = int(rp)
					a = br[ip & mask]
					er += (a + (br[(ip + 1) & mask] - a) * (rp - ip) - er) * k
					oo += inc
					fade -= 1
				o += inc
				if o < 0.0 or o > Wp:
					up = o < 0.0
					J = self._corrJump(bl, mask, int(pos - (dl - Wp + o)), Wp, up)
					oo = o
					o = o + J if up else o - J
					fade = fl
			else:
				rp = pos - dl
				ip = int(rp)
				a = bl[ip & mask]
				el = a + (bl[(ip + 1) & mask] - a) * (rp - ip)
				rp = pos - dr
				ip = int(rp)
				a = br[ip & mask]
				er = a + (br[(ip + 1) & mask] - a) * (rp - ip)
			if lpA:
				zl = el * lpB + zl * lpA
				zr = er * lpB + zr * lpA
				el = zl
				er = zr
			if hpA:
				hyl = hpA * (hyl + el - hxl)
				hxl = el
				hyr = hpA * (hyr + er - hxr)
				hxr = er
				el = hyl
				er = hyr
			x = L[j]
			y = R[j]
			if ping:
				bl[w] = (x + y) * 0.5 + er * fb
				br[w] = el * fb
			else:
				bl[w] = x + el * fb
				br[w] = y + er * fb
			if taps:
				ol = 0.0
				orr = 0.0
				for f, tl, tr in taps:
					rp = pos - f * dl
					ip = int(rp)
					a = bl[ip & mask]
					v = a + (bl[(ip + 1) & mask] - a) * (rp - ip)
					ol += v * tl
					orr += v * tr
				L[j] = x + ol * mix
				R[j] = y + orr * mix
			else:
				L[j] = x + el * mix
				R[j] = y + er * mix
			w = (w + 1) & mask
		self.fxW = w
		self.fxO = o
		self.fxOo = oo
		self.fxFade = fade
		self.fxZ = [zl, zr, hyl, hyr, hxl, hxr]

	def _reverb(self, x, combs, aps):
		m = len(x)
		acc = [0.0] * m
		fb = self.fb
		d1 = self.damp
		d2 = 1.0 - d1
		rng = range(m)
		for c in combs:
			buf = c[0]
			idx = c[1]
			st = c[2]
			n = len(buf)
			for j in rng:
				o = buf[idx]
				st = o * d2 + st * d1
				buf[idx] = x[j] + st * fb
				acc[j] += o
				idx += 1
				if idx == n:
					idx = 0
			c[1] = idx
			c[2] = st + 1e-18 - 1e-18
		for a in aps:
			buf = a[0]
			idx = a[1]
			n = len(buf)
			for j in rng:
				b = buf[idx]
				xi = acc[j]
				acc[j] = b - xi
				buf[idx] = xi + b * 0.5
				idx += 1
				if idx == n:
					idx = 0
			a[1] = idx
		return acc
