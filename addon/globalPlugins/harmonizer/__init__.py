# -*- coding: UTF-8 -*-
# Harmonizer for NVDA
# Turns NVDA speech into two-part and three-part harmonies, thirds and chords,
# placed in stereo / spatial environments.
# Copyright (C) 2026 Jiří Holzinger
# This file is covered by the GNU General Public License version 2 or later.

import wx

import addonHandler
import globalPluginHandler
import globalVars
import gui
import ui
import speech
from logHandler import log
from scriptHandler import script

from . import presets
from . import settings as st
from . import patching

addonHandler.initTranslation()

# Translators: category of the add-on in Input gestures and name of the add-on
CATEGORY = _("Harmonizer")


class GlobalPlugin(globalPluginHandler.GlobalPlugin):

	def __init__(self, *args, **kwargs):
		super().__init__(*args, **kwargs)
		self._panel = None
		if globalVars.appArgs.secure:
			return
		st.load()
		st.apply()
		patching.install()
		from .settingsPanel import HarmonizerPanel
		self._panel = HarmonizerPanel
		gui.settingsDialogs.NVDASettingsDialog.categoryClasses.append(HarmonizerPanel)
		# The synthesizer was created before add-ons were loaded; re-create it so that
		# its audio player is opened through the harmonizer.
		wx.CallAfter(patching.reloadSynth)
		log.info("Harmonizer loaded")

	def terminate(self):
		# The audio hooks stay installed until NVDA exits (removing them would leave the
		# already opened stereo players without conversion). Only the panel is removed.
		if self._panel is not None:
			try:
				gui.settingsDialogs.NVDASettingsDialog.categoryClasses.remove(self._panel)
			except ValueError:
				pass
		super().terminate()

	# ---------------------------------------------------------------- helpers
	def _cycle(self, items, current, step):
		ids = [i for i, n in items]
		if not ids:
			return None
		idx = ids.index(current) if current in ids else (-1 if step > 0 else 0)
		return ids[(idx + step) % len(ids)]

	def _changeHarmony(self, step):
		cfg = st.get()
		items = presets.harmonyList(cfg)
		pid = self._cycle(items, cfg.get("harmonyPreset"), step)
		voices = presets.harmonyVoices(pid, cfg) if pid else None
		if voices is None:
			return
		cfg["voices"] = voices
		cfg["harmonyPreset"] = pid
		self._announce(presets.name(pid, items))

	def _changeEnvironment(self, step):
		cfg = st.get()
		items = presets.environmentList(cfg)
		pid = self._cycle(items, cfg.get("environmentPreset"), step)
		env = presets.environment(pid, cfg) if pid else None
		if env is None:
			return
		cfg["env"] = env
		cfg["environmentPreset"] = pid
		self._announce(presets.name(pid, items))

	def _changeEcho(self, step):
		cfg = st.get()
		items = presets.echoList(cfg)
		pid = self._cycle(items, cfg.get("echoPreset"), step)
		fx = presets.echo(pid, cfg) if pid else None
		if fx is None:
			return
		cfg["echoFx"] = fx
		cfg["echoPreset"] = pid
		self._announce(presets.name(pid, items))

	def _announce(self, text):
		# Apply the new sound at once: drop speech still playing with the old preset
		# and say the preset name already with the new effect.
		st.apply()
		speech.cancelSpeech()
		ui.message(text)
		st.save()

	# ---------------------------------------------------------------- scripts
	@script(
		# Translators: input gesture description
		description=_("Turns the harmonizer on or off"),
		category=CATEGORY,
		gesture="kb:NVDA+alt+h",
	)
	def script_toggle(self, gesture):
		cfg = st.get()
		cfg["enabled"] = not cfg.get("enabled")
		self._announce(_("Harmonizer on") if cfg["enabled"] else _("Harmonizer off"))

	@script(
		description=_("Switches to the next harmony preset"),
		category=CATEGORY,
		gesture="kb:NVDA+alt+j",
	)
	def script_nextHarmony(self, gesture):
		self._changeHarmony(1)

	@script(
		description=_("Switches to the previous harmony preset"),
		category=CATEGORY,
		gesture="kb:NVDA+alt+shift+j",
	)
	def script_previousHarmony(self, gesture):
		self._changeHarmony(-1)

	@script(
		description=_("Switches to the next spatial environment"),
		category=CATEGORY,
		gesture="kb:NVDA+alt+k",
	)
	def script_nextEnvironment(self, gesture):
		self._changeEnvironment(1)

	@script(
		description=_("Switches to the previous spatial environment"),
		category=CATEGORY,
		gesture="kb:NVDA+alt+shift+k",
	)
	def script_previousEnvironment(self, gesture):
		self._changeEnvironment(-1)

	@script(
		description=_("Switches to the next echo effect"),
		category=CATEGORY,
		gesture="kb:NVDA+alt+l",
	)
	def script_nextEcho(self, gesture):
		self._changeEcho(1)

	@script(
		description=_("Switches to the previous echo effect"),
		category=CATEGORY,
		gesture="kb:NVDA+alt+shift+l",
	)
	def script_previousEcho(self, gesture):
		self._changeEcho(-1)

	@script(
		description=_("Reports the current harmony, environment and echo"),
		category=CATEGORY,
		gesture="kb:NVDA+alt+shift+h",
	)
	def script_report(self, gesture):
		cfg = st.get()
		h = presets.name(cfg.get("harmonyPreset"), presets.harmonyList(cfg))
		e = presets.name(cfg.get("environmentPreset"), presets.environmentList(cfg))
		x = presets.name(cfg.get("echoPreset", "off"), presets.echoList(cfg))
		if cfg.get("enabled"):
			msg = _("Harmonizer on. Harmony: {harmony}. Environment: {environment}. Echo: {echo}.")
		else:
			msg = _("Harmonizer off. Harmony: {harmony}. Environment: {environment}. Echo: {echo}.")
		ui.message(msg.format(harmony=h, environment=e, echo=x))

	@script(
		description=_("Opens the harmonizer settings"),
		category=CATEGORY,
	)
	def script_openSettings(self, gesture):
		if self._panel is not None:
			wx.CallAfter(gui.mainFrame.popupSettingsDialog, gui.settingsDialogs.NVDASettingsDialog, self._panel)
