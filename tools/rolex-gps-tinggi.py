#!/usr/bin/env python3
"""Cari satelit kayak Android: minta akurasi TINGGI ke modem. Di tempat terbuka, paling lama 8 menit, jalankan sebagai root.

Pembaca GPS yang ada tidak menyebut akurasi, dan modem lalu memakai yang rendah (location_service_v02.h: "defaults to LOW").
Lima menit pertama modemnya mencari dari nol, tanpa jam dan data satelit dari internet; sesudah itu baru dibantu.
Koordinat tidak ditampilkan: hasilnya aman dikirim ke orang lain."""
import functools, mmap, os, signal, struct, sys, time, types, urllib.request

print = functools.partial(print, flush=True)
signal.signal(signal.SIGHUP, lambda *a: sys.exit())  # SSH putus: radionya tetap dimatikan
# pembaca GPS lewat QMI, dari port xiaomi-nitrogen di repo Cheip OS (GPL-3.0)
CL = "https://raw.githubusercontent.com/cheipstudio-cmyk/cheip-os/41e52278a6a44c67e54a0a2155ab263276c2b843/devices/xiaomi-nitrogen/pmaports/device-xiaomi-nitrogen/cheip-location"
m = types.ModuleType("cheip_location")
exec(urllib.request.urlopen(CL, timeout=40).read(), m.__dict__)


def u32(jenis, angka):
    return m.tlv(jenis, struct.pack("<I", angka))


def suruh(nama, pesan, isi):
    try:
        print(nama, "(0 = ya):", loc.call(pesan, isi)[0])
    except m.Fail as e:
        print(nama, "gagal:", e)


def dengar(menit):
    """True kalau dapat posisi"""
    global terbaik, terbanyak
    mulai = cetak = time.monotonic()
    sinyal, status = [], []
    while time.monotonic() - mulai < menit * 60:
        msg, f = loc.indication(0.5) or (None, {})
        if msg == m.SV_INFO:
            d = f.get(0x10, b"\0")
            status = [struct.unpack_from("<I", d, 12 + i * 28)[0] for i in range(d[0])]
            sinyal = [s[2] for s in m.parse_sv(f) if s[2] > 0]
            terbaik, terbanyak = max([terbaik, *sinyal]), max(terbanyak, len(sinyal))
        elif msg == m.POSITION and m.good_fix(m.parse_position(f)):
            print("DAPAT POSISI sesudah %d detik, akurasi %.0f meter" % (time.monotonic() - mulai, m.parse_position(f)["metres"]))
            return True
        if time.monotonic() - cetak >= 15:
            cetak = time.monotonic()
            print("%4d dtk: dicari %d, diikuti %d, kedengeran %d, terkuat %.0f, saklar penguat %s" % (
                cetak - mulai, status.count(2), status.count(3), len(sinyal), max([0, *sinyal]), "nyala" if saklar[1] & 1 else "MATI"))


saklar = memoryview(mmap.mmap(os.open("/dev/mem", os.O_RDWR | os.O_SYNC), 4096, offset=0x1000000 + 118 * 4096)).cast("I")
terbaik = terbanyak = 0
loc, dms = m.Qmi(m.LOC), m.Qmi(m.DMS)
dms.request(0x2E, m.tlv(1, b"\0"))
time.sleep(8)
suruh("kunci dibuka", m.SET_LOCK, u32(1, 1))
suruh("data lama dihapus", 0x44, m.tlv(1, b"\1"))
suruh("mode sendiri", m.SET_MODE, u32(1, 4))
loc.request(m.REGISTER, m.tlv(1, struct.pack("<Q", 0x01 | 0x02 | 0x10 | 0x20 | 0x80)))
try:
    # sesi 1, terus-menerus, akurasi tinggi, laporan sementara, tiap detik
    loc.request(m.START, m.tlv(1, b"\1") + u32(0x10, 1) + u32(0x11, 3) + u32(0x12, 1) + u32(0x13, 1000))
    print("== dari nol, 5 menit")
    if not dengar(5):
        print("== dibantu jam dan data satelit dari internet, 3 menit")
        for bantu in (m.inject_time, m.inject_orbits):
            try:
                bantu(loc, lambda t: print("  " + t))
            except m.Fail as e:
                print("  %s" % e)
        dengar(3)
except KeyboardInterrupt:
    pass
finally:
    loc.request(m.STOP, m.tlv(1, b"\1"))
    dms.request(0x2E, m.tlv(1, b"\1"))
print("== selesai. Satelit terbanyak %d, sinyal terkuat %.0f. Kirim semuanya" % (terbanyak, terbaik))
