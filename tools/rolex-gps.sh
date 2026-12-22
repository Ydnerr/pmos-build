#!/bin/sh
# GPS Redmi 4A (rolex) di Cheip OS. GPS ada di dalam modem, jadi yang dicek:
# modemnya hidup, layanan GPS-nya menjawab, dan satelitnya terdengar.
#
#   sudo sh rolex-gps.sh              keadaan modem (dinyalakan dulu kalau mati)
#   sudo sh rolex-gps.sh tes [MENIT]  cari satelit, di luar rumah (bawaan 5 menit)
#
# Partisi modem hanya dibaca (dan disalin ke ~/modem-backup sebelum modem
# dinyalakan pertama kali), tidak pernah ditulis. IMEI dan koordinat tidak
# ditampilkan: hasilnya aman dikirim ke orang lain.
set -u

R=${R:-} # akar lain untuk uji di komputer
H=$(awk -F: '$3==10000{print $6}' "$R/etc/passwd" 2>/dev/null); H=${H:-$HOME}
# pembaca GPS lewat QMI, dari port xiaomi-nitrogen di repo Cheip OS (GPL-3.0)
CL_URL=https://raw.githubusercontent.com/cheipstudio-cmyk/cheip-os/41e52278a6a44c67e54a0a2155ab263276c2b843/devices/xiaomi-nitrogen/pmaports/device-xiaomi-nitrogen/cheip-location
# folder milik root: yang dijalankan sebagai root tidak bisa ditukar app lain
T=$R/run/rolex-gps
CL=$T/cheip-location.py

gagal() { echo "GAGAL: $*" >&2; exit 1; }
judul() { printf '\n== %s\n' "$*"; }

modem_dir() {
	for r in "$R"/sys/class/remoteproc/*; do
		[ "$(cat "$r/name" 2>/dev/null)" = 4080000.remoteproc ] && { echo "$r"; return; }
	done
}
modem_state() { d=$(modem_dir); [ -n "$d" ] && cat "$d/state" 2>/dev/null || echo "tidak ada"; }

partisi() {
	[ -e "$R/dev/disk/by-partlabel/$1" ] && { echo "$R/dev/disk/by-partlabel/$1"; return; }
	for u in "$R"/sys/class/block/*/uevent; do
		grep -qx "PARTNAME=$1" "$u" 2>/dev/null && { echo "$R/dev/$(basename "$(dirname "$u")")"; return; }
	done
}

cadangkan() {
	B=$H/modem-backup
	mkdir -p "$B"; chmod 700 "$B"
	for p in modemst1 modemst2 fsg fsc; do
		[ -s "$B/$p.img" ] && continue
		dev=$(partisi "$p")
		[ -n "$dev" ] || { echo "partisi $p tidak ketemu, tidak dicadangkan"; continue; }
		dd if="$dev" of="$B/$p.img" bs=64k 2>/dev/null || return 1
	done
	chown -R 10000 "$B" 2>/dev/null
	echo "Cadangan partisi modem: $B ($(ls "$B" | wc -l) file)"
}

ambil_pembaca() {
	mkdir -p "$T" && chmod 700 "$T" || gagal "tidak bisa membuat $T"
	tulis_py
	[ -s "$CL" ] && return
	curl -fsSL --max-time 40 -o "$CL.baru" "$CL_URL" && mv "$CL.baru" "$CL" || gagal "tidak bisa mengunduh pembaca GPS, cek internet."
}

nyalakan() {
	[ "$(modem_state)" = running ] && return
	echo "Modem mati ($(modem_state)), dinyalakan..."
	cadangkan || gagal "cadangan partisi modem gagal, modem tidak dinyalakan."
	if command -v rmtfs >/dev/null; then
		# rmtfs melayani partisi modem dan menyalakan modemnya
		timeout 40 rc-service rmtfs restart 2>&1 | tail -n 3
	else
		echo "rmtfs belum terpasang. Kalau dipasang, yang berubah:"
		timeout 90 apk add --simulate rmtfs 2>&1 | tail -n 6
		return 1
	fi
	for _ in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15; do
		[ "$(modem_state)" = running ] && break
		sleep 2
	done
	d=$(modem_dir)
	if [ "$(modem_state)" = offline ] && [ -n "$d" ]; then
		echo start > "$d/state" 2>/dev/null
		sleep 8
	fi
	echo "Modem sekarang: $(modem_state)"
}

cek() {
	judul "HP"
	echo "$(uname -r), $(date '+%d %b %H:%M'), $(tr -d '\0' < "$R/proc/device-tree/model" 2>/dev/null)"
	zcat "$R/proc/config.gz" 2>/dev/null | grep -E '^CONFIG_(QRTR|QRTR_SMD|QCOM_Q6V5_MSS|QCOM_RMTFS_MEM|QCOM_BAM_DMUX|RPMSG_WWAN_CTRL|QCOM_MEMSHARE_QMI_SERVICE)=' | sed 's/^CONFIG_//' | tr '\n' ' '; echo
	echo "paket: $(apk info 2>/dev/null | grep -E '^(rmtfs|qrtr|tqftpserv|pd-mapper|libqmi|modemmanager|msm-modem|msm-firmware-loader|soc-qcom-modem|81voltd)' | tr '\n' ' ')"
	echo "layanan: $(rc-status -a 2>/dev/null | grep -E '^ *(rmtfs|tqftpserv|pd-mapper|modemmanager|msm-modem[a-z-]*|81voltd|msm-firmware-loader) ' | awk '{print $1"="$(NF-1)}' | tr '\n' ' ')"
	judul "Firmware modem"
	f=$(ls -d "$R"/lib/firmware/mba.mbn "$R"/lib/firmware/modem.mdt "$R"/lib/firmware/msm-firmware-loader/*/modem.mdt "$R"/lib/firmware/postmarketos/modem.mdt 2>/dev/null)
	echo "${f:-mba.mbn dan modem.mdt tidak ketemu di /lib/firmware}"
	judul "Modem"
	for r in "$R"/sys/class/remoteproc/*; do echo "$(cat "$r/name" 2>/dev/null) = $(cat "$r/state" 2>/dev/null)"; done
	nyalakan
	judul "Yang dijawab modem"
	if [ "$(modem_state)" = running ]; then
		ambil_pembaca
		python3 "$T/rolex-gps.py" tanya
	else
		echo "Modem tidak jalan, GPS belum bisa dicoba."
	fi
	ls "$R"/dev/wwan* 2>/dev/null | tr '\n' ' '; echo
	judul "Catatan kernel"
	dmesg 2>/dev/null | grep -i -E '4080000|mss|mba|modem|memshare|rmtfs|bam-dmux' | grep -v -i 'wcnss' | tail -n 22
	judul "Aurora (sekalian)"
	aurora
}

aurora() {
	L="-P $R/var/lib/waydroid/lxc -n waydroid"; beku=
	case "$(lxc-info $L -sH 2>/dev/null)" in
		RUNNING) ;;
		FROZEN) lxc-unfreeze $L 2>/dev/null; beku=1 ;;
		*) echo "Android tidak jalan, dilewati"; return ;;
	esac
	free -m | sed -n '2,3p'
	timeout 25 lxc-attach $L --clear-env -- /system/bin/logcat -d -v time -b events,main,system,crash 2>/dev/null |
		grep -E 'am_kill|am_proc_died|am_crash|am_anr|am_low_memory|lowmemorykiller.*[Kk]ill|FATAL EXCEPTION|wm_finish_activity|wm_task_removed' | tail -n 16
	[ -z "$beku" ] || lxc-freeze $L 2>/dev/null
}

tulis_py() {
	cat > "$T/rolex-gps.py" <<'PY'
import importlib.machinery, importlib.util, os, socket, struct, sys, time

sys.dont_write_bytecode = True
DI_SINI = os.path.dirname(os.path.abspath(__file__))
loader = importlib.machinery.SourceFileLoader("cheip_location", os.path.join(DI_SINI, "cheip-location.py"))
m = importlib.util.module_from_spec(importlib.util.spec_from_loader("cheip_location", loader))
loader.exec_module(m)


def daftar():
    """Semua layanan di QRTR: {node: [nomor]}"""
    out = {}
    with socket.socket(socket.AF_QIPCRTR, socket.SOCK_DGRAM) as s:
        s.settimeout(3)
        s.sendto(struct.pack("<IIIII", m.NEW_LOOKUP, 0, 0, 0, 0), (s.getsockname()[0], m.CTRL_PORT))
        while True:
            pkt = s.recv(64)
            if len(pkt) < 20:
                continue
            cmd, svc, _, node, port = struct.unpack_from("<IIIII", pkt)
            if cmd != m.NEW_SERVER:
                continue
            if not (svc or node or port):
                return out
            out.setdefault(node, set()).add(svc)


def radio(perbaiki):
    dms = m.Qmi(m.DMS)
    mode = m.num(dms.request(0x2D), 1, "B")
    print("Radio modem: %s" % m.MODES.get(mode, mode))
    # mati total: GPS ikut mati. Hemat daya = radio telepon mati, GPS boleh
    if perbaiki and mode not in (0, 1, 6, 7):
        dms.request(0x2E, m.tlv(1, b"\1"))
        print("Radio modem dipindah ke hemat daya supaya GPS boleh jalan")


def tanya():
    try:
        for node, svc in sorted(daftar().items()):
            print("node %d: %s" % (node, " ".join(str(x) for x in sorted(svc))))
    except OSError as e:
        print("QRTR: %s" % e)
    try:
        radio(False)
    except (m.Fail, OSError) as e:
        print("Radio modem: %s" % e)
    try:
        print("Layanan GPS: ada, kunci: %s" % m.LOCKS.get(m.engine_lock(m.Qmi(m.LOC)), "tidak diketahui"))
        print("KESIMPULAN: modem menjawab, lanjut tes satelit di luar rumah")
    except (m.Fail, OSError) as e:
        print("Layanan GPS: %s" % e)
        print("KESIMPULAN: modem hidup tapi layanan GPS tidak ada")


def tes(menit):
    try:
        radio(True)
    except (m.Fail, OSError) as e:
        print("Radio modem: %s" % e)
    loc = m.Qmi(m.LOC)
    ses = m.Session(loc, lambda t: print("  " + t, flush=True))
    sats, pos, jumlah, terbaik, terbanyak, xtra = [], None, {}, 0.0, 0, False
    mulai = cetak = time.monotonic()
    fix = None
    try:
        ses.start(True)
        while time.monotonic() - mulai < menit * 60:
            got = loc.indication(0.5)
            if got:
                msg, f = got
                jumlah[msg] = jumlah.get(msg, 0) + 1
                if msg == m.SV_INFO:
                    sats = [s for s in m.parse_sv(f) if s[2] > 0]
                    terbaik = max([terbaik] + [s[2] for s in sats])
                    terbanyak = max(terbanyak, len(sats))
                elif msg == m.POSITION:
                    pos = m.parse_position(f)
                    if m.good_fix(pos):
                        fix = time.monotonic() - mulai
                        break
                elif msg == m.WANT_TIME:
                    m.inject_time(loc, lambda t: None)
                elif msg == m.WANT_ORBITS and not (xtra or ses.predictions):
                    xtra = True
                    m.inject_orbits(loc, lambda t: print("  " + t, flush=True))
            if time.monotonic() - cetak >= 10:
                cetak = time.monotonic()
                print("%3d dtk | terdengar %d satelit | sinyal terkuat %.0f | dipakai %d | %s" % (
                    cetak - mulai, len(sats), max([0] + [s[2] for s in sats]), pos["used"] if pos else 0,
                    m.SESSION.get(pos["status"], pos["status"]) if pos else "belum ada laporan"), flush=True)
    except KeyboardInterrupt:
        pass
    except m.Fail as e:
        print("Berhenti: %s" % e)
    finally:
        ses.stop()
    print("\nLaporan: %d posisi, %d satelit, %d NMEA. Paling banyak %d satelit, sinyal terkuat %.0f dB-Hz" % (
        jumlah.get(m.POSITION, 0), jumlah.get(m.SV_INFO, 0), jumlah.get(m.NMEA, 0), terbanyak, terbaik))
    if fix is not None:
        f = os.path.join(sys.argv[3], "gps-posisi.txt")
        with open(os.open(f, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as o:
            o.write("%.6f, %.6f\n" % (pos["lat"], pos["lon"]))
        os.chown(f, 10000, 10000) if os.getuid() == 0 else None
        print("KESIMPULAN: GPS JALAN. Posisi dapat setelah %.0f dtk, akurasi sekitar %.0f m (koordinat di %s)" % (fix, pos["metres"], f))
    elif not jumlah:
        print("KESIMPULAN: modem tidak mengirim laporan GPS sama sekali")
    elif terbaik == 0:
        print("KESIMPULAN: GPS menyala tapi tidak mendengar satu satelit pun. Kalau ini di luar rumah, penerima GPS-nya mati")
    else:
        print("KESIMPULAN: penerima GPS hidup, tapi belum cukup untuk posisi. Coba lebih lama di tempat terbuka")


try:
    tanya() if sys.argv[1] == "tanya" else tes(float(sys.argv[2]))
except (m.Fail, OSError) as e:
    print("KESIMPULAN: %s" % e)
PY
}

[ "$(id -u)" = 0 ] || [ -n "$R" ] || gagal "jalankan dengan sudo."
case "${1:-cek}" in
	cek) cek ;;
	tes)
		nyalakan || exit 1
		[ "$(modem_state)" = running ] || gagal "modem tidak jalan ($(modem_state))."
		ambil_pembaca
		python3 "$T/rolex-gps.py" tes "${2:-5}" "$H"
		dmesg 2>/dev/null | grep -i -E 'memshare|4080000.*(fatal|crash|watchdog)' | tail -n 5
		;;
	*) echo "Pakai: sudo sh $0 [cek | tes [MENIT]]"; exit 2 ;;
esac
