"""Minimal stand-in for NVDA's nvwave used by the tests (records what is fed)."""
import ctypes
import enum


class AudioPurpose(enum.Enum):
	SPEECH = enum.auto()
	SOUNDS = enum.auto()


class WasapiWavePlayer:
	def __init__(self, channels, samplesPerSec, bitsPerSample, outputDevice=-1, closeWhenIdle=False,
			wantDucking=True, buffered=False, purpose=AudioPurpose.SPEECH):
		self.channels = channels
		self.fed = []

	def feed(self, data, size=None, onDone=None):
		if size is None:
			size = len(data)
		self.fed.append(data[:size] if isinstance(data, bytes) else ctypes.string_at(data, size))
		if onDone:
			onDone()

	def idle(self):
		self.fed.append("IDLE")

	def stop(self):
		self.fed.append("STOP")


WavePlayer = WasapiWavePlayer
