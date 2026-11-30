# -*- coding: utf-8 -*-
"""
Recap Studio auto-update (stdlib only).
At startup, checks GitHub for a newer version.txt; if newer, downloads the
repo zip and overwrites CODE files only. User files are NEVER touched:
  .env, gemini_keys.txt, voices/, fonts/, work/, outputs/, studio-env/, assets/
Any failure (offline, GitHub down) = keep current version and continue.
"""
import io
import os
import shutil
import sys
import urllib.request
import zipfile

REPO = "JamesORgZ/team-james-recap-studio"
RAW_VERSION = f"https://raw.githubusercontent.com/{REPO}/main/version.txt"
ZIP_URL = f"https://github.com/{REPO}/archive/refs/heads/main.zip"
HERE = os.path.dirname(os.path.abspath(__file__))
PROTECTED_FILES = {".env", "gemini_keys.txt", "run_studio.bat", "version.txt"}
PROTECTED_DIRS = {"voices", "fonts", "work", "outputs", "studio-env", "assets",
                  ".git", "__pycache__"}
TIMEOUT = 12


def _get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "RecapStudio-Updater"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return r.read()


def local_version():
    try:
        with open(os.path.join(HERE, "version.txt")) as f:
            return int(f.read().strip() or 0)
    except Exception:
        return 0


def main():
    cur = local_version()
    try:
        remote = int(_get(RAW_VERSION).decode().strip() or 0)
    except Exception:
        print(f"[update] check skipped (offline?) - current version {cur}")
        return 0
    if remote <= cur:
        print(f"[update] up to date (version {cur})")
        return 0
    print(f"[update] new version {remote} found (current {cur}) - downloading...")
    try:
        data = _get(ZIP_URL)
        zf = zipfile.ZipFile(io.BytesIO(data))
        names = zf.namelist()
        root_prefix = names[0].split("/")[0] + "/"
        count = 0
        for name in names:
            if name.endswith("/"):
                continue
            rel = name[len(root_prefix):] if name.startswith(root_prefix) else name
            if not rel or rel in PROTECTED_FILES:
                continue
            if rel.split("/")[0] in PROTECTED_DIRS:
                continue
            dest = os.path.join(HERE, rel)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with zf.open(name) as src, open(dest, "wb") as out:
                shutil.copyfileobj(src, out)
            count += 1
        with open(os.path.join(HERE, "version.txt"), "w") as f:
            f.write(str(remote))
        print(f"[update] updated to version {remote} ({count} files). "
              f"Your keys, voices and settings were NOT touched.")
    except Exception as e:
        print(f"[update] update failed ({e}) - starting current version {cur} anyway")
    return 0


if __name__ == "__main__":
    sys.exit(main())
