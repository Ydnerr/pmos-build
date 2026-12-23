"""Buka alamat-alamat di cheip-servo dan cari tahu apa yang membuat halamannya tidak pernah selesai.

    python3 servo-selidik.py MESIN FOLDER nama=alamat ...

tools/servo-selidik.js dipasang di halaman begitu halamannya mulai dimuat (sebelum skripnya sendiri
jalan, kalau keburu), dan jawabannya ditanya lagi beberapa kali. Nama yang berakhir -ts: tanpa skrip.
"""
import json
import os
import signal
import socket
import subprocess
import sys
import time

mesin, foto, *alamat = sys.argv[1:]
sock = os.path.join(os.environ["XDG_RUNTIME_DIR"], "cheip-web.sock")
PASANG = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "servo-selidik.js")).read()


def utas(pid):
    jumlah = {}
    for t in os.listdir(f"/proc/{pid}/task"):
        try:
            nama, isi = open(f"/proc/{pid}/task/{t}/stat").read().split("(", 1)[1].rsplit(")", 1)
        except OSError:
            continue
        isi = isi.split()
        jumlah[nama] = jumlah.get(nama, 0) + (int(isi[11]) + int(isi[12])) / os.sysconf("SC_CLK_TCK")
    return jumlah


def coba(nama, url, jalan):
    mulai, s = time.time(), None
    while s is None:
        try:
            s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            s.connect(sock)
        except OSError:
            s = None
            if time.time() - mulai > 40 or jalan.poll() is not None:
                return print(nama, "tidak bisa dihubungi", flush=True)
            time.sleep(0.2)
    s.settimeout(0.05)
    sisa, status = b"", {}

    def baca():
        nonlocal sisa
        try:
            sisa += s.recv(1 << 20)
        except TimeoutError:
            return []
        *baris, sisa = sisa.split(b"\n")
        isi = [json.loads(b) for b in baris]
        for m in isi:
            status.update(m.get("state") or {})
        return isi

    def tanya(js, lama=10):
        s.sendall((json.dumps({"js": js}) + "\n").encode())
        batas = time.time() + lama
        while time.time() < batas:
            for m in baca():
                if "js" in m:
                    return m["js"]
        return "(tidak menjawab)"

    time.sleep(2)
    baca()
    s.sendall((json.dumps({"go": url}) + "\n").encode())
    kirim = time.time()
    # secepat mungkin begitu dokumennya ada
    while time.time() - kirim < 20:
        if tanya("location.protocol", 2) in ("https:", "http:"):
            break
    print(f"== {nama} {url}\ndipasang pada {time.time() - kirim:.1f} s: {tanya(PASANG)}", flush=True)
    lalu = utas(jalan.pid)
    for detik in (5, 12, 25, 45):
        while time.time() - kirim < detik:
            baca()
        kini = utas(jalan.pid)
        sibuk = sorted(((n, d - lalu.get(n, 0)) for n, d in kini.items()), key=lambda t: -t[1])[:6]
        lalu = kini
        print(f"-- {detik} s, loading {status.get('loading')}, {status.get('progress')}, CPU sejak tadi: " + ", ".join(f"{n} {d:.1f}" for n, d in sibuk if d >= 0.1))
        print(tanya("window.__selidik ? __selidik() : 'belum terpasang'"), flush=True)
    s.sendall((json.dumps({"shot": f"{foto}/{nama}.png"}) + "\n").encode())
    batas = time.time() + 20
    while time.time() < batas and not any("shot" in m for m in baca()):
        pass


for a in alamat:
    nama, url = a.split("=", 1)
    rumah = f"/tmp/selidik-{nama}"
    data = f"{rumah}/.local/share/cheip-web"
    os.makedirs(data, exist_ok=True)
    if nama.endswith("-ts"):
        with open(f"{data}/plain", "w") as f:
            f.write(url.split("/")[2].removeprefix("www."))
    with open(f"{data}/tabs.json", "w") as f:
        json.dump({"tabs": [{"title": "", "url": "about:blank"}], "cur": 0}, f)
    with open(f"{foto}/selidik-{nama}.log", "w") as log:
        jalan = subprocess.Popen([mesin], start_new_session=True, stdout=log, stderr=log, env={**os.environ, "HOME": rumah, "CHEIP_SERVO_TEST": "1"})
        try:
            coba(nama, url, jalan)
        finally:
            try:
                os.killpg(jalan.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            jalan.wait()
