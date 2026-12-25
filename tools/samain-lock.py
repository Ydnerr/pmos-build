"""Versi paket di Cargo.lock kedua disamain sama yang pertama, selama masih cocok (semver)."""
import subprocess, sys, tomllib

def paket(berkas):
    return [(p["name"], p["version"]) for p in tomllib.load(open(berkas, "rb"))["package"]]

def cocok(a, b):
    a, b = a.split("."), b.split(".")
    return a[0] == b[0] and (a[0] != "0" or a[1] == b[1])

akar = {}
for nama, v in paket(sys.argv[1]):
    akar.setdefault(nama, []).append(v)
for _ in range(4):  # satu paket bisa nunggu paket lain
    beda = [(n, v, w) for n, v in paket(sys.argv[2]) if n in akar and v not in akar[n] for w in akar[n] if cocok(v, w)]
    for n, v, w in beda:
        gagal = subprocess.run(["cargo", "update", "-q", "-p", f"{n}@{v}", "--precise", w], capture_output=True).returncode
        print(n, v, "->", w, "gagal" if gagal else "")
    if not beda:
        break
