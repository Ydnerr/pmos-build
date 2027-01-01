#!/usr/bin/env python3
"""Kamera belakang rolex (OV13850, motor fokus DW9714) tanpa ganti kernel dan tanpa nyentuh /boot.

sudo python3 rolex-rear.py        di folder yang isinya config dan modulnya: kepasang tiap HP nyala
sudo python3 rolex-rear.py copot  balik kayak semula"""
import glob, gzip, os, shutil, subprocess, sys, time

D, TAHAN, LAYANAN, COBA = "/usr/local/lib/rolex-rear", "/etc/modprobe.d/rolex-rear.conf", "/etc/init.d/rolex-rear", "/var/lib/cheip/rolex-rear-try"
MODUL = ["v4l2-cci", "dw9714", "ov13850"]
run = lambda *a: subprocess.run(a, capture_output=True, text=True)
mau = sys.argv[1] if len(sys.argv) > 1 else "pasang"
if mau == "copot":
    run("rc-update", "del", "rolex-rear", "default")
    for f in (TAHAN, LAYANAN, COBA):
        if os.path.exists(f): os.remove(f)
    sys.exit("Udah dicopot, restart HP-nya")
os.chdir(D if mau == "muat" else ".")
if gzip.open("/proc/config.gz").read() != open("config", "rb").read():
    sys.exit("Kernelnya beda dari yang gw build, jadi berhenti. Kirim ini: " + " ".join(os.uname()))
if mau == "pasang":
    os.makedirs(D, exist_ok=True)
    for f in ["config", "rolex-overlay.ko", "rolex-rear.py"] + [m + ".ko" for m in MODUL]: shutil.copy(f, D)
    # driver kamera aslinya nunggu: dia mesti dimuat sesudah sensor belakangnya ada, dan nggak bisa dilepas waktu jalan
    open(TAHAN, "w").write("blacklist qcom_camss\n")
    # kalau HP-nya macet waktu ini jalan, COBA ketinggalan dan nyala berikutnya dilewatin
    open(LAYANAN, "w").write(f'''#!/sbin/openrc-run
description="Kamera belakang rolex"
depend() {{ need localmount; after udev-settle; before cheip-shell; }}
start() {{
	ebegin "Kamera belakang rolex"
	if [ ! -e {COBA} ]; then
		touch {COBA}; sync
		python3 {D}/rolex-rear.py muat > /var/log/rolex-rear.log 2>&1
		rm -f {COBA}
	fi
	modprobe qcom_camss
	eend 0
}}
''')
    os.chmod(LAYANAN, 0o755)
    if os.path.exists(COBA): os.remove(COBA)
    sys.exit(run("rc-update", "add", "rolex-rear", "default").stdout.strip() + "\nKepasang. Restart HP-nya")
T, S = "/proc/device-tree", "/soc@0"
CCI, CAMSS = S + "/cci@1b0c000/i2c-bus@0", S + "/camss@1b34000"
cell = lambda p: "0x" + open(T + p, "rb").read()[:4].hex()
front = CCI + "/camera-sensor@36/"
tlmm, gcc = cell(S + "/pinctrl@1000000/phandle"), cell(S + "/clock-controller@1800000/phandle")
open("rear.dts", "w").write(f'''/dts-v1/;
/plugin/;
/ {{
	fragment@0 {{ target-path = "{S}/pinctrl@1000000"; __overlay__ {{
		rear: cam-sensor-rear-default-state {{ pins = "gpio35", "gpio36"; function = "gpio"; drive-strength = <2>; bias-disable; }};
		mclk0: cam-sensor-mclk0-state {{ pins = "gpio26"; function = "cam_mclk"; drive-strength = <2>; bias-disable; }};
	}}; }};
	fragment@1 {{ target-path = "{CAMSS}/ports"; __overlay__ {{
		port@0 {{ reg = <0>; phy: endpoint {{ clock-lanes = <7>; data-lanes = <0 1>; remote-endpoint = <&cam>; }}; }};
	}}; }};
	fragment@2 {{ target-path = "{CCI}"; __overlay__ {{
		/* listriknya dari l17, yang udah selalu nyala buat meteran baterai */
		lens: camera-lens@c {{ compatible = "dongwoon,dw9714"; reg = <0x0c>; }};
		camera-sensor@10 {{
			compatible = "ovti,ov13850";
			reg = <0x10>;
			clocks = <{gcc} 82>;
			assigned-clocks = <{gcc} 151>;
			assigned-clock-rates = <24000000>;
			pinctrl-0 = <&rear>, <&mclk0>;
			pinctrl-names = "default";
			reset-gpios = <{tlmm} 35 1>;
			powerdown-gpios = <{tlmm} 36 1>;
			avdd-supply = <{cell(front + "avdd-supply")}>;
			dovdd-supply = <{cell(front + "dovdd-supply")}>;
			dvdd-supply = <{cell(front + "dvdd-supply")}>;
			lens-focus = <&lens>;
			orientation = <1>;
			rotation = <90>;
			port {{ cam: endpoint {{ data-lanes = <0 1>; link-frequencies = /bits/ 64 <300000000>; remote-endpoint = <&phy>; }}; }};
		}};
	}}; }};
}};
''')
r = run("dtc", "-q", "-I", "dts", "-O", "dtb", "-o", "rear.dtbo", "rear.dts")
if r.returncode:
    sys.exit("dtc: " + r.stderr)
open("/dev/kmsg", "w").write("rolex-rear: mulai\n")
for a in (["modprobe", "-a", "v4l2-async", "v4l2-fwnode", "videodev"], *(["insmod", m + ".ko"] for m in MODUL),
          ["insmod", "rolex-overlay.ko", f"file={D}/rear.dtbo"], ["modprobe", "qcom_camss"]):
    r = run(*a)
    print("ok   " if r.returncode == 0 else "GAGAL", " ".join(a), r.stderr.strip())
# shell-nya nyari kamera sekali, waktu mulai: tunggu sampai semuanya ada
nama = lambda: {open(f).read().split()[0] for f in glob.glob("/sys/class/video4linux/v4l-subdev*/name")}
for _ in range(20):
    if {"ov5675", "ov13850", "dw9714"} <= nama(): break
    time.sleep(0.25)
print("ada:", *sorted(n for n in nama() if n[:2] in ("ov", "dw")))
print("\n".join(l[:160] for l in run("dmesg").stdout.rpartition("rolex-rear: mulai")[2].splitlines()[:45]))
