"""Buka alamat-alamat di cheip-servo dan cari tahu apa yang membuat halamannya tidak pernah selesai.

    python3 servo-selidik.py MESIN FOLDER nama=alamat ...

tools/servo-selidik.js dipasang di halaman begitu halamannya mulai dimuat (sebelum skripnya sendiri
jalan, kalau keburu), dan jawabannya ditanya lagi beberapa kali. Nama yang berakhir -ts: tanpa skrip.
"""
import json
import os
import re
import signal
import socket
import subprocess
import sys
import time
import urllib.request

mesin, foto, *alamat = sys.argv[1:]
ringkas = alamat[:1] == ["ringkas"]
alamat = alamat[ringkas:]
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


berkas = {}


def kode(url, baris, kolom):
    """Kode di sekitar satu tempat di sebuah skrip"""
    if url not in berkas:
        try:
            minta = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            berkas[url] = urllib.request.urlopen(minta, timeout=20).read().decode("utf-8", "replace").split("\n")
        except Exception as e:
            berkas[url] = [f"({e})"]
    isi = berkas[url]
    if baris > len(isi):
        return isi[0][:200]
    b = isi[baris - 1]
    return b[max(0, kolom - 420):kolom] + " <<<DI SINI>>> " + b[kolom:kolom + 260]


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
    if nama == "fitur":  # fitur=ALAMAT: apa saja yang tidak ada di mesin ini (servo-fitur.js)
        time.sleep(3)
        return print("== fitur\n" + tanya(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "servo-fitur.js")).read(), 20), flush=True)
    if ringkas:  # cuma galatnya: dipakai untuk banyak situs sekaligus
        tanya(PASANG)
        while time.time() - kirim < 16:
            baca()
        sibuk = sorted(utas(jalan.pid).items(), key=lambda t: -t[1])[:3]
        print(f"== {nama} {url}  {'masih memuat' if status.get('loading') else 'selesai'}, {str(status.get('title'))[:50]!r}, " + ", ".join(f"{n} {d:.1f}" for n, d in sibuk), flush=True)
        try:
            galat = json.loads(tanya("JSON.stringify(window.__galat || [])"))
        except ValueError:
            galat = []
        for g in galat:
            print(f"   {g['pesan'][:180]}  @ {re.sub('https?://[^ ]*/', '', (g['jejak'].splitlines() or [''])[0])[:120]}")
        isi = tanya("window.__selidik ? __selidik() : ''")
        for b in isi.split("dilempar: ")[-1].split("\ngalat: ")[0].split("\n")[:5]:
            if b.strip():
                print("   dilempar " + re.sub(r"https?://[^ ]*/", "", b.strip())[:260])
        s.sendall((json.dumps({"shot": f"{foto}/{nama}.png"}) + "\n").encode())
        batas = time.time() + 8
        while time.time() < batas and not any("shot" in m for m in baca()):
            pass
        return
    print(f"== {nama} {url}\ndipasang pada {time.time() - kirim:.1f} s: {tanya(PASANG)}", flush=True)
    lalu = utas(jalan.pid)
    for detik in (5, 12, 25, 45):
        while time.time() - kirim < detik:
            baca()
        kini = utas(jalan.pid)
        sibuk = sorted(((n, d - lalu.get(n, 0)) for n, d in kini.items()), key=lambda t: -t[1])[:6]
        lalu = kini
        print(f"-- {detik} s, loading {status.get('loading')}, {status.get('progress')}, CPU sejak tadi: " + ", ".join(f"{n} {d:.1f}" for n, d in sibuk if d >= 0.1))
        isi = tanya("window.__selidik ? __selidik() : 'belum terpasang'")
        print(isi, flush=True)
        for tempat in re.findall(r"(https?://[^\s]+?\.js[^\s:]*):(\d+):(\d+)", isi.split("dilempar: ")[-1].split("\ngalat: ")[0]):
            if "react-dom" not in tempat[0] and tempat not in berkas:
                berkas[tempat] = True
                print(f"-- {tempat[0].rsplit('/', 1)[-1]}:{tempat[1]}:{tempat[2]}\n{kode(tempat[0], int(tempat[1]), int(tempat[2]))}", flush=True)
    try:
        galat = json.loads(tanya("JSON.stringify(window.__galat || [])"))
    except ValueError:
        galat = []
    sudah = set()
    for g in galat:
        print(f"## GALAT {g['pesan']}\n{g['jejak'][:900]}\n{g.get('sekitar', '')}")
        semua = re.findall(r"(https?://[^\s]+?\.js[^\s:]*):(\d+):(\d+)", g["jejak"])
        for tempat in semua[:4] + [t for t in semua if "react-dom" not in t[0]][:12]:
            if tempat not in sudah:
                sudah.add(tempat)
                print(f"-- {tempat[0].rsplit('/', 1)[-1]}:{tempat[1]}:{tempat[2]}\n{kode(tempat[0], int(tempat[1]), int(tempat[2]))}")
    sys.stdout.flush()
    s.sendall((json.dumps({"shot": f"{foto}/{nama}.png"}) + "\n").encode())
    batas = time.time() + 20
    while time.time() < batas and not any("shot" in m for m in baca()):
        pass


for a in alamat:
    nama, url = a.split("=", 1)
    if nama == "kode":  # kode=ALAMAT:BARIS:KOLOM mencetak isi skrip di situ, lebih panjang
        url, baris, kolom = url.rsplit(":", 2)
        kode(url, 1, 0)
        b = berkas[url][int(baris) - 1] if int(baris) <= len(berkas[url]) else str(berkas[url][:1])
        print(f"== kode {url.rsplit('/', 1)[-1]}:{baris}:{kolom}\n{b[max(0, int(kolom) - 1500):int(kolom) + 900]}", flush=True)
        continue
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
    if ringkas:
        for b in list(dict.fromkeys(b.strip()[:220] for b in open(f"{foto}/selidik-{nama}.log") if "Error" in b))[:4]:
            print("   log " + b, flush=True)
