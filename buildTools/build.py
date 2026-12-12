# -*- coding: UTF-8 -*-
# Harmonizer for NVDA - build script
# Copyright (C) 2026 Jiří Holzinger
# This file is covered by the GNU General Public License version 2 or later.
"""Builds the NVDA add-on package. Needs only Python 3.8+ (no SCons, no gettext tools).

Steps:
  1. copy addon/ to build/addon (the source tree stays clean)
  2. set version (from --version, a git tag in GitHub Actions, or manifest.ini)
  3. extract translatable strings -> dist/harmonizer.pot
  4. compile every addon/locale/<lang>/LC_MESSAGES/nvda.po -> nvda.mo (reports missing strings)
  5. generate doc/<lang>/readme.html with the preset lists
  6. zip -> dist/harmonizer-<version>.nvda-addon (+ .sha256 for the NVDA Add-on Store)

Usage:
  python buildTools/build.py [--version 1.4.0] [--strict] [--out dist]
"""

import argparse
import hashlib
import html
import importlib.util
import os
import re
import shutil
import struct
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "addon")
BUILD = os.path.join(ROOT, "build")
PKG = os.path.join(SRC, "globalPlugins", "harmonizer")
STUBS = os.path.join(ROOT, "buildTools", "stubs")
ADDON_NAME = "harmonizer"


# ---------------------------------------------------------------- gettext helpers
def extractStrings():
	ids = []
	for fn in sorted(os.listdir(PKG)):
		if not fn.endswith(".py"):
			continue
		src = open(os.path.join(PKG, fn), encoding="utf-8").read()
		for m in re.finditer(r'_\(\s*((?:"(?:[^"\\]|\\.)*"\s*)+)\)', src):
			parts = re.findall(r'"((?:[^"\\]|\\.)*)"', m.group(1))
			s = "".join(_unescape(p) for p in parts)
			if s not in ids:
				ids.append(s)
	return ids


def _unescape(s):
	return re.sub(r'\\(.)', lambda m: {"n": "\n", "t": "\t"}.get(m.group(1), m.group(1)), s)


def _poEscape(s):
	return s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\t", "\\t")


def parsePo(path):
	"""Minimal .po parser (msgid / msgstr, multi-line strings, fuzzy skipped; no plurals/contexts)."""
	catalog = {}
	entry = {"id": None, "str": None, "fuzzy": False}
	pendingFuzzy = False
	cur = None

	def flush():
		if entry["id"] is not None and entry["str"] is not None and not entry["fuzzy"]:
			catalog[entry["id"]] = entry["str"]
	for raw in open(path, encoding="utf-8"):
		line = raw.strip()
		if line.startswith("#,") and "fuzzy" in line:
			pendingFuzzy = True
			continue
		if not line or line.startswith("#"):
			continue
		if line.startswith("msgid "):
			flush()
			entry = {"id": _unescape(line[6:].strip()[1:-1]), "str": None, "fuzzy": pendingFuzzy}
			pendingFuzzy = False
			cur = "id"
		elif line.startswith("msgstr "):
			entry["str"] = _unescape(line[7:].strip()[1:-1])
			cur = "str"
		elif line.startswith('"') and cur:
			entry[cur] = (entry[cur] or "") + _unescape(line[1:-1])
	flush()
	return catalog


def writePot(path, ids, version):
	with open(path, "w", encoding="utf-8") as f:
		f.write('msgid ""\nmsgstr ""\n')
		f.write('"Project-Id-Version: %s %s\\n"\n' % (ADDON_NAME, version))
		f.write('"MIME-Version: 1.0\\n"\n"Content-Type: text/plain; charset=UTF-8\\n"\n"Content-Transfer-Encoding: 8bit\\n"\n')
		for s in ids:
			f.write('\nmsgid "%s"\nmsgstr ""\n' % _poEscape(s))


def writeMo(path, catalog):
	keys = sorted(catalog)
	ids = b""
	strs = b""
	offsets = []
	for k in keys:
		kb = k.encode("utf-8")
		vb = catalog[k].encode("utf-8")
		offsets.append((len(ids), len(kb), len(strs), len(vb)))
		ids += kb + b"\0"
		strs += vb + b"\0"
	n = len(keys)
	keystart = 7 * 4 + 16 * n
	valuestart = keystart + len(ids)
	koffsets = []
	voffsets = []
	for o1, l1, o2, l2 in offsets:
		koffsets += [l1, o1 + keystart]
		voffsets += [l2, o2 + valuestart]
	out = struct.pack("Iiiiiii", 0x950412de, 0, n, 7 * 4, 7 * 4 + n * 8, 0, 0)
	out += struct.pack("%di" % len(koffsets), *koffsets)
	out += struct.pack("%di" % len(voffsets), *voffsets)
	out += ids + strs
	with open(path, "wb") as f:
		f.write(out)


# ---------------------------------------------------------------- docs
def loadPresets():
	"""Import presets.py directly (without NVDA) using the build stubs."""
	if STUBS not in sys.path:
		sys.path.insert(0, STUBS)
	spec = importlib.util.spec_from_file_location("harmonizer_presets", os.path.join(PKG, "presets.py"))
	mod = importlib.util.module_from_spec(spec)
	spec.loader.exec_module(mod)
	return mod


def makeDocs(staging, version, catalogs):
	sys.path.insert(0, os.path.join(ROOT, "buildTools"))
	import docs
	presets = loadPresets()
	lists = (
		[n for i, n, v in presets.HARMONIES],
		[n for i, n, e in presets.ENVIRONMENTS],
		[n for i, n, x in presets.ECHOES],
	)

	def render(template, tr):
		args = []
		for names in lists:
			args.append(len(names))
			args.append("<ul>\n" + "".join("<li>%s</li>\n" % html.escape(tr(n)) for n in names) + "</ul>\n")
		return template.replace("__VERSION__", version) % tuple(args)
	docTemplates = {"en": docs.EN_DOC, "cs": docs.CS_DOC}
	for lang, template in docTemplates.items():
		cat = catalogs.get(lang, {})
		d = os.path.join(staging, "doc", lang)
		os.makedirs(d, exist_ok=True)
		with open(os.path.join(d, "readme.html"), "w", encoding="utf-8") as f:
			f.write(render(template, lambda s: cat.get(s) or s))


# ---------------------------------------------------------------- main
def detectVersion(arg):
	if arg:
		return arg.lstrip("v")
	if os.environ.get("GITHUB_REF_TYPE") == "tag":
		return os.environ.get("GITHUB_REF_NAME", "").lstrip("v")
	m = re.search(r"^version\s*=\s*(\S+)", open(os.path.join(SRC, "manifest.ini"), encoding="utf-8").read(), re.M)
	return m.group(1)


def setManifest(path, version):
	text = open(path, encoding="utf-8").read()
	text = re.sub(r"^version\s*=.*$", "version = %s" % version, text, flags=re.M)
	repo = os.environ.get("GITHUB_REPOSITORY")
	if repo:
		text = re.sub(r"^url\s*=.*$", "url = https://github.com/%s" % repo, text, flags=re.M)
	with open(path, "w", encoding="utf-8") as f:
		f.write(text)


def main():
	ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
	ap.add_argument("--version", help="version to build (default: git tag in CI, else manifest.ini)")
	ap.add_argument("--strict", action="store_true", help="fail when a translation is missing")
	ap.add_argument("--out", default=os.path.join(ROOT, "dist"), help="output folder")
	args = ap.parse_args()

	version = detectVersion(args.version)
	if not re.match(r"^\d+\.\d+(\.\d+)?$", version):
		sys.exit("Invalid version: %r (expected e.g. 1.3.0)" % version)
	os.makedirs(args.out, exist_ok=True)
	staging = os.path.join(BUILD, "addon")
	if os.path.isdir(BUILD):
		shutil.rmtree(BUILD)
	shutil.copytree(SRC, staging, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.mo", "doc"))
	setManifest(os.path.join(staging, "manifest.ini"), version)

	ids = extractStrings()
	writePot(os.path.join(args.out, ADDON_NAME + ".pot"), ids, version)
	catalogs = {}
	problems = 0
	locRoot = os.path.join(staging, "locale")
	for lang in sorted(os.listdir(locRoot)) if os.path.isdir(locRoot) else []:
		po = os.path.join(locRoot, lang, "LC_MESSAGES", "nvda.po")
		if not os.path.isfile(po):
			continue
		cat = parsePo(po)
		header = cat.pop("", "Content-Type: text/plain; charset=UTF-8\n")
		missing = [s for s in ids if not cat.get(s)]
		unused = [s for s in cat if s not in ids]
		for s in missing:
			print("[%s] missing translation: %r" % (lang, s))
		for s in unused:
			print("[%s] unused translation (old string): %r" % (lang, s))
		problems += len(missing)
		catalogs[lang] = cat
		mo = {s: t for s, t in cat.items() if t and s in ids}
		mo[""] = header
		writeMo(os.path.join(locRoot, lang, "LC_MESSAGES", "nvda.mo"), mo)
		os.remove(po)  # only the compiled catalogue goes into the package
		print("[%s] %d of %d strings translated" % (lang, len(ids) - len(missing), len(ids)))
	if problems and args.strict:
		sys.exit("Build failed: %d missing translations (--strict)" % problems)

	makeDocs(staging, version, catalogs)

	target = os.path.join(args.out, "%s-%s.nvda-addon" % (ADDON_NAME, version))
	with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
		for root, dirs, files in os.walk(staging):
			dirs.sort()
			for fn in sorted(files):
				full = os.path.join(root, fn)
				z.write(full, os.path.relpath(full, staging).replace(os.sep, "/"))
	digest = hashlib.sha256(open(target, "rb").read()).hexdigest()
	with open(target + ".sha256", "w") as f:
		f.write("%s  %s\n" % (digest, os.path.basename(target)))
	print("Built %s" % target)
	print("SHA256 %s" % digest)
	gh = os.environ.get("GITHUB_OUTPUT")
	if gh:
		with open(gh, "a") as f:
			f.write("version=%s\naddon=%s\nsha256=%s\n" % (version, target, digest))


if __name__ == "__main__":
	main()
