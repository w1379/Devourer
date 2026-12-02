"""Verify the prepared scene inputs and fetch the original NASA star map."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
from tempfile import NamedTemporaryFile
from urllib.error import URLError
from urllib.request import urlopen


ROOT = Path(__file__).resolve().parents[1]
STAR = "textures/NASA_Deep_Star_Maps_8k.exr"
URL = "https://svs.gsfc.nasa.gov/vis/a000000/a004800/a004851/starmap_2020_8k.exr"


def matches(path, entry):
    if not path.is_file() or path.stat().st_size != entry["size"]:
        return False
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest() == entry["sha256"]


def fetch_star(path, entry):
    print("Downloading NASA Deep Star Maps 2020 (124.5 MiB) ...", flush=True)
    temp = None
    try:
        with NamedTemporaryFile(dir=path.parent, delete=False) as output:
            temp = Path(output.name)
            with urlopen(URL, timeout=90) as response:
                shutil.copyfileobj(response, output, length=1024 * 1024)
        if not matches(temp, entry):
            raise ValueError("The downloaded star map does not match the production SHA-256.")
        os.replace(temp, path)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="only check local inputs, offline")
    args = parser.parse_args()
    entries = json.loads((ROOT / "manifests/textures.json").read_text(encoding="utf-8"))
    invalid = []
    for entry in entries:
        path = ROOT / entry["path"]
        if matches(path, entry):
            continue
        if entry["path"] == STAR and not args.check:
            try:
                fetch_star(path, entry)
            except (OSError, URLError, ValueError) as err:
                print(f"Download failed: {err}\nManual download: {URL}\nSave as: {path}", file=sys.stderr)
                invalid.append(entry["path"])
        else:
            invalid.append(entry["path"])
    if invalid:
        print("Missing or incorrect inputs:\n" + "\n".join(invalid), file=sys.stderr)
        return 1
    print(f"Verified {len(entries)} scene inputs (SHA-256).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
