"""Halaman digeser dengan jari tiruan, dan mesinnya menghitung frame-nya sendiri.

    python3 servo-geser.py MESIN FOLDER_FOTO

Untuk membandingkan setelan pada halaman yang sama. Di sini CPU yang menggambar, jadi lamanya tidak
sama dengan di HP, tapi yang lebih hemat di sini juga lebih hemat di sana.
"""
import json
import os
import queue
import signal
import socket
import subprocess
import sys
import threading
import time

MESIN, FOTO = sys.argv[1:3]
SOCK = os.path.join(os.environ["XDG_RUNTIME_DIR"], "cheip-web.sock")
HALAMAN = "https://id.m.wikipedia.org/wiki/Indonesia"
SETELAN = {
    "sekarang": {},
    "memori dilepas seketika": {"_RJEM_MALLOC_CONF": "dirty_decay_ms:0"},
    "memori dilepas setelah 5 detik": {"_RJEM_MALLOC_CONF": "dirty_decay_ms:5000,muzzy_decay_ms:5000"},
}


def coba(nama, tambahan):
    log = open(f"{FOTO}/geser.log", "a")
    env = {**os.environ, "HOME": "/tmp/rumah-geser", "CHEIP_SERVO_TEST": "1", **tambahan}
    p = subprocess.Popen([MESIN, HALAMAN], start_new_session=True, stdout=log, stderr=log, env=env)
    try:
        s, batas = None, time.time() + 40
        while s is None:
            try:
                s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                s.connect(SOCK)
            except OSError:
                s = None
                if time.time() > batas:
                    return print(f"{nama}: tidak bisa dihubungi", flush=True)
                time.sleep(0.2)
        pesan = queue.Queue()

        def baca():
            # terus dibaca, seperti oleh shell: mesinnya menutup sambungan yang tidak dibaca
            try:
                for b in s.makefile("rb"):
                    pesan.put(json.loads(b))
            except (OSError, ValueError):
                pass

        threading.Thread(target=baca, daemon=True).start()

        def tunggu(syarat, lama):
            batas = time.time() + lama
            while time.time() < batas:
                try:
                    m = pesan.get(timeout=max(batas - time.time(), 0.01))
                except queue.Empty:
                    break
                if syarat(m):
                    return m
            return {}

        def kirim(m):
            s.sendall((json.dumps(m) + "\n").encode())

        def jari(apa, x, y):
            kirim({"finger": [apa, x, y, 0]})

        tunggu(lambda m: "state" in m and m["state"]["title"] and not m["state"]["loading"], 60)
        time.sleep(4)
        kirim({"frames": 1})
        tunggu(lambda m: "frames" in m, 5)
        for arah in (-1, -1, -1, 1, -1, -1):
            y = 480 if arah < 0 else 120
            jari("down", 180, y)
            for _ in range(20):
                time.sleep(1 / 60)
                y += arah * 18
                jari("move", 180, y)
            jari("up", 180, y)
            time.sleep(1.2)
        kirim({"frames": 1})
        f = tunggu(lambda m: "frames" in m, 5).get("frames")
        milik = sum(int(b.split()[1]) for b in open(f"/proc/{p.pid}/smaps_rollup") if b.startswith(("Pss_Anon", "Pss_Shmem"))) // 1024
        time.sleep(3)
        nanti = sum(int(b.split()[1]) for b in open(f"/proc/{p.pid}/smaps_rollup") if b.startswith(("Pss_Anon", "Pss_Shmem"))) // 1024
        print(f"{nama:32} {json.dumps(f)}  miliknya {milik} MB, 3 detik kemudian {nanti} MB", flush=True)
    finally:
        os.killpg(p.pid, signal.SIGKILL)
        p.wait()


for putaran in range(2):
    for nama, tambahan in SETELAN.items():
        coba(nama, tambahan)
