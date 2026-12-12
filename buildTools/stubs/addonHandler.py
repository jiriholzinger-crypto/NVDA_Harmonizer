"""Build/test stub of NVDA's addonHandler: _() returns the text unchanged."""
import builtins


def initTranslation():
	builtins._ = lambda s: s
