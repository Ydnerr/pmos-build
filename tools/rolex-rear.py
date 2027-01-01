#!/usr/bin/env python3
"""Kamera belakang rolex (OV13850), dicoba tanpa ganti kernel dan tanpa nyentuh /boot: hilang lagi waktu restart.

sudo python3 rolex-rear.py, di folder yang isinya config, v4l2-cci.ko, ov13850.ko, rolex-overlay.ko"""
import gzip, os, subprocess, sys, time

TAHAN = "/etc/modprobe.d/rolex-rear.conf"

run = lambda *a: subprocess.run(a, capture_output=True, text=True)
if gzip.open("/proc/config.gz").read() != open("config", "rb").read():
    sys.exit("Kernelnya beda dari yang gw build, jadi berhenti. Kirim ini: " + " ".join(os.uname()))
# kernelnya macet kalau driver kamera dilepas waktu jalan: sekali nyala ulang dia ditahan dulu, habis itu balik normal
if os.path.exists("/sys/module/qcom_camss"):
    open(TAHAN, "w").write("blacklist qcom_camss\n")
    sys.exit("LANGKAH 1 beres. Restart HP-nya, terus jalanin perintah yang sama sekali lagi")
if os.path.exists(TAHAN): os.remove(TAHAN)
T, S = "/proc/device-tree", "/soc@0"
CCI, CAMSS = S + "/cci@1b0c000/i2c-bus@0", S + "/camss@1b34000"
cell = lambda p: "0x" + open(T + p, "rb").read()[:4].hex()
front = CCI + "/camera-sensor@36/"
tlmm, gcc = cell(S + "/pinctrl@1000000/phandle"), cell(S + "/clock-controller@1800000/phandle")
if os.path.exists(T + CCI + "/camera-sensor@10"):
    sys.exit("Kameranya udah kepasang, restart dulu kalau mau ngulang")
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
for a in (["modprobe", "-a", "v4l2-async", "v4l2-fwnode", "videodev"], ["insmod", "v4l2-cci.ko"], ["insmod", "ov13850.ko"],
          ["insmod", "rolex-overlay.ko", "file=" + os.path.abspath("rear.dtbo")], ["modprobe", "qcom_camss"]):
    r = run(*a)
    print("ok   " if r.returncode == 0 else "GAGAL", " ".join(a), r.stderr.strip())
time.sleep(3)
for d in sorted(os.listdir("/sys/class/video4linux")):
    n = open(f"/sys/class/video4linux/{d}/name").read().strip()
    if d.startswith("v4l-subdev") and "ov" in n: print(d, n)
print("media:", " ".join(x for x in os.listdir("/dev") if x.startswith("media")))
print("\n".join(l[:160] for l in run("dmesg").stdout.rpartition("rolex-rear: mulai")[2].splitlines()[:45]))
