#!/usr/bin/env python3
"""Speaker rolex lewat filter di chip suaranya: kiri dan kanan dicampur, bass yang nggak kuat diputer dibuang, desisnya diturunin.

sudo python3 rolex-eq.py pasang   drivernya dipasang di sebelah yang asli, terus restart
python3 rolex-eq.py gantian       0, 1, 2, 3 gantian tiap 7 detik, dua kali, waktu lagunya jalan
python3 rolex-eq.py 0 | 1 | 2 | 3 pilih satu (0 = kayak semula)
python3 rolex-eq.py 6500 -5 0.8   coba sendiri: Hz, dB, lebarnya (makin kecil makin lebar)
sudo python3 rolex-eq.py copot    driver asli lagi, terus restart"""
import gzip, math, os, shutil, subprocess, sys, time

FS, KO = 48000, "snd-soc-msm8916-digital.ko"
def potong_bawah(f):
    k = math.tan(math.pi * f / FS); n = 1 + math.sqrt(2) * k + k * k
    return [1 / n, -2 / n, 1 / n, 2 * (k * k - 1) / n, (1 - math.sqrt(2) * k + k * k) / n]
def lonceng(f, db, q):
    a, w = 10 ** (db / 40), 2 * math.pi * f / FS; al = math.sin(w) / (2 * q); n = 1 + al / a; c = -2 * math.cos(w) / n
    return [(1 + al * a) / n, c, (1 - al * a) / n, c, (1 - al / a) / n]
PILIHAN = {"1": [potong_bawah(250)], "2": [potong_bawah(250), lonceng(6500, -6, 0.8)], "3": [potong_bawah(250), lonceng(6500, -10, 0.7)]}
# lima angka per tahap, 30 bit dengan 28 di belakang koma, byte kecil duluan
byte = lambda t: ",".join(str(b) for c in t for b in (round(c * (1 << 28)) & 0x3fffffff).to_bytes(4, "little"))
set_ = lambda nama, v: subprocess.run(["amixer", "-q", "-c0", "cset", f"name={nama}", str(v)], check=True)
def pakai(tahap):
    if not tahap: set_("RX2 MIX1 INP2", "ZERO"); set_("RX2 MIX1 INP1", "RX2"); return
    for i, sisi in (("1", "RX1"), ("2", "RX2")):
        for n in range(5):
            set_(f"IIR{i} Band{n + 1} Switch", int(n < len(tahap)))
            if n < len(tahap): set_(f"IIR{i} Band{n + 1}", byte(tahap[n]))
        set_(f"IIR{i} INP1 MUX", sisi); set_(f"IIR{i} INP1 Volume", 84 - 6)  # separuh kiri + separuh kanan
    set_("RX2 MIX1 INP1", "IIR1"); set_("RX2 MIX1 INP2", "IIR2")
mau = sys.argv[1] if len(sys.argv) > 1 else ""
D = f"/lib/modules/{os.uname().release}/updates"
if mau == "hitung":
    for n, tahap in PILIHAN.items():
        z = lambda f: complex(math.cos(2 * math.pi * f / FS), -math.sin(2 * math.pi * f / FS))
        kuat = lambda f: sum(20 * math.log10(abs((t[0] + t[1] * z(f) + t[2] * z(f) ** 2) / (1 + t[3] * z(f) + t[4] * z(f) ** 2))) for t in tahap)
        print(n, *(f"{f} Hz {kuat(f):+.1f} dB |" for f in (100, 250, 500, 1000, 3000, 5000, 6500, 9000, 13000))); print("  ", byte(tahap[-1]))
elif mau == "pasang":
    if gzip.open("/proc/config.gz").read() != open("config", "rb").read(): sys.exit("Kernelnya beda dari yang gw build, jangan dipasang")
    r = subprocess.run(["insmod", KO], capture_output=True, text=True)  # "File exists" = filenya diterima kernel
    if "File exists" not in r.stderr: sys.exit("Ditolak: " + r.stderr)
    os.makedirs(D, exist_ok=True); shutil.copy(KO, D); subprocess.run(["depmod", "-a"], check=True); print("Kepasang. Restart HP-nya")
elif mau == "copot":
    os.remove(f"{D}/{KO}"); subprocess.run(["depmod", "-a"], check=True); print("Udah dicopot. Restart HP-nya")
elif mau == "gantian":
    for n in "01230123": print(n, "(sekarang)" if n == "0" else ""); pakai(PILIHAN.get(n)); time.sleep(7)
    pakai(None)
elif mau == "0" or mau in PILIHAN: pakai(PILIHAN.get(mau))
elif len(sys.argv) == 4: pakai([potong_bawah(250), lonceng(*map(float, sys.argv[1:]))])
else: sys.exit(__doc__)
