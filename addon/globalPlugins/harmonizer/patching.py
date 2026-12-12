# -*- coding: UTF-8 -*-
# Harmonizer for NVDA - hooking into NVDA's audio output (nvwave)
# Copyright (C) 2026 Jiří Holzinger
# This file is covered by the GNU General Public License version 2 or later.

"""Speech players (mono, 16-bit) are opened as stereo players and every chunk of
audio fed to them goes through the harmonizer engine. Works for all synthesizers
that play through NVDA's own audio output (eSpeak NG, Windows OneCore, SAPI 5 in
current NVDA versions, RHVoice and most add-on synthesizers)."""

import ctypes
import inspect

import nvwave
from logHandler import log

from . import dsp

_ORIG = "_harmonizerOriginals"
_errorLogged = [False]


def _classes():
	res = []
	for n in ("WavePlayer", "WasapiWavePlayer", "WinmmWavePlayer"):
		c = getattr(nvwave, n, None)
		if isinstance(c, type) and c not in res:
			res.append(c)
	return res


def _kind(purpose):
	if purpose is None:
		return "speech"
	name = str(getattr(purpose, "name", purpose)).upper()
	if "SOUND" in name:
		return "sound"
	return "speech"


def isActive(kind):
	cfg = dsp.getConfig()
	if not cfg or not cfg.get("enabled"):
		return False
	return kind == "speech" or bool(cfg.get("applyToSounds"))


def _toBytes(data, size):
	if isinstance(data, (bytes, bytearray, memoryview)):
		b = bytes(data)
		return b if size is None else b[:size]
	if size is None:
		return bytes(data)
	try:
		return ctypes.string_at(data, size)
	except (TypeError, ctypes.ArgumentError):
		return ctypes.string_at(ctypes.addressof(data), size)


def _makeInit(orig):
	try:
		sig = inspect.signature(orig)
	except (TypeError, ValueError):
		sig = None

	def __init__(self, *args, **kwargs):
		if sig is None or getattr(self, "_harmInit", False):
			return orig(self, *args, **kwargs)
		self._harmInit = True
		engine = None
		kind = None
		callArgs, callKw = args, kwargs
		try:
			ba = sig.bind(self, *args, **kwargs)
			ba.apply_defaults()
			a = ba.arguments
			kind = _kind(a.get("purpose"))
			if a.get("channels") == 1 and a.get("bitsPerSample") == 16:
				a["channels"] = 2
				engine = dsp.Engine(a.get("samplesPerSec") or 22050)
				callArgs, callKw = ba.args[1:], ba.kwargs
		except Exception:
			log.error("Harmonizer: cannot inspect WavePlayer arguments", exc_info=True)
			engine = None
			callArgs, callKw = args, kwargs
		self._harmEngine = engine
		self._harmKind = kind
		self._harmBusy = False
		try:
			orig(self, *callArgs, **callKw)
		finally:
			self._harmInit = False
	return __init__


def _makeFeed(orig):
	def feed(self, data, size=None, onDone=None):
		eng = getattr(self, "_harmEngine", None)
		if eng is None or getattr(self, "_harmBusy", False):
			return orig(self, data, size, onDone)
		self._harmBusy = True
		try:
			buf = _toBytes(data, size)
			try:
				out = eng.process(buf, isActive(self._harmKind))
			except Exception:
				if not _errorLogged[0]:
					_errorLogged[0] = True
					log.error("Harmonizer: processing failed", exc_info=True)
				eng.requestReset()
				out = eng.process(buf, False)
			return orig(self, out, len(out), onDone)
		finally:
			self._harmBusy = False
	return feed


def _makeIdle(orig):
	def idle(self, *args, **kwargs):
		eng = getattr(self, "_harmEngine", None)
		if eng is not None:
			eng.endOfUtterance()
		if eng is not None and not getattr(self, "_harmBusy", False) and eng.dirty:
			cfg = dsp.getConfig() or {}
			tailMax = cfg.get("tailMax", 0)
			if tailMax > 0 and isActive(self._harmKind):
				try:
					tail = eng.tail(tailMax)
					if tail:
						# _harmBusy makes our feed wrapper pass the data through unchanged
						self._harmBusy = True
						try:
							self.feed(tail, len(tail))
						finally:
							self._harmBusy = False
				except Exception:
					log.error("Harmonizer: tail failed", exc_info=True)
			else:
				eng.requestReset()
		return orig(self, *args, **kwargs)
	return idle


def _makeStop(orig):
	def stop(self, *args, **kwargs):
		eng = getattr(self, "_harmEngine", None)
		if eng is not None:
			eng.requestReset()
		return orig(self, *args, **kwargs)
	return stop


_FACTORIES = {
	"__init__": _makeInit,
	"feed": _makeFeed,
	"idle": _makeIdle,
	"stop": _makeStop,
}


def install():
	for cls in _classes():
		origs = cls.__dict__.get(_ORIG)
		if origs is None:
			origs = {}
			for name in _FACTORIES:
				m = cls.__dict__.get(name)
				if m is None:
					m = getattr(cls, name, None)
				if m is not None:
					origs[name] = m
			setattr(cls, _ORIG, origs)
		for name, orig in origs.items():
			setattr(cls, name, _FACTORIES[name](orig))
	log.debug("Harmonizer: audio output hooked")


def reloadSynth():
	"""Re-create the current synthesizer so that its player is opened in stereo."""
	try:
		import synthDriverHandler
		synth = synthDriverHandler.getSynth()
		if synth is None:
			return
		player = getattr(synth, "_player", None) or getattr(synth, "player", None)
		if player is not None and getattr(player, "_harmEngine", None) is not None:
			return
		synthDriverHandler.setSynth(synth.name)
	except Exception:
		log.error("Harmonizer: cannot reload synthesizer", exc_info=True)
