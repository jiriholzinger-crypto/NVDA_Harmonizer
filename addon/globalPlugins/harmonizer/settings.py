# -*- coding: UTF-8 -*-
# Harmonizer for NVDA - settings storage (JSON file in the NVDA user configuration folder)
# Copyright (C) 2026 Jiří Holzinger
# This file is covered by the GNU General Public License version 2 or later.

import copy
import json
import os

import globalVars
from logHandler import log

from . import dsp, presets

FILE_NAME = "harmonizer.json"


def _defaults():
	return dict(
		enabled=True,
		applyToSounds=False,
		harmonyPreset="none",
		environmentPreset="dry",
		voices=presets.harmonyVoices("none", {}),
		env=presets.environment("dry", {}),
		echoPreset="off",
		echoFx=presets.echo("off", {}),
		masterGain=100,
		autoLevel=True,
		alignDry=True,
		window=40,
		tailMax=1000,
		livePreview=True,
		customHarmonies={},
		customEnvironments={},
		customEchoes={},
	)


_current = _defaults()


def _path():
	return os.path.join(globalVars.appArgs.configPath, FILE_NAME)


def load():
	global _current
	cfg = _defaults()
	try:
		p = _path()
		if os.path.isfile(p):
			with open(p, "r", encoding="utf-8") as f:
				data = json.load(f)
			if isinstance(data, dict):
				cfg.update(data)
	except Exception:
		log.error("Harmonizer: cannot load settings", exc_info=True)
	cfg["voices"] = presets.normalizeVoices(cfg.get("voices"))
	cfg["env"] = presets.normalizeEnv(cfg.get("env"))
	cfg["echoFx"] = presets.normalizeEcho(cfg.get("echoFx"))
	_current = cfg


def save():
	try:
		with open(_path(), "w", encoding="utf-8") as f:
			json.dump(_current, f, ensure_ascii=False, indent=1)
	except Exception:
		log.error("Harmonizer: cannot save settings", exc_info=True)


def get():
	return _current


def set(cfg):
	global _current
	_current = copy.deepcopy(cfg)


def apply(cfg=None):
	"""Send settings (saved ones by default) to the audio engine."""
	dsp.setConfig(copy.deepcopy(cfg if cfg is not None else _current))
