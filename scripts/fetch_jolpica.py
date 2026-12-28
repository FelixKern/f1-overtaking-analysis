"""Download the Jolpica F1 database dump (CSV) that the analysis is based on.

Usage:  python scripts/fetch_jolpica.py

No API key needed: the free dump is published 14 days after its creation, for
non-commercial use. The download link always points to the newest free dump, so
the SHA256 of the dump we agreed on is pinned below. If Jolpica has moved on to
a newer dump, the script stops: get jolpica-f1-csv.zip from a teammate, put it
into data/raw/jolpica/ and run the script again.
"""
import hashlib
import json
import sys
import urllib.request
import zipfile
from pathlib import Path

INFO_URL = "https://api.jolpi.ca/data/dumps/download/"
OUT = Path(__file__).resolve().parent.parent / "data/raw/jolpica"
ZIP = OUT / "jolpica-f1-csv.zip"

# The dump used for the analysis (see prereg.md). Change only as a team decision.
DUMP_DATE = "2026-12-11"
DUMP_SHA256 = "b4fc072e765a13570d19c21d75652a28d7d53e140897d357359681d7b60926b3"


def sha256(path: Path) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def download() -> None:
    with urllib.request.urlopen(INFO_URL, timeout=60) as r:
        dump = json.load(r)["delayed_dumps"]["csv"]
    if dump["file_hash"] != DUMP_SHA256:
        sys.exit(f"Jolpica now offers a different dump ({dump['uploaded_at'][:10]}), but we "
                 f"use the one from {DUMP_DATE}.\nGet {ZIP.name} from a teammate, put it into "
                 f"{OUT} and run this script again.")
    tmp = ZIP.with_suffix(".tmp")
    with urllib.request.urlopen(dump["download_url"], timeout=120) as r, tmp.open("wb") as f:
        while chunk := r.read(1 << 20):
            f.write(chunk)
    tmp.replace(ZIP)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    if not ZIP.exists():
        download()
    if (found := sha256(ZIP)) != DUMP_SHA256:
        sys.exit(f"Wrong or damaged file: {ZIP}\nexpected SHA256 {DUMP_SHA256}\n"
                 f"found    SHA256 {found}")
    with zipfile.ZipFile(ZIP) as z:
        names = [n for n in z.namelist() if n.endswith(".csv")]
        for name in names:  # flat target names, whatever the folders in the zip
            (OUT / Path(name).name).write_bytes(z.read(name))
    (OUT / "MANIFEST.txt").write_text(
        f"source {INFO_URL}\ndump {DUMP_DATE}\nsha256 {DUMP_SHA256}\n")
    print(f"ok  Jolpica dump {DUMP_DATE}, SHA256 verified, {len(names)} tables in {OUT}")


if __name__ == "__main__":
    main()
