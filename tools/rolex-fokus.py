#!/usr/bin/env python3
"""Motor fokus kamera belakang rolex: makin tajam gambarnya, makin gede JPEG-nya. Dicoba dari posisi 0 sampai 1000.

python3 rolex-fokus.py [nama], app Kamera ditutup dulu, HP-nya diem. Foto paling tajam disimpan di nama.jpg"""
import ctypes as C, fcntl, glob, struct, sys, time

nama = sys.argv[1] if len(sys.argv) > 1 else "fokus"
P, SINK, WAKTU = C.c_void_p, b"s", 5 * 10**9
G, A = C.CDLL("libgstreamer-1.0.so.0"), C.CDLL("libgstapp-1.0.so.0")
for f, balik, *isi in ((G.gst_parse_launch, P, C.c_char_p, P), (G.gst_bin_get_by_name, P, P, C.c_char_p), (G.gst_element_set_state, C.c_int, P, C.c_int),
                       (G.gst_sample_get_buffer, P, P), (G.gst_buffer_get_size, C.c_size_t, P), (G.gst_buffer_extract, C.c_size_t, P, C.c_size_t, P, C.c_size_t),
                       (G.gst_mini_object_unref, None, P), (A.gst_app_sink_try_pull_sample, P, P, C.c_uint64)):
    f.restype, f.argtypes = balik, isi
lensa = next((d for d in glob.glob("/sys/class/video4linux/v4l-subdev*") if open(d + "/name").read().startswith("dw9714")), None)
if not lensa: sys.exit("Motor fokusnya nggak ada di kernel")
lensa = open("/dev/" + lensa.rsplit("/", 1)[1], "r+b", buffering=0)
fokus = lambda v: fcntl.ioctl(lensa, 0xc008561c, struct.pack("Ii", 0x009a090a, v))  # VIDIOC_S_CTRL, FOCUS_ABSOLUTE
G.gst_init(None, None)
pipa = G.gst_parse_launch(b'libcamerasrc camera-name="/base/soc@0/cci@1b0c000/i2c-bus@0/camera-sensor@10" ! video/x-raw,format=RGBA,width=1280,height=960 '
                          b'! videoconvert ! jpegenc quality=85 ! appsink name=s max-buffers=1 drop=true sync=false', None)
sink = G.gst_bin_get_by_name(pipa, SINK)
def jpeg():
    s = A.gst_app_sink_try_pull_sample(sink, WAKTU)
    if not s: sys.exit("Kameranya nggak ngasih gambar. App Kamera udah ditutup?")
    b = G.gst_sample_get_buffer(s); n = G.gst_buffer_get_size(b); d = C.create_string_buffer(n)
    G.gst_buffer_extract(b, 0, d, n); G.gst_mini_object_unref(s)
    return d.raw
G.gst_element_set_state(pipa, 4)
t = time.time(); n = 0
while time.time() - t < 6: jpeg(); n += 1     # exposure-nya nyesuain dulu
print(f"{n / 6:.1f} gambar per detik")
hasil = []
for v in range(0, 1001, 50):
    fokus(v); time.sleep(0.15); jpeg(); jpeg()
    hasil.append((sorted(len(jpeg()) for _ in range(3))[1], v))
banyak = max(hasil)[0]
for k, v in hasil: print(f"{v:5} {k >> 10:5} KB {'#' * (k * 40 // banyak)}")
fokus(max(hasil)[1]); time.sleep(0.3); jpeg(); jpeg()
open(nama + ".jpg", "wb").write(jpeg())
print("paling tajam di", max(hasil)[1], "- fotonya", nama + ".jpg")
G.gst_element_set_state(pipa, 1)
