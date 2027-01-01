#!/usr/bin/env python3
"""Kamera belakang rolex: motor fokusnya digeser dari 0 sampai 1000, tiap posisi diukur tajamnya dengan tiga cara.

python3 rolex-fokus.py, app Kamera ditutup dulu, HP-nya diem. JPEG = makin detail makin gede (patokannya),
A = cara ngukur app sekarang (kotak 8x8, selisih), B = calon gantinya (kotak 4x4, selisih kuadrat)"""
import ctypes as C, fcntl, glob, struct, sys, time

P, WAKTU = C.c_void_p, 5 * 10**9
G, A = C.CDLL("libgstreamer-1.0.so.0"), C.CDLL("libgstapp-1.0.so.0")
for f, balik, *isi in ((G.gst_parse_launch, P, C.c_char_p, P), (G.gst_bin_get_by_name, P, P, C.c_char_p), (G.gst_element_set_state, C.c_int, P, C.c_int),
                       (G.gst_sample_get_buffer, P, P), (G.gst_buffer_get_size, C.c_size_t, P), (G.gst_buffer_extract, C.c_size_t, P, C.c_size_t, P, C.c_size_t),
                       (G.gst_mini_object_unref, None, P), (A.gst_app_sink_try_pull_sample, P, P, C.c_uint64)):
    f.restype, f.argtypes = balik, isi
coba = len(sys.argv) > 1 and sys.argv[1] == "coba"  # tanpa kamera, buat ngetes skripnya
lensa = next((d for d in glob.glob("/sys/class/video4linux/v4l-subdev*") if open(d + "/name").read().startswith("dw9714")), None)
if not lensa and not coba: sys.exit("Motor fokusnya nggak ada di kernel")
lensa = lensa and open("/dev/" + lensa.rsplit("/", 1)[1], "r+b", buffering=0)
fokus = lambda v: lensa and fcntl.ioctl(lensa, 0xc008561c, struct.pack("Ii", 0x009a090a, v))  # VIDIOC_S_CTRL, FOCUS_ABSOLUTE
SRC = "videotestsrc is-live=true" if coba else 'libcamerasrc camera-name="/base/soc@0/cci@1b0c000/i2c-bus@0/camera-sensor@10"'
# bagian tengah yang diukur app: 3/5 lebar dan tinggi
G.gst_init(None, None)
pipa = G.gst_parse_launch(f'''{SRC} ! video/x-raw,format=RGBA,width=1280,height=960 ! videocrop left=256 right=256 top=192 bottom=192 ! tee name=t
    t. ! queue leaky=downstream max-size-buffers=1 ! videoconvert ! jpegenc quality=85 ! appsink name=j max-buffers=1 drop=true sync=false
    t. ! queue leaky=downstream max-size-buffers=1 ! videoscale method=bilinear ! videoconvert ! video/x-raw,format=GRAY8,width=192,height=144
       ! appsink name=k max-buffers=1 drop=true sync=false'''.encode(), None)
if not pipa: sys.exit("Ada plugin GStreamer yang nggak kepasang")
j, k = (G.gst_bin_get_by_name(pipa, n) for n in (b"j", b"k"))
def ambil(sink):
    s = A.gst_app_sink_try_pull_sample(sink, WAKTU)
    if not s: sys.exit("Kameranya nggak ngasih gambar. App Kamera di rolex udah ditutup?")
    b = G.gst_sample_get_buffer(s); n = G.gst_buffer_get_size(b); d = C.create_string_buffer(n)
    G.gst_buffer_extract(b, 0, d, n); G.gst_mini_object_unref(s)
    return d.raw
def ukur(a, w, h, pangkat):
    d = sum(abs(a[i] - a[i + 1]) ** pangkat for i in range(w * h) if (i + 1) % w) + sum(abs(a[i] - a[i + w]) ** pangkat for i in range(w * (h - 1)))
    return d / (sum(a) / len(a)) ** pangkat
def nilai():
    a = ambil(k); b = [(a[y * 192 + x] + a[y * 192 + x + 1] + a[y * 192 + x + 192] + a[y * 192 + x + 193]) // 4 for y in range(0, 144, 2) for x in range(0, 192, 2)]
    return len(ambil(j)), ukur(b, 96, 72, 1), ukur(a, 192, 144, 2)
G.gst_element_set_state(pipa, 4)
t = time.time(); n = 0
while time.time() - t < 6: ambil(j); n += 1     # exposure-nya nyesuain dulu
print(f"{n / 6:.1f} gambar per detik")
hasil = []
for v in range(0, 1001, 50):
    fokus(v); time.sleep(0.4); ambil(j); ambil(k)
    hasil.append([sorted(x)[1] for x in zip(nilai(), nilai(), nilai())])
puncak = [max(x) or 1 for x in zip(*hasil)]
print("posisi  JPEG    A    B   (persen dari yang paling tajam)")
for v, x in zip(range(0, 1001, 50), hasil): print(f"{v:6}" + "".join(f"{100 * a / p:5.0f}" for a, p in zip(x, puncak)))
print("paling tajam:", *(f"{nm} {50 * max(range(21), key=lambda i: hasil[i][c])}" for c, nm in enumerate(("JPEG", "A", "B"))))
fokus(300); G.gst_element_set_state(pipa, 1)
