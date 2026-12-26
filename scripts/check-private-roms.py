#!/usr/bin/env python3
"""Verify private user files are actually present byte-for-byte in the final image."""
import glob, hashlib, pathlib, subprocess, sys
image, root = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
files = [f for f in root.rglob("*") if f.is_file() and not f.is_symlink()]
if not files:
    raise SystemExit("ISO privada sem arquivos de teste.")
for f in files:
    rel = "usr/share/retrolinux-private-test-roms/" + f.relative_to(root).as_posix()
    proc = subprocess.Popen(["unsquashfs", "-cat", str(image), glob.escape(rel)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    with proc.stdout as stream:
        packed = hashlib.file_digest(stream, "sha256").digest()
    with f.open("rb") as stream:
        expected = hashlib.file_digest(stream, "sha256").digest()
    if proc.wait() != 0 or packed != expected:
        raise SystemExit("Arquivo privado ausente ou diferente na ISO.")
print(f"OK: {len(files)} arquivo(s) de teste validados na imagem privada.")
