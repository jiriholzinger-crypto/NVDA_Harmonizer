# -*- coding: UTF-8 -*-
# Harmonizer for NVDA - settings panel
# Copyright (C) 2026 Jiří Holzinger
# This file is covered by the GNU General Public License version 2 or later.

import copy

import wx
import gui
from gui import guiHelper, nvdaControls
from gui.settingsDialogs import SettingsPanel
import speech
import addonHandler

from . import presets
from . import settings as st

addonHandler.initTranslation()

VOICE_FIELDS = (
	# Translators: label of a spin control in the voice editor
	("semi", _("&Interval in semitones (+ up, - down):"), -24, 24),
	("cents", _("Fine tuning in &cents:"), -100, 100),
	("gain", _("Voice vol&ume (%):"), 0, 150),
	("pan", _("Voice &position (-100 left, 0 centre, 100 right):"), -100, 100),
	("delay", _("Voice &delay (ms):"), 0, 80),
	("vib", _("Vi&brato / natural wobble (cents):"), 0, 50),
)

ENV_FIELDS = (
	("dry", _("Direct sound level (%):"), 0, 100),
	("rev", _("&Reverb amount (%):"), 0, 100),
	("size", _("Room si&ze (%):"), 0, 100),
	("damp", _("Reverb damping - darker sound (%):"), 0, 100),
	("pre", _("Reverb pre-delay (ms):"), 0, 250),
	("er", _("Early reflections from walls (%):"), 0, 100),
	("width", _("Stereo &width (%):"), 0, 200),
	("spread", _("Voice spread in space (%):"), 0, 100),
	("rotate", _("Voice rotation speed (0 = off):"), 0, 100),
	("echo", _("Echo delay (ms, 0 = off):"), 0, 1000),
	("echofb", _("Echo repeats (feedback %):"), 0, 90),
	("echomix", _("Echo level (%):"), 0, 100),
	("lowpass", _("Low-pass filter (Hz, 0 = off):"), 0, 20000),
)

ECHO_FIELDS = (
	("time", _("Echo &time (ms):"), 2, 2000),
	("fb", _("Echo repeats - feedback (%):"), 0, 95),
	("mix", _("Echo volume (%):"), 0, 100),
	("spread", _("Right channel echo offset (ms):"), 0, 300),
	("lowpass", _("Echo tone: low-pass, darker (Hz, 0 = off):"), 0, 20000),
	("highpass", _("Echo tone: high-pass, thinner (Hz, 0 = off):"), 0, 5000),
	("wobble", _("Tape wobble (%):"), 0, 100),
	("pitch", _("Pitch change on every repeat (semitones):"), -24, 24),
)

ENV_BOOLS = (
	("binaural", _("Headphone mode (binaural time difference between ears)")),
	("pingpong", _("Ping-pong echo (alternating left and right)")),
)


def _group(parentHelper, panel, label):
	sizer = wx.StaticBoxSizer(wx.VERTICAL, panel, label=label)
	box = sizer.GetStaticBox()
	helper = guiHelper.BoxSizerHelper(box, sizer=sizer)
	parentHelper.addItem(helper)
	return helper, box


class HarmonizerPanel(SettingsPanel):
	# Translators: title of the settings category
	title = _("Harmonizer")

	def makeSettings(self, settingsSizer):
		self.work = copy.deepcopy(st.get())
		self.curVoice = 0
		self._loading = True
		sh = guiHelper.BoxSizerHelper(self, sizer=settingsSizer)

		self.enabledCb = sh.addItem(wx.CheckBox(self, label=_("&Enable harmonizer")))
		self.enabledCb.SetValue(bool(self.work["enabled"]))
		self.soundsCb = sh.addItem(wx.CheckBox(self, label=_("Apply also to NVDA &sounds (mono sounds only)")))
		self.soundsCb.SetValue(bool(self.work["applyToSounds"]))
		self.liveCb = sh.addItem(wx.CheckBox(self, label=_("&Instant preview - every change is heard immediately")))
		self.liveCb.SetValue(bool(self.work.get("livePreview", True)))
		self.liveCb.Bind(wx.EVT_CHECKBOX, self.onLiveToggle)
		for c in (self.enabledCb, self.soundsCb):
			c.Bind(wx.EVT_CHECKBOX, self.onLive)

		# ---------------- harmony
		hh, hb = _group(sh, self, _("Harmony - voices"))
		self.harmChoice = hh.addLabeledControl(_("&Harmony preset:"), wx.Choice, choices=[])
		self.harmChoice.Bind(wx.EVT_CHOICE, self.onHarmonyPreset)
		self._fillHarmony(self.work.get("harmonyPreset"))
		bh = guiHelper.ButtonHelper(wx.HORIZONTAL)
		bh.addButton(hb, label=_("Save harmony as custom preset...")).Bind(wx.EVT_BUTTON, self.onSaveHarmony)
		bh.addButton(hb, label=_("Delete custom harmony preset")).Bind(wx.EVT_BUTTON, self.onDeleteHarmony)
		hh.addItem(bh)
		self.voiceChoice = hh.addLabeledControl(_("Edited &voice:"), wx.Choice, choices=self._voiceLabels())
		self.voiceChoice.SetSelection(0)
		self.voiceChoice.Bind(wx.EVT_CHOICE, self.onVoiceChoice)
		self.voiceOn = hh.addItem(wx.CheckBox(hb, label=_("Voice is &active")))
		self.voiceOn.Bind(wx.EVT_CHECKBOX, self.onVoiceEdit)
		self.voiceCtrls = {}
		for key, label, lo, hi in VOICE_FIELDS:
			c = hh.addLabeledControl(label, nvdaControls.SelectOnFocusSpinCtrl, min=lo, max=hi, initial=0)
			c.Bind(wx.EVT_SPINCTRL, self.onVoiceEdit)
			c.Bind(wx.EVT_TEXT, self.onVoiceEdit)
			self.voiceCtrls[key] = c
		self._loadVoice()

		# ---------------- environment
		eh, eb = _group(sh, self, _("Space - stereo environment"))
		self.envChoice = eh.addLabeledControl(_("E&nvironment preset:"), wx.Choice, choices=[])
		self.envChoice.Bind(wx.EVT_CHOICE, self.onEnvironmentPreset)
		self._fillEnvironment(self.work.get("environmentPreset"))
		bh = guiHelper.ButtonHelper(wx.HORIZONTAL)
		bh.addButton(eb, label=_("Save environment as custom preset...")).Bind(wx.EVT_BUTTON, self.onSaveEnvironment)
		bh.addButton(eb, label=_("Delete custom environment preset")).Bind(wx.EVT_BUTTON, self.onDeleteEnvironment)
		eh.addItem(bh)
		self.envCtrls = {}
		for key, label, lo, hi in ENV_FIELDS:
			c = eh.addLabeledControl(label, nvdaControls.SelectOnFocusSpinCtrl, min=lo, max=hi, initial=0)
			c.Bind(wx.EVT_SPINCTRL, self.onLive)
			c.Bind(wx.EVT_TEXT, self.onLive)
			self.envCtrls[key] = c
		self.envBools = {}
		for key, label in ENV_BOOLS:
			c = eh.addItem(wx.CheckBox(eb, label=label))
			c.Bind(wx.EVT_CHECKBOX, self.onLive)
			self.envBools[key] = c
		self._loadEnv()

		# ---------------- echo
		xh, xb = _group(sh, self, _("Echo effects"))
		self.echoChoice = xh.addLabeledControl(_("E&cho preset:"), wx.Choice, choices=[])
		self.echoChoice.Bind(wx.EVT_CHOICE, self.onEchoPreset)
		self._fillEcho(self.work.get("echoPreset"))
		bh = guiHelper.ButtonHelper(wx.HORIZONTAL)
		bh.addButton(xb, label=_("Save echo as custom preset...")).Bind(wx.EVT_BUTTON, self.onSaveEcho)
		bh.addButton(xb, label=_("Delete custom echo preset")).Bind(wx.EVT_BUTTON, self.onDeleteEcho)
		xh.addItem(bh)
		self.echoTypeIds = [i for i, n in presets.ECHO_TYPE_NAMES]
		self.echoType = xh.addLabeledControl(_("Echo type:"), wx.Choice, choices=[n for i, n in presets.ECHO_TYPE_NAMES])
		self.echoType.Bind(wx.EVT_CHOICE, self.onLive)
		self.echoCtrls = {}
		for key, label, lo, hi in ECHO_FIELDS:
			c = xh.addLabeledControl(label, nvdaControls.SelectOnFocusSpinCtrl, min=lo, max=hi, initial=lo)
			c.Bind(wx.EVT_SPINCTRL, self.onLive)
			c.Bind(wx.EVT_TEXT, self.onLive)
			self.echoCtrls[key] = c
		self._loadEcho()

		# ---------------- general
		gh, gb = _group(sh, self, _("General"))
		self.masterCtrl = gh.addLabeledControl(_("&Master volume (%):"), nvdaControls.SelectOnFocusSpinCtrl, min=0, max=300, initial=int(self.work["masterGain"]))
		self.autoLevelCb = gh.addItem(wx.CheckBox(gb, label=_("Automatic level (keeps the same loudness with more voices)")))
		self.autoLevelCb.SetValue(bool(self.work["autoLevel"]))
		self.alignCb = gh.addItem(wx.CheckBox(gb, label=_("Align the original voice with the harmony voices")))
		self.alignCb.SetValue(bool(self.work["alignDry"]))
		self.windowCtrl = gh.addLabeledControl(_("Pitch shifter window (ms, larger = smoother, more latency):"), nvdaControls.SelectOnFocusSpinCtrl, min=20, max=100, initial=int(self.work["window"]))
		self.tailCtrl = gh.addLabeledControl(_("Maximum decay after speech ends (ms, 0 = cut off):"), nvdaControls.SelectOnFocusSpinCtrl, min=0, max=5000, initial=int(self.work["tailMax"]))

		for c in (self.masterCtrl, self.windowCtrl, self.tailCtrl):
			c.Bind(wx.EVT_SPINCTRL, self.onLive)
			c.Bind(wx.EVT_TEXT, self.onLive)
		for c in (self.autoLevelCb, self.alignCb):
			c.Bind(wx.EVT_CHECKBOX, self.onLive)

		self.testBtn = sh.addItem(wx.Button(self, label=_("&Test harmonizer")))
		self.testBtn.Bind(wx.EVT_BUTTON, self.onTest)
		self._loading = False

	# ---------------------------------------------------------------- helpers
	def _fillHarmony(self, select):
		self.harmItems = presets.harmonyList(self.work)
		self.harmChoice.SetItems([n for i, n in self.harmItems])
		ids = [i for i, n in self.harmItems]
		if select in ids:
			self.harmChoice.SetSelection(ids.index(select))

	def _fillEnvironment(self, select):
		self.envItems = presets.environmentList(self.work)
		self.envChoice.SetItems([n for i, n in self.envItems])
		ids = [i for i, n in self.envItems]
		if select in ids:
			self.envChoice.SetSelection(ids.index(select))

	def _fillEcho(self, select):
		self.echoItems = presets.echoList(self.work)
		self.echoChoice.SetItems([n for i, n in self.echoItems])
		ids = [i for i, n in self.echoItems]
		if select in ids:
			self.echoChoice.SetSelection(ids.index(select))

	def _loadEcho(self):
		prev = self._loading
		self._loading = True
		try:
			fx = self.work["echoFx"]
			t = fx.get("type", "off")
			self.echoType.SetSelection(self.echoTypeIds.index(t) if t in self.echoTypeIds else 0)
			for key, c in self.echoCtrls.items():
				c.SetValue(int(round(fx.get(key, 0))))
		finally:
			self._loading = prev

	def _storeEcho(self):
		fx = self.work["echoFx"]
		sel = self.echoType.GetSelection()
		fx["type"] = self.echoTypeIds[sel] if sel >= 0 else "off"
		for key, c in self.echoCtrls.items():
			fx[key] = c.GetValue()

	def _voiceLabels(self):
		return [presets.voiceLabel(i, v) for i, v in enumerate(self.work["voices"])]

	def _refreshVoiceLabels(self):
		for i, label in enumerate(self._voiceLabels()):
			if self.voiceChoice.GetString(i) != label:
				self.voiceChoice.SetString(i, label)

	def _loadVoice(self):
		prev = self._loading
		self._loading = True
		try:
			v = self.work["voices"][self.curVoice]
			self.voiceOn.SetValue(bool(v.get("on")))
			for key, c in self.voiceCtrls.items():
				c.SetValue(int(round(v.get(key, 0))))
		finally:
			self._loading = prev

	def _storeVoice(self):
		v = self.work["voices"][self.curVoice]
		v["on"] = self.voiceOn.GetValue()
		for key, c in self.voiceCtrls.items():
			v[key] = c.GetValue()

	def _loadEnv(self):
		prev = self._loading
		self._loading = True
		try:
			env = self.work["env"]
			for key, c in self.envCtrls.items():
				c.SetValue(int(round(env.get(key, 0))))
			for key, c in self.envBools.items():
				c.SetValue(bool(env.get(key)))
		finally:
			self._loading = prev

	def _storeEnv(self):
		env = self.work["env"]
		for key, c in self.envCtrls.items():
			env[key] = c.GetValue()
		for key, c in self.envBools.items():
			env[key] = c.GetValue()

	def _collect(self):
		self._storeVoice()
		self._storeEnv()
		self._storeEcho()
		w = self.work
		w["enabled"] = self.enabledCb.GetValue()
		w["applyToSounds"] = self.soundsCb.GetValue()
		w["masterGain"] = self.masterCtrl.GetValue()
		w["autoLevel"] = self.autoLevelCb.GetValue()
		w["alignDry"] = self.alignCb.GetValue()
		w["window"] = self.windowCtrl.GetValue()
		w["tailMax"] = self.tailCtrl.GetValue()
		w["livePreview"] = self.liveCb.GetValue()

	def _preview(self):
		"""Instant preview: send the dialog's current values to the engine right away,
		so the next speech (e.g. NVDA reading the newly selected preset) uses them."""
		if self._loading or not self.liveCb.GetValue():
			return
		self._collect()
		st.apply(self.work)

	def _askName(self, title):
		dlg = wx.TextEntryDialog(self, _("Preset name:"), title)
		try:
			if dlg.ShowModal() != wx.ID_OK:
				return None
			name = dlg.GetValue().strip()
		finally:
			dlg.Destroy()
		return name or None

	# ---------------------------------------------------------------- events
	def onHarmonyPreset(self, evt):
		sel = self.harmChoice.GetSelection()
		if sel < 0:
			return
		pid = self.harmItems[sel][0]
		voices = presets.harmonyVoices(pid, self.work)
		if voices is None:
			return
		self.work["voices"] = voices
		self.work["harmonyPreset"] = pid
		self._refreshVoiceLabels()
		self._loadVoice()
		self._preview()

	def onVoiceChoice(self, evt):
		self._storeVoice()
		self.curVoice = max(0, self.voiceChoice.GetSelection())
		self._loadVoice()

	def onVoiceEdit(self, evt):
		if self._loading:
			return
		self._storeVoice()
		self._refreshVoiceLabels()
		self._preview()

	def onLive(self, evt):
		self._preview()

	def onLiveToggle(self, evt):
		if self.liveCb.GetValue():
			self._preview()
		else:
			st.apply()

	def onEnvironmentPreset(self, evt):
		sel = self.envChoice.GetSelection()
		if sel < 0:
			return
		pid = self.envItems[sel][0]
		env = presets.environment(pid, self.work)
		if env is None:
			return
		self.work["env"] = env
		self.work["environmentPreset"] = pid
		self._loadEnv()
		self._preview()

	def onSaveHarmony(self, evt):
		self._storeVoice()
		name = self._askName(_("Save harmony preset"))
		if not name:
			return
		self.work.setdefault("customHarmonies", {})[name] = copy.deepcopy(self.work["voices"])
		self.work["harmonyPreset"] = presets.CUSTOM + name
		self._fillHarmony(self.work["harmonyPreset"])
		self.harmChoice.SetFocus()

	def onDeleteHarmony(self, evt):
		sel = self.harmChoice.GetSelection()
		if sel < 0 or not self.harmItems[sel][0].startswith(presets.CUSTOM):
			gui.messageBox(_("Select a custom harmony preset first."), _("Harmonizer"), wx.OK | wx.ICON_INFORMATION, self)
			return
		name = self.harmItems[sel][0][len(presets.CUSTOM):]
		if gui.messageBox(_("Delete preset {name}?").format(name=name), _("Harmonizer"), wx.YES_NO | wx.ICON_QUESTION, self) != wx.YES:
			return
		self.work.get("customHarmonies", {}).pop(name, None)
		self._fillHarmony(None)
		self.harmChoice.SetFocus()

	def onSaveEnvironment(self, evt):
		self._storeEnv()
		name = self._askName(_("Save environment preset"))
		if not name:
			return
		self.work.setdefault("customEnvironments", {})[name] = copy.deepcopy(self.work["env"])
		self.work["environmentPreset"] = presets.CUSTOM + name
		self._fillEnvironment(self.work["environmentPreset"])
		self.envChoice.SetFocus()

	def onDeleteEnvironment(self, evt):
		sel = self.envChoice.GetSelection()
		if sel < 0 or not self.envItems[sel][0].startswith(presets.CUSTOM):
			gui.messageBox(_("Select a custom environment preset first."), _("Harmonizer"), wx.OK | wx.ICON_INFORMATION, self)
			return
		name = self.envItems[sel][0][len(presets.CUSTOM):]
		if gui.messageBox(_("Delete preset {name}?").format(name=name), _("Harmonizer"), wx.YES_NO | wx.ICON_QUESTION, self) != wx.YES:
			return
		self.work.get("customEnvironments", {}).pop(name, None)
		self._fillEnvironment(None)
		self.envChoice.SetFocus()

	def onEchoPreset(self, evt):
		sel = self.echoChoice.GetSelection()
		if sel < 0:
			return
		pid = self.echoItems[sel][0]
		fx = presets.echo(pid, self.work)
		if fx is None:
			return
		self.work["echoFx"] = fx
		self.work["echoPreset"] = pid
		self._loadEcho()
		self._preview()

	def onSaveEcho(self, evt):
		self._storeEcho()
		name = self._askName(_("Save echo preset"))
		if not name:
			return
		self.work.setdefault("customEchoes", {})[name] = copy.deepcopy(self.work["echoFx"])
		self.work["echoPreset"] = presets.CUSTOM + name
		self._fillEcho(self.work["echoPreset"])
		self.echoChoice.SetFocus()

	def onDeleteEcho(self, evt):
		sel = self.echoChoice.GetSelection()
		if sel < 0 or not self.echoItems[sel][0].startswith(presets.CUSTOM):
			gui.messageBox(_("Select a custom echo preset first."), _("Harmonizer"), wx.OK | wx.ICON_INFORMATION, self)
			return
		name = self.echoItems[sel][0][len(presets.CUSTOM):]
		if gui.messageBox(_("Delete preset {name}?").format(name=name), _("Harmonizer"), wx.YES_NO | wx.ICON_QUESTION, self) != wx.YES:
			return
		self.work.get("customEchoes", {}).pop(name, None)
		self._fillEcho(None)
		self.echoChoice.SetFocus()

	def onTest(self, evt):
		self._collect()
		cfg = copy.deepcopy(self.work)
		cfg["enabled"] = True
		st.apply(cfg)
		speech.cancelSpeech()
		wx.CallLater(150, speech.speakMessage, _(
			"This is a test of the harmonizer. One, two, three, four, five. "
			"The quick brown fox jumps over the lazy dog."))

	def onSave(self):
		self._collect()
		st.set(self.work)
		st.save()
		st.apply()

	def onDiscard(self):
		st.apply()
