# Daya pancar Bluetooth (WCN36xx lewat SMD): ditampilkan, atau dengan "android" dipasang setelan yang dikirim Android ke
# radio Redmi 4A tiap Bluetooth dinyalakan (hci_qcomm_init). Tidak permanen, hilang waktu HP restart. Jalankan sebagai root
import ctypes, os, select, struct, sys

c = ctypes.CDLL(None, use_errno=True)
s = c.socket(31, 3, 1)  # AF_BLUETOOTH, SOCK_RAW, BTPROTO_HCI
if s < 0 or c.bind(s, struct.pack("HHH", 31, 0, 0), 6) or c.setsockopt(s, 0, 2, struct.pack("IIIHxx", 1 << 4, 0xFFFFFFFF, 0xFFFFFFFF, 0), 16):
    sys.exit("soket HCI: " + os.strerror(ctypes.get_errno()))

def cmd(op, data=b""):
    os.write(s, struct.pack("<BHB", 1, op, len(data)) + data)
    while select.select([s], [], [], 3)[0]:
        e = os.read(s, 260)
        # jawabannya Command Complete, atau event khusus pabrik untuk perintah khusus pabrik
        if e[1] == 0x0E and e[4:6] == struct.pack("<H", op) or e[1] == 0xFF:
            return e[3:]
    return b""

def dbm(e):
    return "%d dBm" % struct.unpack("b", e[4:5]) if len(e) > 4 and e[3] == 0 else "tidak dijawab (%s)" % e.hex(" ")

if sys.argv[1:] == ["android"]:
    # kelas LE 2, kelas BR/EDR 1: bawaan init.qcom.bt.sh
    for t in "01 5f 02 00 0b", "01 53 03 07 07 07", "01 24 0c ff 03 07 09 09 09 00 00 09 09 04 00":
        print("setel tag", t[3:5], "dijawab", cmd(0xFC0B, bytes.fromhex(t)).hex(" ") or "tidak ada")
print("daya: inquiry", dbm(cmd(0x0C58)), "| LE", dbm(cmd(0x2007)))
