"""Verify and extract the complete Second Receipt source and experiment archive."""
from pathlib import Path, PurePosixPath
from hashlib import sha256
import sys, zipfile

ROOT = Path(__file__).resolve().parent
ARCHIVE = ROOT / "Second-Receipt-Approved-Public-Source.zip"
EXPECTED = "ede03714e70d4394f5fae05e34cc65fb9271a9da2d678f2345d29d37c3019767"
OUT = ROOT / "full"

def main():
    if sha256(ARCHIVE.read_bytes()).hexdigest() != EXPECTED:
        raise SystemExit("Archive SHA-256 mismatch; do not execute.")
    if OUT.exists():
        raise SystemExit("full/ already exists; use a fresh clone or move it aside first.")
    with zipfile.ZipFile(ARCHIVE) as z:
        for item in z.infolist():
            p = PurePosixPath(item.filename)
            if p.is_absolute() or ".." in p.parts or (item.external_attr >> 16 & 0o170000) == 0o120000:
                raise SystemExit("Unsafe archive member")
        if len(z.namelist()) != 536 or len(set(z.namelist())) != 536:
            raise SystemExit("Unexpected archive inventory")
        z.extractall(OUT)
    manifest = (OUT / "SHA256SUMS").read_text().splitlines()
    if len(manifest) != 535:
        raise SystemExit("Unexpected manifest count")
    for row in manifest:
        expected, name = row.split("  ", 1)
        p = PurePosixPath(name)
        if p.is_absolute() or ".." in p.parts or sha256((OUT/name).read_bytes()).hexdigest() != expected:
            raise SystemExit("File verification failed: " + name)
    print("Verified 535 files. Complete runnable source is in full/.")

if __name__ == "__main__":
    main()
