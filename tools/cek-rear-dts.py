"""Kabel yang ditulis rolex-rear.py, dengan nomor bohongan, buat dicek dtc waktu build"""
import re
t = re.search(r"f'''(/dts-v1/;.*?)'''", open("/w/tools/rolex-rear.py").read(), re.S)[1]
S = "/soc@0"
print(eval("f'''" + t + "'''", dict(S=S, CCI=S + "/cci@1b0c000/i2c-bus@0", CAMSS=S + "/camss@1b34000", gcc="0x12", tlmm="0x34", front="", cell=lambda p: "0x56")))
