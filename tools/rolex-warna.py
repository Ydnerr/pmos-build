#!/usr/bin/env python3
"""Kamera belakang rolex: ukur hitamnya sensor, terus foto satu barang dengan empat setelan warna jadi warna.jpg.
Nggak masang apa-apa. App Kamera ditutup dulu, ov13850.yaml ditaruh di folder yang sama."""
import ctypes as C, os, re, subprocess, sys, time

P, S = C.c_void_p, os.path.dirname(os.path.abspath(__file__)) + "/"
G, A = C.CDLL("libgstreamer-1.0.so.0"), C.CDLL("libgstapp-1.0.so.0")
for f, balik, *isi in ((G.gst_parse_launch, P, C.c_char_p, P), (G.gst_bin_get_by_name, P, P, C.c_char_p), (G.gst_element_set_state, C.c_int, P, C.c_int),
                       (G.gst_sample_get_buffer, P, P), (G.gst_buffer_get_size, C.c_size_t, P), (G.gst_buffer_extract, C.c_size_t, P, C.c_size_t, P, C.c_size_t),
                       (G.gst_mini_object_unref, None, P), (A.gst_app_sink_try_pull_sample, P, P, C.c_uint64)):
    f.restype, f.argtypes = balik, isi
COBA = os.environ.get("COBA")  # tanpa kamera, buat ngetes skripnya
SRC = f"videotestsrc is-live=true {COBA}" if COBA else 'libcamerasrc camera-name="/base/soc@0/cci@1b0c000/i2c-bus@0/camera-sensor@10"'

def terakhir(pipa, detik):
    """Gambar terakhir sesudah pipa-nya jalan sekian detik"""
    G.gst_init(None, None)
    p = G.gst_parse_launch((pipa + " ! appsink name=k max-buffers=1 drop=true sync=false").encode(), None)
    k, d, t = G.gst_bin_get_by_name(p, b"k"), None, time.time(); G.gst_element_set_state(p, 4)
    while time.time() - t < detik:
        s = A.gst_app_sink_try_pull_sample(k, 8 * 10**9)
        if not s: sys.exit("Kameranya nggak ngasih gambar. App Kamera di rolex udah ditutup?")
        b = G.gst_sample_get_buffer(s); n = G.gst_buffer_get_size(b); d = C.create_string_buffer(n)
        G.gst_buffer_extract(b, 0, d, n); G.gst_mini_object_unref(s)
    G.gst_element_set_state(p, 1); return d.raw

if sys.argv[1:] == ["hitam"]:
    d, hasil = terakhir(SRC + " ! video/x-raw,format=RGBA,width=1280,height=960", 4), []
    for c in range(3):
        k, n, v = d[c::4], 0, -1
        while n < len(k) // 2: v += 1; n += k.count(v)
        hasil.append((v / 255) ** 2.2 * 255)   # gamma library-nya dibalik
    print(*(f"{x:.2f}" for x in hasil)); sys.exit()
if sys.argv[1:2] == ["foto"]:
    open(sys.argv[2], "wb").write(terakhir(SRC + " ! video/x-raw,format=RGBA,width=1280,height=960 ! videoscale ! video/x-raw,width=800,height=600 ! videoflip method=clockwise ! videoconvert ! jpegenc quality=92", 5)); sys.exit()

def anak(setelan, *tugas):
    while True:
        r = subprocess.run([sys.executable, __file__, *tugas], env={**os.environ, "LIBCAMERA_SOFTISP_TUNING_FILE": setelan, "LIBCAMERA_LOG_LEVELS": "IPAProxy:INFO"}, capture_output=True, text=True)
        if "Resource busy" not in r.stderr: break
        input("Kameranya lagi dipakai app Kamera. Tutup app-nya sampai hilang dari daftar app terakhir, terus Enter... ")
    if r.returncode: sys.exit(r.stdout + r.stderr[-1500:])
    if not COBA and setelan not in r.stderr: sys.exit("Setelannya nggak kepakai:\n" + r.stderr[-800:])
    return r.stdout.split()
def tulis(nama, isi): open(S + nama, "w").write(isi); return S + nama

isi = open(S + "ov13850.yaml").read(); polos = re.sub(r"  - Ccm:.*?(?=  - Adjust:)", "", isi, flags=re.S)
if os.path.exists(S + "hitam.txt"): h = [float(x) for x in open(S + "hitam.txt").read().split()]
else:
    input("Telentangin HP-nya di kasur, kamera belakang ketutup rapat. Terus Enter... ")
    h = [float(x) for x in anak(tulis("nol.yaml", re.sub(r"blackLevel: \d+", "blackLevel: 0", polos)), "hitam")]
    if max(h) > 24 or max(h) - min(h) > 2: sys.exit(f"Belum gelap beneran {h}, ulangi.")
    tulis("hitam.txt", " ".join(map(str, h)))
print("hitam R G B:", *h, "dari 255, atau", *(round(x * 1023 / 255) for x in h), "dari 1023")
hitam = lambda s: re.sub(r"blackLevel: \d+", f"blackLevel: {round(sorted(h)[1]) * 256}", s)
def warna(r, b):   # baris merah kali r, baris biru kali b
    def m(x): return "ccm: [" + ", ".join(f"{float(v) * (r, 1, b)[i // 3]:.4f}" for i, v in enumerate(re.findall(r"-?\d+\.\d+", x.group(0)))) + "]"
    return re.sub(r"ccm: \[.*?\]", m, hitam(isi), flags=re.S)
setelan = ("/usr/share/libcamera/ipa/softisp/uncalibrated.yaml", tulis("2.yaml", warna(1, 1)), tulis("3.yaml", warna(.95, 1.06)), tulis("4.yaml", warna(.91, 1.15)))
input("Arahin kamera belakang ke barang yang warnanya rame, di tempat terang. Kira-kira aja, app Kamera-nya jangan dibuka. Enter, terus tahan diem 30 detik... ")
for i, y in enumerate(setelan, 1): anak(y, "foto", f"{S}{i}.jpg"); print("foto", i)
subprocess.run([sys.executable, "-c", f"""import ctypes as C
G = C.CDLL("libgstreamer-1.0.so.0"); G.gst_init(None, None); G.gst_parse_launch.restype = G.gst_element_get_bus.restype = C.c_void_p
p = C.c_void_p(G.gst_parse_launch(b'compositor name=m sink_1::xpos=600 sink_2::ypos=800 sink_3::xpos=600 sink_3::ypos=800 ! videoconvert ! jpegenc quality=90 ! filesink location={S}warna.jpg '
    b'{" ".join(f"filesrc location={S}{i}.jpg ! jpegdec ! videoconvert ! m.sink_{i - 1}" for i in range(1, 5))}', None))
G.gst_element_set_state(p, 4); G.gst_bus_timed_pop_filtered(C.c_void_p(G.gst_element_get_bus(p)), C.c_uint64(20 * 10**9), 3); G.gst_element_set_state(p, 1)"""])
print("Jadi: warna.jpg (kiri atas 1 = sekarang, kanan atas 2 = netral, kiri bawah 3 = agak dingin, kanan bawah 4 = dingin)" if os.path.exists(S + "warna.jpg") else "warna.jpg nggak jadi, kirim 1.jpg sampai 4.jpg aja")
