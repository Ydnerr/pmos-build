"""Shell tiruan: menyetir cheip-servo lewat cheip-web.sock seperti shell Cheip dan memeriksa jawabannya.

    python3 servo-tes-mesin.py /jalur/cheip-servo FOLDER_FOTO

Halamannya dari servo_halaman.py, jadi tidak perlu internet. Sentuhan dan ketikan lewat perintah
khusus tes (CHEIP_SERVO_TEST=1), karena weston di CI tidak punya layar sentuh; jari dan keyboard yang
sebenarnya dites di dalam compositor Cheip (servo-di-cheip.sh). Keluar 1 kalau ada yang gagal.
"""
import atexit
import glob
import json
import os
import signal
import socket
import subprocess
import sys
import time

from PIL import Image

import servo_halaman
from servo_halaman import KALIMAT, SITUS, ZIP, diminta

PROGRAM, FOTO = sys.argv[1:3]
RUMAH = "/tmp/rumah-mesin"
DATA = f"{RUMAH}/.local/share/cheip-web"
SOCK = os.path.join(os.environ["XDG_RUNTIME_DIR"], "cheip-web.sock")


class Mesin:
    """Satu cheip-servo yang jalan, dan shell yang tersambung ke situ"""

    def __init__(self, *alamat, **env):
        self.log = open(f"{FOTO}/mesin.log", "a")
        self.proses = subprocess.Popen([PROGRAM, *alamat], stdout=self.log, stderr=self.log,
                                       env={**os.environ, "HOME": RUMAH, "CHEIP_SERVO_TEST": "1", "HOST_FILE": "/tmp/hosts", **env})
        atexit.register(self.proses.kill)  # jangan sampai tertinggal: browser berikutnya menyerahkan alamat ke situ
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
    f.write("".join(f"127.0.0.1 {h}\n" for h in ("situs.test", *servo_halaman.JARINGAN_IKLAN)))
servo_halaman.mulai()
os.makedirs(f"{RUMAH}/Downloads", exist_ok=True)
os.makedirs(f"{RUMAH}/Dokumen", exist_ok=True)
with open(f"{RUMAH}/Dokumen/surat.txt", "w") as f:
    f.write("isi surat")
simpan_tab("/satu")

m = Mesin()
cek("tab terakhir kebuka lagi", m.sampai(title="Satu", url=f"{SITUS}/satu", cur=0), m.keadaan)
mesin_log = open(f"{FOTO}/mesin.log").read()
cek("digambar seperti di GPU HP", "GL: FD306A" in mesin_log, mesin_log)
cek("shell gelap, halaman biasa: teksnya tetap hitam", m.js("getComputedStyle(document.body).color + matchMedia('(prefers-color-scheme: dark)').matches")
    == "rgb(0, 0, 0)true", m.js("getComputedStyle(document.body).color"))
cek("nama browsernya HP", "Mobile" in (minta("/satu") or [{}])[0].get("User-Agent", ""), diminta[:1])
m.foto("satu")

m.suruh(go=f"{SITUS}/gelap")
m.sampai(title="Gelap")
cek("halaman yang bisa gelap: teksnya terang", m.js("getComputedStyle(document.body).color") == "rgb(232, 232, 232)", m.js("getComputedStyle(document.body).color"))
m.foto("gelap")
m.suruh(go=f"{SITUS}/lebar")
m.sampai(title="Lebar")
lebar = "[innerWidth, ...[...document.querySelectorAll('p, img')].map(e => Math.round(e.getBoundingClientRect().width))].join()"
cek("gambar besar tidak melebarkan halaman", m.js(lebar) == "360,328,328,328,328", m.js(lebar))
m.foto("lebar")
m.suruh(go=f"{SITUS}/wadah")
m.sampai(title="Wadah")
ukuran = "[a, b].map(e => e.getBoundingClientRect().width).join()"
kecil = m.js(ukuran)
besar = m.js(f"(wadah.style.width = '300px', {ukuran})")
cek("isi sebuah wadah ikut ukurannya", (kecil, besar) == ("100,77", "150,99"), (kecil, besar))
m.foto("wadah")
(x, y), gambar = m.tengah("svg"), Image.open(f"{FOTO}/mesin-wadah.png").convert("RGB")
warna = [gambar.getpixel((int(x + dx) * 2, int(y) * 2)) for dx in (-25, 25)]
cek("warna SVG dari var(), juga di dalam gradien", warna == [(0, 160, 0)] * 2, warna)
m.suruh(back=1)
m.sampai(title="Lebar")
m.suruh(back=1)
m.sampai(title="Gelap")
m.suruh(back=1)
m.sampai(title="Satu")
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

# ---- situs tanpa skrip ----
hasil = "document.querySelector('#hasil').textContent + '|' + (window.luar || 0) + '|' + !!(document.querySelector('#ganti') || {}).offsetHeight"
m.suruh(go=f"{SITUS}/skrip")
m.sampai(title="Skrip", scripts=True)
cek("skrip jalan seperti biasa", m.js(hasil) == "Skrip jalan|1|false", m.js(hasil))
diminta_dulu = len(minta("/skrip.js"))
m.suruh(scripts=False)
cek("situs ini tanpa skrip", m.sampai(title="Skrip", scripts=False) and m.js(hasil) == "Tanpa skrip|0|true", m.js(hasil))
cek("animasinya cuma sekali", m.js("getComputedStyle(document.querySelector('#hasil')).animationIterationCount") == "1")
m.ketuk("#tombol")
time.sleep(0.3)
cek("tombolnya diam, skripnya tidak diunduh", m.js(hasil) == "Tanpa skrip|0|true" and len(minta("/skrip.js")) == diminta_dulu, m.js(hasil))
m.foto("tanpa-skrip")
m.suruh(scripts=True)
cek("skripnya balik lagi", m.sampai(title="Skrip", scripts=True) and m.js(hasil) == "Skrip jalan|1|false", m.js(hasil))

# ---- halaman yang membuat HP ngos-ngosan ----
def gerak(lama):
    """Gambar per detik, dan bagian dari satu inti CPU yang dipakainya"""
    m.suruh(frames=1)
    m.tunggu(lambda t: "frames" in t)
    time.sleep(lama)
    m.suruh(frames=1)
    f = (m.tunggu(lambda t: "frames" in t) or {}).get("frames") or {"count": 0, "work_ms": 0}
    return round(f["count"] / lama, 1), round(f["count"] * f["work_ms"] / lama / 1000, 2)


m.suruh(go=f"{SITUS}/film")
film = "[a, b].map(v => [v.videoWidth, v.currentTime > 2, v.error?.code].join()).join('|')"
cek("video tidak diambil sebelum diputar", m.sampai(title="Film") and not minta("/film.mp4") and m.js(film) == "0,false,|0,false,", m.js(film))
m.js("a.play().catch(e => window.tolak = e.name)")
time.sleep(0.3)
cek("skrip tidak bisa memutarnya sendiri", m.js("window.tolak") == "NotAllowedError", m.js("window.tolak"))
m.ketuk("#b")
m.ketuk("#a")
time.sleep(1)
m.js("a.play()")  # sudah diputar: tidak boleh jadi berhenti
time.sleep(3)
cek("diketuk: diputar, dan yang rusak bilang begitu", m.js(film) == "640,true,|0,false,4", m.js(film))
m.foto("video")
time.sleep(2)
film = gerak(3)
cek(f"animasi di halamannya tidak menahan video ({film[0]} gambar/detik)", film[0] > 20, film)
m.suruh(go=f"{SITUS}/animasi")
m.sampai(title="Animasi")
time.sleep(1)
cek("animate(), jari dan crypto.subtle ada", m.js("window.hasil") == "finished|red|5|true|32", m.js("window.hasil"))
m.suruh(go=f"{SITUS}/gerak")
m.sampai(title="Gerak")
time.sleep(4.5)  # sentuhan terakhir masih berlaku 4 detik
diam = gerak(3)
m.jari("down", 180, 500)
disentuh = gerak(2)
m.jari("up", 180, 500)
cek(f"animasi yang tidak disentuh berbagi CPU ({diam[0]} gambar/detik, {diam[1]} inti)", 4 <= diam[0] and diam[1] < 0.6, diam)
cek(f"begitu disentuh tidak ditahan ({disentuh[0]} gambar/detik, {disentuh[1]} inti)", disentuh[0] > diam[0] * 1.2, (diam, disentuh))
m.suruh(go=f"{SITUS}/sibuk")
m.sampai(title="Sibuk")
time.sleep(4.5)
sibuk = gerak(3)
cek(f"skrip yang tidak pernah selesai juga ({sibuk[0]} gambar/detik, {sibuk[1]} inti)", 2 <= sibuk[0] and sibuk[1] < 0.6, sibuk)
m.suruh(go=f"{SITUS}/laci")
m.sampai(title="Laci")
baris = int(m.tengah("#laci")[1] * 2)
m.ketuk("#laci")


def layar():
    """Layar weston: mesinnya sendiri baru memotret kalau skripnya sempat"""
    subprocess.run(["weston-screenshooter"], cwd="/tmp", check=True)
    return Image.open(max(glob.glob("/tmp/wayland-screenshot-*"), key=os.path.getmtime)).convert("RGB")


def laci():
    """Tepi kirinya di layar"""
    g = layar()
    return next((x // 2 for x in range(g.width) if g.getpixel((x, baris)) == (0, 160, 0)), -1)


time.sleep(0.3)
tempat = [laci()]
gambar = gerak(0.5)[0]
tempat.append(laci())
cek(f"laci tetap bergeser waktu skripnya sibuk ({gambar} gambar/detik, dari {tempat[0]} ke {tempat[1]})", gambar > 10 and 16 < tempat[0] < tempat[1] < 216, (gambar, tempat))
time.sleep(2.5)
cek("dan berhenti di tempatnya", laci() == 216 and m.js("laci.getBoundingClientRect().x") == "216", (laci(), m.js("laci.getBoundingClientRect().x")))
m.suruh(go=f"{SITUS}/usap")
m.sampai(title="Usap")
baris = int(m.tengah("#kotak")[1] * 2)
m.jari("down", 180, 400)
for y in range(370, 190, -30):
    time.sleep(1 / 60)
    m.jari("move", 180, y)
m.jari("up", 180, 220)
time.sleep(2.2)  # skripnya: 0,7 detik, lalu 1,2 detik di touchend, lalu 2 detik lagi
tempat = laci()
cek("usapan waktu skripnya sibuk: sampai ujung, bukan ditahan", m.js("hasil.join()") == "220", m.js("hasil.join()"))
cek(f"dan hasilnya langsung bergeser di layar (di {tempat})", 16 < tempat < 216, tempat)
m.suruh(go=f"{SITUS}/antre")
m.sampai(title="Antre")
x, y = (int(v * 2) for v in m.tengah("#kotak"))
m.jari("down", 180, 500)
for i in range(1, 9):
    time.sleep(1 / 60)
    m.jari("move", 180, 500 - i * 15)
time.sleep(0.5)
warna = layar().getpixel((x, y + 40))
m.jari("up", 180, 380)
cek("digulir walaupun tugas skripnya masih antre 2 detik", warna != (0, 160, 0), warna)
nama = {}
for t in os.listdir(f"/proc/{m.proses.pid}/task"):
    nama[open(f"/proc/{m.proses.pid}/task/{t}/comm").read().strip()] = open(f"/proc/{m.proses.pid}/task/{t}/stat").read().rsplit(")", 1)[1].split()[16]
cek("skrip dan gaya halaman mengalah", nama["cheip-servo"] == "0" and {v for n, v in nama.items() if n.startswith(("Script", "Style"))} == {"5"}, nama)
m.suruh(go=f"{SITUS}/satu")
m.sampai(title="Satu")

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
m.suruh(go=f"{SITUS}/tulis")
m.sampai(title="Tulis")
m.ketuk("#tulis")
time.sleep(0.5)
m.kirim({"type": "halo"})
time.sleep(0.3)
cek("mengetik di kolom chat", m.js("window.data + '|' + document.querySelector('#tulis').textContent") == "halo|halo", m.js("document.querySelector('#tulis').innerHTML"))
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
# lewat nama, bukan 127.0.0.1: di alamat itu skrip dari situs lain diblokir sebagai "mixed content"
m.suruh(go=f"http://situs.test:{servo_halaman.PORT}/iklan")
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
lama = m
lama.proses.send_signal(signal.SIGTERM)
while os.path.exists(SOCK):  # jangan sampai tersambung ke yang lama
    time.sleep(0.001)
m = Mesin()
cek("ditutup dan langsung dibuka lagi: yang baru nunggu yang lama", m.sampai(title="Kue") and lama.proses.wait(5) == 0, m.keadaan)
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
