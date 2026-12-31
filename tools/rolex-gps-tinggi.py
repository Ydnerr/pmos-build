#!/usr/bin/env python3
"""GPS Redmi 4A: apa yang bikin satelitnya kedengeran. Di tempat terbuka, paling lama 10 menit, jalankan sebagai root,
sesudah HP di-restart.

Empat cara dicoba bergantian, semuanya diberi jam dan data satelit dari internet: cara lama (tidak menyebut akurasi,
modem lalu memakai yang rendah: location_service_v02.h, "defaults to LOW"), akurasi tinggi seperti Android, cara lama
sesudah data GPS lama di modem dihapus, dan dua-duanya. Yang terakhir menunggu sampai dapat posisi.
Koordinat tidak ditampilkan: hasilnya aman dikirim ke orang lain."""
import functools, signal, struct, sys, time, types, urllib.request

print = functools.partial(print, flush=True)
signal.signal(signal.SIGHUP, lambda *a: sys.exit())  # SSH putus: radionya tetap dimatikan
# pembaca GPS lewat QMI, dari port xiaomi-nitrogen di repo Cheip OS (GPL-3.0)
CL = "https://raw.githubusercontent.com/cheipstudio-cmyk/cheip-os/41e52278a6a44c67e54a0a2155ab263276c2b843/devices/xiaomi-nitrogen/pmaports/device-xiaomi-nitrogen/cheip-location"
m = types.ModuleType("cheip_location")
exec(urllib.request.urlopen(CL, timeout=40).read(), m.__dict__)
u32 = lambda jenis, angka: m.tlv(jenis, struct.pack("<I", angka))


def suruh(kerja, *isi):
    try:
        return kerja(*isi)
    except m.Fail as e:
        print("  %s" % e)


def coba(nama, tinggi, hapus, batas):
    """Satu cara, paling lama `batas` detik. Berhenti begitu dapat posisi"""
    if hapus:
        suruh(loc.call, 0x44, m.tlv(1, b"\1"))
    suruh(m.inject_time, loc, lambda t: None)
    suruh(m.inject_orbits, loc, lambda t: print("  " + t))
    # sesi 1, terus-menerus, laporan sementara, tiap detik
    loc.request(m.START, m.tlv(1, b"\1") + u32(0x10, 1) + (u32(0x11, 3) if tinggi else b"") + u32(0x12, 1) + u32(0x13, 1000))
    mulai, kuat, banyak, posisi = time.monotonic(), {}, 0, "belum dapat posisi"
    while time.monotonic() - mulai < batas:
        msg, f = loc.indication(0.5) or (None, {})
        if msg == m.SV_INFO:
            dengar = [s for s in m.parse_sv(f) if s[2] > 0]
            banyak = max(banyak, len(dengar))
            for s in dengar:
                kuat[s[:2]] = max(kuat.get(s[:2], 0), s[2])
        elif msg == m.POSITION and m.good_fix(m.parse_position(f)):
            posisi = "DAPAT POSISI sesudah %d detik, akurasi %.0f meter" % (time.monotonic() - mulai, m.parse_position(f)["metres"])
            break
    loc.request(m.STOP, m.tlv(1, b"\1"))
    print("%s: %d satelit sekaligus, %s\n  %s" % (nama, banyak, posisi, ", ".join(
        "%s %d = %.0f" % (*k, v) for k, v in sorted(kuat.items(), key=lambda x: -x[1])) or "tidak ada yang kedengaran"))
    time.sleep(3)


loc, dms = m.Qmi(m.LOC), m.Qmi(m.DMS)
dms.request(0x2E, m.tlv(1, b"\0"))
try:
    time.sleep(8)
    suruh(loc.call, m.SET_LOCK, u32(1, 1))
    suruh(loc.call, m.SET_MODE, u32(1, 4))
    loc.request(m.REGISTER, m.tlv(1, struct.pack("<Q", 0x01 | 0x02)))
    coba("1. cara lama", False, False, 80)
    coba("2. akurasi tinggi", True, False, 80)
    coba("3. data lama dihapus", False, True, 80)
    coba("4. dua-duanya", True, True, 300)
except KeyboardInterrupt:
    loc.request(m.STOP, m.tlv(1, b"\1"))
finally:
    dms.request(0x2E, m.tlv(1, b"\1"))
print("== selesai, kirim semuanya")
