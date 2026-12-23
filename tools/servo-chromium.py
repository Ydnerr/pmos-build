"""Chromium di halaman yang sama dengan servo-banding.py: memori (PSS semua prosesnya) dan CPU"""
import base64, json, os, signal, subprocess, sys, time, urllib.request
import websocket
isi = open("/w/tools/servo-banding.py").read()
exec(isi[isi.index("def keluarga"):isi.index("def utas")])
UA = "Mozilla/5.0 (Linux; Android 16; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Mobile Safari/537.36"
foto, *alamat = sys.argv[1:]
HEMAT = ["--enable-low-end-device-mode", "--renderer-process-limit=1", "--disable-site-isolation-trials", "--in-process-gpu"]
for gaya, tambah in (("chromium", []), ("hemat", HEMAT)):
    for a in alamat:
        nama, url = a.split("=", 1)
        p = subprocess.Popen(["chromium", "--no-sandbox", "--ozone-platform=wayland", "--no-first-run", "--remote-debugging-port=9222", "--remote-allow-origins=*",
                              f"--user-agent={UA}", "--window-size=360,612", f"--user-data-dir=/tmp/chr-{gaya}-{nama}", *tambah, "about:blank"], start_new_session=True, stdout=open(f"{foto}/{gaya}-{nama}.log", "w"), stderr=subprocess.STDOUT)
        for _ in range(80):
            try: tab = [t for t in json.load(urllib.request.urlopen("http://127.0.0.1:9222/json")) if t["type"] == "page"][0]; break
            except Exception: time.sleep(0.5)
        else: print(gaya, nama, "tidak mau jalan", p.poll(), open(f"{foto}/{gaya}-{nama}.log").read()[-900:], flush=True); os.killpg(p.pid, signal.SIGKILL); continue
        w, n = websocket.create_connection(tab["webSocketDebuggerUrl"], timeout=60), [0]

        def cdp(m, **a):
            n[0] += 1; w.send(json.dumps({"id": n[0], "method": m, "params": a}))
            while True:
                j = json.loads(w.recv())
                if j.get("id") == n[0]: return j.get("result")
        cdp("Emulation.setDeviceMetricsOverride", width=360, height=612, deviceScaleFactor=2, mobile=True)
        cdp("Emulation.setTouchEmulationEnabled", enabled=True); time.sleep(4)
        kosong, kerja, mulai = memori(p.pid), cpu(p.pid), time.time()
        cdp("Page.enable"); cdp("Page.navigate", url=url); selesai, puncak = None, 0
        while time.time() - mulai < 100 and (selesai is None or time.time() - selesai < 8):
            siap = (cdp("Runtime.evaluate", expression="document.readyState + location.href") or {}).get("result", {}).get("value", "")
            if siap.startswith("complete") and "about:blank" not in siap: selesai = selesai or time.time()
            puncak = max(puncak, memori(p.pid)[1]); time.sleep(0.3)
        pss, milik = memori(p.pid); judul = cdp("Runtime.evaluate", expression="document.title")["result"].get("value", "")
        print(f"{gaya:8} {nama:8} {(selesai or 0) - mulai:5.1f} s  {pss:5} MB, miliknya {milik:4} MB (puncak {puncak}, kosong {kosong[1]}), CPU {cpu(p.pid) - kerja:4.1f} s, {len(keluarga(p.pid))} proses  {judul[:36]}", flush=True)
        open(f"{foto}/{gaya}-{nama}.png", "wb").write(base64.b64decode(cdp("Page.captureScreenshot", format="png")["data"]))
        os.killpg(p.pid, signal.SIGKILL); p.wait(); time.sleep(1)
