"""Shell tiruan: menyetir cheip-servo lewat cheip-web.sock seperti shell Cheip dan memeriksa jawabannya.

    python3 servo-tes-mesin.py /jalur/cheip-servo FOLDER_FOTO

Halamannya dari server kecil di sini, jadi tidak perlu internet. Sentuhan dan ketikan lewat perintah
khusus tes (CHEIP_SERVO_TEST=1), karena weston di CI tidak punya layar sentuh; jari dan keyboard yang
sebenarnya dites di dalam compositor Cheip (servo-di-cheip.sh). Keluar 1 kalau ada yang gagal.
"""
import http.server
import json
import os
import signal
import socket
import subprocess
import sys
import threading
import time
import urllib.parse

PROGRAM, FOTO = sys.argv[1:3]
RUMAH = "/tmp/rumah-mesin"
DATA = f"{RUMAH}/.local/share/cheip-web"
SOCK = os.path.join(os.environ["XDG_RUNTIME_DIR"], "cheip-web.sock")
PORT = 8000
SITUS = f"http://127.0.0.1:{PORT}"
ZIP = bytes(range(256)) * 12000  # 3 MB
diminta = []  # (host, path, header) semua permintaan ke server


def halaman(judul, isi, kepala=""):
    return f"""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width">
<title>{judul}</title><link rel=icon href=/ikon.png>{kepala}
<style>body{{font:16px/1.5 sans-serif;margin:16px}} a,button,input,select{{font-size:16px}} p{{margin:16px 0}}</style>
<h1>{judul}</h1>{isi}"""


KALIMAT = "Browser ini memakai mesin Servo. Kalimat berikutnya cukup panjang supaya berpindah baris beberapa kali di layar HP."
HALAMAN = {
    "/satu": halaman("Satu", f'<p id=teks>{KALIMAT}</p><p><a id=ke-dua href=/dua>Pergi ke halaman kedua</a></p>'
                             '<p><a id=baru href=/dua target=_blank>Di tab baru</a></p>'
                             '<p><a id=zip href=/berkas.zip>Ambil berkas</a></p><p><a id=apk href="/ambil?id=1">Ambil aplikasi</a></p>'),
    "/dua": halaman("Dua", "<p>Halaman kedua.</p>"),
    "/halaman.zip": halaman("Bukan berkas", "<p>Alamatnya .zip, isinya halaman.</p>"),
    "/kue": halaman("Kue", "<p>Kue disimpan.</p>"),
    "/iklan": halaman("Iklan", '<p>Ada iklan di sini.</p><div class=adsbygoogle style="height:90px;background:red"></div>'
                               f'<script src="http://ads.doubleclick.net:{PORT}/iklan.js"></script>'),
    "/isian": halaman("Isian", """<p><input id=kolom placeholder=Ketik></p><p><input id=berkas type=file></p>
<p><select id=pilih><option>Satu<option>Dua<optgroup label=Lain><option>Tiga<option disabled>Empat</optgroup></select></p>
<p><button id=penuh onclick="document.documentElement.requestFullscreen()">Layar penuh</button></p>"""),
    "/nakal": halaman("Nakal", "<p>Membuka jendela sendiri.</p><script>window.open('/dua')</script>"),
}


class Server(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *_):
        pass

    def do_GET(self):
        url = urllib.parse.urlsplit(self.path)
        diminta.append((self.headers.get("Host", "").split(":")[0], self.path, dict(self.headers)))
        kepala, kode = {}, 200
        if url.path in HALAMAN:
            isi, jenis = HALAMAN[url.path].encode(), "text/html; charset=utf-8"
            if url.path == "/kue":
                kepala["Set-Cookie"] = "kue=enak; Max-Age=99999"
        elif url.path == "/alih":
            isi, jenis, kode = b"", "text/plain", 302
            kepala["Location"] = "/berkas.zip"
        elif url.path == "/berkas.zip":
            isi, jenis = ZIP, "application/zip"
        elif url.path == "/ambil":
            isi, jenis = ZIP[:100000], "application/vnd.android.package-archive"
        elif url.path == "/iklan.js":
            isi, jenis = b"window.iklan = 1", "text/javascript"
        elif url.path == "/ikon.png":
            isi, jenis = IKON, "image/png"
        else:
            isi, jenis, kode = b"tidak ada", "text/plain", 404
        self.send_response(kode)
        for nama, nilai in {"Content-Type": jenis, "Content-Length": len(isi), **kepala}.items():
            self.send_header(nama, str(nilai))
        self.end_headers()
        self.wfile.write(isi)


def png(lebar, warna):
    import struct
    import zlib

    def bagian(nama, isi):
        return struct.pack(">I", len(isi)) + nama + isi + struct.pack(">I", zlib.crc32(nama + isi))
    baris = b"".join(b"\0" + bytes(warna) * lebar for _ in range(lebar))
    kepala = struct.pack(">IIBBBBB", lebar, lebar, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + bagian(b"IHDR", kepala) + bagian(b"IDAT", zlib.compress(baris)) + bagian(b"IEND", b"")


IKON = png(32, (0, 106, 106))


class Mesin:
    """Satu cheip-servo yang jalan, dan shell yang tersambung ke situ"""

    def __init__(self, *alamat, tunggu_layar=True, **env):
        self.log = open(f"{FOTO}/mesin.log", "a")
        self.proses = subprocess.Popen([PROGRAM, *alamat], stdout=self.log, stderr=self.log,
                                       env={**os.environ, "HOME": RUMAH, "CHEIP_SERVO_TEST": "1", "HOST_FILE": "/tmp/hosts", **env})
        self.pesan, self.keadaan, self.sisa = [], {}, b""
        mulai = time.time()
        while True:
            try:
                self.s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                self.s.connect(SOCK)
                break
            except OSError:
                if time.time() - mulai > 30 or self.proses.poll() is not None:
                    raise SystemExit("GAGAL  mesinnya tidak bisa dihubungi")
                time.sleep(0.05)
        self.kirim({"can": ["choose", "dialog"]})

    def kirim(self, m):
        self.s.sendall((m if isinstance(m, bytes) else json.dumps(m).encode()) + b"\n")

    def baca(self, lama):
        self.s.settimeout(max(lama, 0.01))
        try:
            d = self.s.recv(1 << 20)
        except TimeoutError:
            return
        if not d:
            raise SystemExit("GAGAL  mesinnya mati: lihat mesin.log")
        *baris, self.sisa = (self.sisa + d).split(b"\n")
        for b in baris:
            m = json.loads(b)
            self.pesan.append(m)
            self.keadaan = m.get("state", self.keadaan)

    def tunggu(self, syarat, lama=20):
        """Pesan pertama yang memenuhi syarat, dihitung dari perintah terakhir"""
        batas, i = time.time() + lama, 0
        while True:
            while i < len(self.pesan):
                if syarat(self.pesan[i]):
                    m = self.pesan[i]
                    del self.pesan[: i + 1]
                    return m
                i += 1
            if time.time() > batas:
                return None
            self.baca(batas - time.time())

    def sampai(self, lama=20, **isi):
        """Sampai keadaan di shell seperti ini (selalu termasuk: tidak sedang memuat)"""
        isi = {"loading": False, **isi}
        batas = time.time() + lama
        while not all(self.keadaan.get(k) == v for k, v in isi.items()):
            if time.time() > batas:
                return False
            self.baca(batas - time.time())
        return True

    def suruh(self, **m):
        self.pesan.clear()
        self.keadaan = {**self.keadaan, "loading": None}  # tunggu yang baru
        self.kirim(m)

    def js(self, naskah):
        self.pesan.clear()
        self.kirim({"js": naskah})
        m = self.tunggu(lambda m: "js" in m)
        return m and m["js"]

    def tengah(self, pilih):
        t = self.js(f"(() => {{ const b = document.querySelector('{pilih}').getBoundingClientRect(); return [b.x + b.width / 2, b.y + b.height / 2] }})()")
        return [float(x) for x in t.split(",")]

    def jari(self, apa, x, y):
        self.kirim({"finger": [apa, x, y, 0]})

    def ketuk(self, pilih):
        x, y = self.tengah(pilih)
        self.pesan.clear()
        self.jari("down", x, y)
        time.sleep(0.06)
        self.jari("up", x, y)

    def foto(self, nama):
        self.pesan.clear()
        self.kirim({"shot": f"{FOTO}/mesin-{nama}.png"})
        self.tunggu(lambda m: "shot" in m)

    def tutup(self):
        t = time.time()
        self.proses.send_signal(signal.SIGTERM)
        try:
            return self.proses.wait(10), time.time() - t
        except subprocess.TimeoutExpired:
            self.proses.kill()
            return "tidak mau berhenti", 10


gagal = 0


def cek(nama, benar, lihat=""):
    global gagal
    gagal += not benar
    print(f"{'ok    ' if benar else 'GAGAL '} {nama}{'' if benar else '  -> ' + str(lihat)[:300]}", flush=True)
    return benar


def simpan_tab(*alamat, cur=0):
    os.makedirs(DATA, exist_ok=True)
    with open(f"{DATA}/tabs.json", "w") as f:
        json.dump({"tabs": [{"title": "", "url": SITUS + a} for a in alamat], "cur": cur}, f)


def minta(path):
    return [h for host, p, h in diminta if p == path]


with open("/tmp/hosts", "w") as f:
    f.write("127.0.0.1 ads.doubleclick.net\n")
threading.Thread(target=http.server.ThreadingHTTPServer(("127.0.0.1", PORT), Server).serve_forever, daemon=True).start()
os.makedirs(f"{RUMAH}/Downloads", exist_ok=True)
os.makedirs(f"{RUMAH}/Dokumen", exist_ok=True)
with open(f"{RUMAH}/Dokumen/surat.txt", "w") as f:
    f.write("isi surat")
simpan_tab("/satu")

m = Mesin()
cek("tab terakhir kebuka lagi", m.sampai(title="Satu", url=f"{SITUS}/satu", cur=0), m.keadaan)
cek("nama browsernya HP", "Mobile" in (minta("/satu") or [{}])[0].get("User-Agent", ""), diminta[:1])
m.foto("satu")

m.suruh(go=f"{SITUS}/dua")
cek("alamat yang diketik", m.sampai(title="Dua", can_back=True), m.keadaan)
m.suruh(back=1)
cek("mundur", m.sampai(title="Satu", can_back=False, can_forward=True), m.keadaan)
m.suruh(forward=1)
cek("maju", m.sampai(title="Dua", can_forward=False), m.keadaan)
m.suruh(reload=1)
cek("muat ulang", m.sampai(title="Dua") and len(minta("/dua")) >= 1, m.keadaan)

m.suruh(new_tab=f"{SITUS}/satu")
cek("tab baru", m.sampai(title="Satu", cur=1) and len(m.keadaan["tabs"]) == 2, m.keadaan)
m.suruh(new_tab=f"{SITUS}/isian")
cek("tab ketiga (yang pertama dilepas dari memori)", m.sampai(title="Isian", cur=2) and len(m.keadaan["tabs"]) == 3, m.keadaan)
m.suruh(select=0)
cek("balik ke tab yang sudah dilepas", m.sampai(title="Dua", cur=0), m.keadaan)
m.suruh(close=2)
m.sampai(cur=0)
m.suruh(close=0)
cek("tutup tab", m.sampai(title="Satu", cur=0) and len(m.keadaan["tabs"]) == 1, m.keadaan)

# ---- jari ----
m.ketuk("#ke-dua")
cek("ketuk tautan", m.sampai(title="Dua"), m.keadaan)
m.suruh(back=1)
m.sampai(title="Satu")
m.ketuk("#baru")
cek("tautan ke tab baru", m.sampai(title="Dua", cur=1) and len(m.keadaan["tabs"]) == 2, m.keadaan)
m.suruh(close=1)
m.sampai(title="Satu", cur=0)

x, y = m.tengah("#teks")
lebar = float(m.js("innerWidth"))
m.pesan.clear()
m.jari("down", x, y)
t = m.tunggu(lambda m: "selection" in m, 5)
kata = t and t["selection"].strip()
cek("tahan satu kata", bool(kata) and kata in KALIMAT and " " not in kata, t)
m.jari("move", x + 4, y + 30)
t = m.tunggu(lambda m: "selection" in m, 5)
cek("geser: teksnya nambah", bool(t) and len(t["selection"]) > len(kata or "") and t["selection"].strip() in KALIMAT, t)
m.foto("pilih")
m.jari("up", x + 4, y + 30)
m.suruh(copy=1)
t = m.tunggu(lambda m: "selection" in m, 5)
cek("salin: pilihannya dilepas", bool(t) and t["selection"] == "", t)

x, y = m.tengah("#ke-dua")
m.pesan.clear()
m.jari("down", x, y)
t = m.tunggu(lambda m: "selection" in m, 5)
m.jari("up", x, y)
time.sleep(1)
m.baca(0.1)
cek("tahan sebuah tautan: katanya kepilih, tidak kebuka", bool(t) and t["selection"].strip() in "Pergi ke halaman kedua".split() and m.keadaan["title"] == "Satu", (t, m.keadaan))
m.pesan.clear()
m.jari("down", lebar - 8, 500)
time.sleep(0.06)
m.jari("up", lebar - 8, 500)
t = m.tunggu(lambda m: "selection" in m, 5)
cek("ketuk tempat kosong: pilihannya hilang", bool(t) and t["selection"] == "", t)
m.suruh(select_all=1)
t = m.tunggu(lambda m: "selection" in m, 5)
cek("pilih semua", bool(t) and "Pergi ke halaman kedua" in t["selection"], t)
m.suruh(unselect=1)
t = m.tunggu(lambda m: "selection" in m, 5)
cek("batal pilih", bool(t) and t["selection"] == "", t)

# ---- isian ----
m.suruh(go=f"{SITUS}/isian")
m.sampai(title="Isian")
m.ketuk("#kolom")
time.sleep(0.5)
m.kirim({"type": "halo é"})
time.sleep(0.3)
cek("mengetik", m.js("document.querySelector('#kolom').value") == "halo é", m.js("document.activeElement.id + '|' + document.querySelector('#kolom').value"))
m.ketuk("#berkas")
t = m.tunggu(lambda m: "pick" in m, 5)
if cek("situs minta berkas", bool(t) and t["pick"]["multiple"] is False, t):
    m.kirim({"picked": {"id": t["pick"]["id"], "files": [f"{RUMAH}/Dokumen/surat.txt"]}})
    time.sleep(0.5)
    cek("berkasnya sampai", m.js("document.querySelector('#berkas').files[0]?.name + ' ' + document.querySelector('#berkas').files[0]?.size") == "surat.txt 9")
m.ketuk("#pilih")
t = m.tunggu(lambda m: "choose" in m, 5)
if cek("daftar pilihan", bool(t) and [(o["label"], o["on"], o["off"], o["group"]) for o in t["choose"]["options"]]
       == [("Satu", True, False, ""), ("Dua", False, False, ""), ("Tiga", False, False, "Lain"), ("Empat", False, True, "Lain")], t):
    m.kirim({"chosen": {"id": t["choose"]["id"], "options": [2]}})
    time.sleep(0.5)
    cek("pilihannya dipakai", m.js("document.querySelector('#pilih').value") == "Tiga", m.js("document.querySelector('#pilih').value"))
m.foto("isian")
m.js("setTimeout(() => { window.jawab = confirm('Yakin?') + '|' + prompt('Nama?', 'Budi') }, 0)")
t = m.tunggu(lambda m: "dialog" in m, 5)
if cek("pertanyaan situs", bool(t) and (t["dialog"]["kind"], t["dialog"]["text"], t["dialog"]["site"]) == ("confirm", "Yakin?", "127.0.0.1"), t):
    m.kirim({"answered": {"id": t["dialog"]["id"], "ok": True}})
    t = m.tunggu(lambda m: "dialog" in m, 5)
    cek("pertanyaan dengan isian", bool(t) and (t["dialog"]["kind"], t["dialog"]["value"]) == ("prompt", "Budi"), t)
    if t:
        m.kirim({"answered": {"id": t["dialog"]["id"], "ok": True, "value": "Ani"}})
        time.sleep(0.3)
        cek("jawabannya sampai", m.js("window.jawab") == "true|Ani", m.js("window.jawab"))
m.keadaan = {**m.keadaan, "loading": None}
m.ketuk("#penuh")
cek("layar penuh", m.sampai(full=True, lama=5), m.keadaan)
m.suruh(back=1)
cek("mundur keluar dari layar penuh", m.sampai(full=False, title="Isian", lama=5), m.keadaan)

# ---- unduhan ----
def unduh(nama, mulai, berkas, isi, jadi=None):
    mulai()
    t = m.tunggu(lambda m: "ask_dest" in m, 10)
    if not cek(f"{nama}: ditanya mau ke mana", bool(t) and t["ask_dest"]["name"] == berkas, (t, m.pesan)):
        return
    m.kirim({"dest": {"id": t["ask_dest"]["id"], "folder": f"{RUMAH}/Downloads"}})
    t = m.tunggu(lambda m: m.get("download", {}).get("done"), 15)
    jalur = f"{RUMAH}/Downloads/{jadi or berkas}"
    ada = os.path.exists(jalur) and open(jalur, "rb").read() == isi
    cek(f"{nama}: berkasnya utuh", bool(t) and t["download"]["path"] == jalur and ada, (t, os.listdir(f"{RUMAH}/Downloads")))


m.suruh(go=f"{SITUS}/satu")
m.sampai(title="Satu")
unduh("tautan ke berkas", lambda: m.ketuk("#zip"), "berkas.zip", ZIP)
cek("halamannya tetap", m.keadaan["title"] == "Satu", m.keadaan)
cek("situs tahu dari mana", minta("/berkas.zip")[-1].get("Referer") == f"{SITUS}/satu", minta("/berkas.zip"))
unduh("alamat berkas yang diketik", lambda: m.suruh(go=f"{SITUS}/berkas.zip"), "berkas.zip", ZIP, "berkas (1).zip")
unduh("yang baru ketahuan setelah dibuka", lambda: m.ketuk("#apk"), "ambil.apk", ZIP[:100000])
cek("lalu balik ke halamannya", m.sampai(title="Satu"), m.keadaan)
sebelum = sorted(os.listdir(f"{RUMAH}/Downloads"))
m.suruh(go=f"{SITUS}/berkas.zip")
t = m.tunggu(lambda m: "ask_dest" in m, 10)
m.kirim({"dest": {"id": t["ask_dest"]["id"], "folder": None}} if t else {"wake": 1})
time.sleep(1)
cek("batal: tidak ada berkas", sorted(os.listdir(f"{RUMAH}/Downloads")) == sebelum, os.listdir(f"{RUMAH}/Downloads"))
m.suruh(go=f"{SITUS}/halaman.zip")
cek("alamatnya .zip tapi halaman: dibuka", m.sampai(title="Bukan berkas"), m.keadaan)

# ---- iklan, ikon, baris aneh ----
m.suruh(go=f"{SITUS}/iklan")
m.sampai(title="Iklan")
cek("iklan tidak diminta", not minta("/iklan.js") and m.js("typeof window.iklan") == "undefined", minta("/iklan.js"))
cek("kotak iklan disembunyikan", m.js("getComputedStyle(document.querySelector('.adsbygoogle')).display") == "none")
m.suruh(lite=False)
cek("Lite mati: semuanya dimuat", m.sampai(title="Iklan", lite=False) and m.js("typeof window.iklan") == "number", (m.keadaan, minta("/iklan.js")))
m.suruh(lite=True)
m.sampai(title="Iklan", lite=True)
m.suruh(go=f"{SITUS}/nakal")
m.sampai(title="Nakal")
time.sleep(4)
m.suruh(reload=1)
m.sampai(title="Nakal")
cek("jendela yang tidak diminta tidak kebuka", len(m.keadaan["tabs"]) == 1, m.keadaan)
m.suruh(save_icon=f"{RUMAH}/ikon/situs.png")
time.sleep(0.5)
cek("ikon situs disimpan", os.path.exists(f"{RUMAH}/ikon/situs.png") and open(f"{RUMAH}/ikon/situs.png", "rb").read(4) == b"\x89PNG")
for aneh in (b"{", b"[]", b"42", b"", b'{"select": "x"}', b'{"close": 99}', b'{"picked": 1}', b'{"dest": {}}', b"\xff\xfe"):
    m.kirim(aneh)
m.suruh(wake=1)
cek("baris aneh tidak menghentikannya", m.sampai(title="Nakal", lama=5), m.keadaan)

# ---- dibuka dua kali, ditutup, dibuka lagi ----
lagi = subprocess.run([PROGRAM, f"{SITUS}/dua"], env={**os.environ, "HOME": RUMAH}, timeout=30, capture_output=True)
cek("dibuka dua kali: alamatnya ke yang sudah jalan", lagi.returncode == 0 and m.sampai(title="Dua", cur=1), (lagi, m.keadaan))
m.suruh(go=f"{SITUS}/kue")
m.sampai(title="Kue")
kode, lama = m.tutup()
cek(f"berhenti waktu disuruh ({lama:.1f} s)", kode == 0, kode)
diminta.clear()
m = Mesin()
cek("tabnya masih ada", m.sampai(title="Kue", cur=1) and len(m.keadaan["tabs"]) == 2, m.keadaan)
cek("kuenya juga", "kue=enak" in (minta("/kue") or [{}])[0].get("Cookie", ""), minta("/kue"))
m.tutup()
simpan_tab("/satu")
diminta.clear()
m = Mesin(CHEIP_WEB_STANDBY="1")
m.keadaan = {}
time.sleep(2)
m.baca(0.1)
cek("disiapkan duluan: belum memuat apa-apa", not [p for _, p, _ in diminta], diminta)
m.suruh(wake=1)
cek("dibangunkan", m.sampai(title="Satu"), m.keadaan)
m.pesan.clear()
m.kirim({"measure": 1})
t = m.tunggu(lambda m: "measured" in m)
print("       memori:", t and t["measured"])
m.tutup()
print(f"\n{gagal} gagal" if gagal else "\nsemuanya lulus")
sys.exit(bool(gagal))
