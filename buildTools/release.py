# -*- coding: UTF-8 -*-
# Harmonizer for NVDA - release helper
# Copyright (C) 2026 Jiří Holzinger
# This file is covered by the GNU General Public License version 2 or later.
"""Publishing a new version.

  python buildTools/release.py 1.4.0
      1. checks that git has no uncommitted changes and changelog.md has a "## 1.4.0" section
      2. writes the version into addon/manifest.ini
      3. builds the add-on and runs the tests locally (tests need numpy; skipped without it)
      4. commits "Version 1.4.0", creates tag v1.4.0 and pushes both
      -> GitHub Actions then builds the package and publishes the release.
      --no-push  prepares commit and tag but does not push

Used by the workflow:
  --check-tag v1.4.0          fail if the tag does not match manifest.ini
  --notes 1.4.0 --sha256 X    print release notes (changelog section + checksum)
"""

import argparse
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANIFEST = os.path.join(ROOT, "addon", "manifest.ini")
CHANGELOG = os.path.join(ROOT, "changelog.md")


def manifestVersion():
	m = re.search(r"^version\s*=\s*(\S+)", open(MANIFEST, encoding="utf-8").read(), re.M)
	return m.group(1)


def changelogSection(version):
	text = open(CHANGELOG, encoding="utf-8").read()
	m = re.search(r"^##\s*\[?v?%s\]?[^\n]*\n(.*?)(?=^##\s|\Z)" % re.escape(version), text, re.M | re.S)
	return m.group(1).strip() if m else None


def git(*args, capture=False):
	r = subprocess.run(["git"] + list(args), cwd=ROOT, check=True, text=True,
		stdout=subprocess.PIPE if capture else None)
	return r.stdout if capture else None


def main():
	ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
	ap.add_argument("version", nargs="?")
	ap.add_argument("--no-push", action="store_true")
	ap.add_argument("--check-tag")
	ap.add_argument("--notes")
	ap.add_argument("--sha256", default="")
	a = ap.parse_args()

	if a.check_tag:
		tag = a.check_tag.lstrip("v")
		if tag != manifestVersion():
			sys.exit("Tag %s does not match version %s in addon/manifest.ini" % (a.check_tag, manifestVersion()))
		print("Tag matches manifest.ini (%s)" % tag)
		return

	if a.notes:
		notes = changelogSection(a.notes) or "Harmonizer %s" % a.notes
		print(notes)
		print()
		print("**Instalace / Installation:** stáhněte `harmonizer-%s.nvda-addon` a otevřete ho (Enter) se spuštěným NVDA." % a.notes)
		if a.sha256:
			print()
			print("SHA256: `%s`" % a.sha256)
		return

	if not a.version or not re.match(r"^\d+\.\d+(\.\d+)?$", a.version):
		sys.exit("Usage: release.py 1.4.0   (version in the form X.Y or X.Y.Z)")
	v = a.version
	if git("status", "--porcelain", capture=True).strip():
		sys.exit("Commit or stash your changes first (git status is not clean).")
	if not changelogSection(v):
		sys.exit("Add a section '## %s' with the list of changes to changelog.md first." % v)
	if ("v" + v) in git("tag", "--list", capture=True).split():
		sys.exit("Tag v%s already exists." % v)

	text = open(MANIFEST, encoding="utf-8").read()
	text = re.sub(r"^version\s*=.*$", "version = %s" % v, text, flags=re.M)
	with open(MANIFEST, "w", encoding="utf-8", newline="\n") as f:
		f.write(text)

	subprocess.run([sys.executable, os.path.join(ROOT, "buildTools", "build.py"), "--strict", "--version", v], check=True)
	try:
		import numpy  # noqa: F401
		subprocess.run([sys.executable, os.path.join(ROOT, "tests", "run_tests.py")], check=True)
	except ImportError:
		print("numpy is not installed - tests skipped locally (they run on GitHub).")

	git("add", "addon/manifest.ini")
	git("commit", "-m", "Version %s" % v)
	git("tag", "-a", "v" + v, "-m", "Harmonizer %s" % v)
	if a.no_push:
		print("Commit and tag v%s are ready. Publish with: git push --follow-tags origin HEAD" % v)
		return
	git("push", "--follow-tags", "origin", "HEAD")
	print("Pushed v%s - GitHub Actions now builds and publishes the release." % v)


if __name__ == "__main__":
	main()
