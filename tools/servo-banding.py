"""Buka satu alamat di sebuah mesin browser Cheip (lewat cheip-web.sock) dan hitung memorinya.

    python3 servo-banding.py NAMA ALAMAT -- perintah mesin...

Memori = PSS semua proses yang dimulai mesin itu, dan yang benar-benar miliknya (anonim + shmem).
"""
import json
import os
import signal
import socket
import subprocess
import sys
import time

nama, alamat = sys.argv[1:3]
perintah = sys.argv[sys.argv.index("--") + 1:]
sock = os.path.join(os.environ["XDG_RUNTIME_DIR"], "cheip-web.sock")


def keluarga(akar):
    induk = {}
    for p in filter(str.isdigit, os.listdir("/proc")):
        try:
            induk[int(p)] = int(open(f"/proc/{p}/stat").read().rsplit(")", 1)[1].split()[1])
        except OSError:
            pass
    ada = {akar}
    while True:
        baru = {p for p, i in induk.items() if i in ada} - ada
        if not baru:
            return ada
        ada |= baru


def memori(akar):
    jumlah = {}
    for p in keluarga(akar):
        try:
            for baris in open(f"/proc/{p}/smaps_rollup"):
                b = baris.split()
                if b[0].startswith("Pss"):
                    jumlah[b[0]] = jumlah.get(b[0], 0) + int(b[1])
        except OSError:
            pass
    return jumlah.get("Pss:", 0) // 1024, (jumlah.get("Pss_Anon:", 0) + jumlah.get("Pss_Shmem:", 0)) // 1024


mesin = subprocess.Popen(perintah, start_new_session=True, stdout=sys.stderr)
mulai = time.time()
s = None
while time.time() - mulai < 40 and s is None and mesin.poll() is None:
    try:
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.connect(sock)
    except OSError:
        s = None
        time.sleep(0.2)
if s is None:
    print(f"{nama:22} mesinnya tidak bisa dihubungi")
    sys.exit(1)
s.sendall((json.dumps({"go": alamat}) + "\n").encode())
s.settimeout(1)
kirim, selesai, sisa, judul = time.time(), None, b"", ""
sibuk = False
while time.time() - kirim < 100 and (selesai is None or time.time() - selesai < 8):
    try:
        d = s.recv(65536)
        if not d:
            break
        sisa += d
    except TimeoutError:
        pass
    *baris, sisa = sisa.split(b"\n")
    for b in baris:
        st = json.loads(b).get("state")
        if not st:
            continue
        judul = st["title"]
        sibuk = sibuk or st["loading"]
        if st["loading"]:
            selesai = None
        elif sibuk and selesai is None:
            selesai = time.time()
pss, milik = memori(mesin.pid)
lama = f"{selesai - kirim:6.2f} s" if selesai else "tidak selesai"
print(f"{nama:22} {lama}, {pss} MB, its own {milik} MB  ({judul[:40]})", flush=True)
os.killpg(mesin.pid, signal.SIGKILL)
