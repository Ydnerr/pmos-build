"""Buka beberapa alamat di sebuah mesin browser Cheip (lewat cheip-web.sock) dan hitung memorinya.

    python3 servo-banding.py MESIN FOLDER_FOTO nama=alamat ... -- perintah mesin...

Tiap alamat dibuka di mesin yang baru dinyalakan. Memori = PSS semua proses yang dimulai mesin itu,
dan yang benar-benar miliknya (anonim + shmem): bagian yang tidak bisa diambil balik oleh sistem
tanpa swap. Foto dan rincian memori hanya dari cheip-servo.
"""
import json
import os
import re
import signal
import socket
import subprocess
import sys
import time

batas = sys.argv.index("--")
mesin, foto, *alamat = sys.argv[1:batas]
perintah = sys.argv[batas + 1:]
servo = "servo" in perintah[0]
sock = os.path.join(os.environ["XDG_RUNTIME_DIR"], "cheip-web.sock")


# tulisan yang lebih lebar dari layarnya: terpotong, atau halamannya harus digeser ke samping
LEBAR = """(() => { const l = [...document.querySelectorAll('p, h1, h2, h3, li')]
  .filter(e => e.innerText.trim() && e.getBoundingClientRect().height && e.getBoundingClientRect().width > innerWidth + 1);
  return l.length ? l.length + ' tulisan, ' + l.slice(0, 3).map(e => e.localName + ' ' + Math.round(e.getBoundingClientRect().width) + ' ' + e.innerText.trim().slice(0, 30)).join(' | ') : '' })()"""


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


def cpu(akar):
    """Detik CPU yang sudah dipakai mesin itu, semua inti dijumlah"""
    jumlah = 0
    for p in keluarga(akar):
        try:
            isi = open(f"/proc/{p}/stat").read().rsplit(")", 1)[1].split()
            jumlah += int(isi[11]) + int(isi[12])
        except OSError:
            pass
    return jumlah / os.sysconf("SC_CLK_TCK")


def utas(pid):
    """Detik CPU per nama thread. Thread yang sudah selesai tidak kelihatan lagi"""
    jumlah = {}
    for t in os.listdir(f"/proc/{pid}/task"):
        try:
            nama, isi = open(f"/proc/{pid}/task/{t}/stat").read().split("(", 1)[1].rsplit(")", 1)
        except OSError:
            continue
        nama, isi = re.sub(r"[#:-]*\d+$", "", nama), isi.split()
        jumlah[nama] = jumlah.get(nama, 0) + (int(isi[11]) + int(isi[12])) / os.sysconf("SC_CLK_TCK")
    return jumlah


def buka(nama, url):
    rumah = f"/tmp/rumah-{mesin}-{nama}"
    data = f"{rumah}/.local/share/cheip-web"
    os.makedirs(data, exist_ok=True)
    if nama.endswith("-ts"):  # tanpa skrip
        with open(f"{data}/plain", "w") as f:
            f.write(url.split("/")[2].removeprefix("www."))
    with open(f"{data}/tabs.json", "w") as f:
        json.dump({"tabs": [{"title": "", "url": "about:blank"}], "cur": 0}, f)
    log = open(f"{foto}/{mesin}-{nama}.log", "w")
    env = {**os.environ, "HOME": rumah, "CHEIP_SERVO_TEST": "1"}
    jalan = subprocess.Popen(perintah, start_new_session=True, stdout=log, stderr=log, env=env)
    try:
        coba(nama, url, jalan)
    finally:
        try:
            os.killpg(jalan.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        jalan.wait()


def coba(nama, url, jalan):
    mulai, s = time.time(), None
    while s is None:
        try:
            s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            s.connect(sock)
        except OSError:
            s = None
            if time.time() - mulai > 40 or jalan.poll() is not None:
                return print(f"{mesin:7} {nama:10} tidak bisa dihubungi", flush=True)
            time.sleep(0.2)
    s.settimeout(1)
    sisa = b""

    def baca():
        nonlocal sisa
        try:
            sisa += s.recv(1 << 20)
        except TimeoutError:
            return []
        *baris, sisa = sisa.split(b"\n")
        return [json.loads(b) for b in baris]

    time.sleep(2)
    baca()
    kosong = memori(jalan.pid)
    s.sendall((json.dumps({"go": url}) + "\n").encode())
    kirim, selesai, judul, puncak = time.time(), None, "", 0
    kerja = cpu(jalan.pid)
    while time.time() - kirim < 100 and (selesai is None or time.time() - selesai < 8):
        for m in baca():
            st = m.get("state")
            if st and st["url"] != "about:blank":
                judul = st["title"]
                selesai = None if st["loading"] or not judul else selesai or time.time()
        puncak = max(puncak, memori(jalan.pid)[1])
    pss, milik = memori(jalan.pid)
    lama = f"{selesai - kirim:5.1f} s" if selesai else "   ? s"
    print(f"{mesin:7} {nama:10} {lama}  {pss:5} MB, miliknya {milik:4} MB (puncak {puncak}, kosong {kosong[1]}), CPU {cpu(jalan.pid) - kerja:4.1f} s  {judul[:36]}", flush=True)
    if servo:
        sibuk = sorted(utas(jalan.pid).items(), key=lambda t: -t[1])[:9]
        print(f"{'':18} " + ", ".join(f"{n} {d:.1f}" for n, d in sibuk if d >= 0.1), flush=True)
        for apa, jawab in (({"js": LEBAR}, "js"), ({"shot": f"{foto}/{nama}.png"}, "shot"), ({"measure": 1}, "measured")):
            s.sendall((json.dumps(apa) + "\n").encode())
            batas, m = time.time() + 20, None
            while time.time() < batas and m is None:
                m = next((m for m in baca() if jawab in m), None)
            if jawab == "js" and (m or {}).get("js"):
                print(f"{'':18} lebih lebar dari layar: {m['js']}", flush=True)


for a in alamat:
    buka(*a.split("=", 1))
