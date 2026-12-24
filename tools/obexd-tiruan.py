# obexd tiruan di session bus: nama, objek, dan sinyalnya sama dengan obexd 5.88 (doc/org.bluez.obex.*.rst)
import dbus, dbus.service, os
from dbus.mainloop.glib import DBusGMainLoop
from gi.repository import GLib
DBusGMainLoop(set_as_default=True)
bus = dbus.SessionBus(); name = dbus.service.BusName("org.bluez.obex", bus)
P = "org.freedesktop.DBus.Properties"
class Transfer(dbus.service.Object):
    @dbus.service.signal(P, signature="sa{sv}as")
    def PropertiesChanged(self, i, c, g): pass
    def say(self, **c): self.PropertiesChanged("org.bluez.obex.Transfer1", {k: (dbus.UInt64(v) if k == "Transferred" else v) for k, v in c.items()}, []); return False
class Session(dbus.service.Object):
    n = 0
    @dbus.service.method("org.bluez.obex.ObjectPush1", in_signature="s", out_signature="oa{sv}")
    def SendFile(self, f):
        path = f"/org/bluez/obex/client/session0/transfer{Session.n}"; Session.n += 1
        size = os.path.getsize(f); t = Transfer(bus, path); print("terima", f, size, flush=True)
        GLib.timeout_add(100, lambda: t.say(Status="active", Transferred=size // 4))
        GLib.timeout_add(200, lambda: t.say(Transferred=size // 2))
        GLib.timeout_add(300, lambda: t.say(Status="error" if "tolak" in f else "complete", Transferred=size))
        return dbus.ObjectPath(path), {"Status": "queued", "Name": os.path.basename(f), "Size": dbus.UInt64(size), "Filename": f}
ROOT = "/tmp/cache/obexd"
class Props(dbus.service.Object):
    def __init__(self, path, **p): super().__init__(bus, path); self.p = p
    @dbus.service.method(P, in_signature="s", out_signature="a{sv}")
    def GetAll(self, i): return self.p
class Coming(Props):
    @dbus.service.signal(P, signature="sa{sv}as")
    def PropertiesChanged(self, i, c, g): pass
    def say(self, **c): self.PropertiesChanged("org.bluez.obex.Transfer1", {k: (dbus.UInt64(v) if k == "Transferred" else v) for k, v in c.items()}, [])
# yang dikirim HP lain: sesi, alamat, nama, ukuran, hasil. Dua yang pertama satu sesi
ISI = [(1, "AA:BB:CC:DD:EE:FF", "dari vivo.jpg", 100000, "complete"), (1, "AA:BB:CC:DD:EE:FF", "kedua.txt", 40, "complete"),
       (2, "00:00:00:00:00:00", "asing.jpg", 500, "complete"), (3, "AA:BB:CC:DD:EE:FF", "putus.jpg", 90000, "error"),
       (4, "AA:BB:CC:DD:EE:FF", "../dari vivo.jpg", 70000, "complete")]
def kirim(agen, n=0, ada={}):
    if n == len(ISI): return print("HABIS", flush=True)
    s, mac, nama, besar, hasil = ISI[n]; base = f"/org/bluez/obex/server/session{s}"
    if s not in ada: ada[s] = (Props(base, Source="11:22:33:44:55:66", Destination=mac, Root=ROOT), Coming(base + "/transfer0"))
    t = ada[s][1]; t.p = {"Status": "queued", "Session": dbus.ObjectPath(base), "Name": nama, "Size": dbus.UInt64(besar), "Transferred": dbus.UInt64(0)}
    lanjut = lambda: (kirim(agen, n + 1), False)[1]
    def ya(r):
        print("dijawab", repr(str(r)), flush=True); os.makedirs(ROOT, exist_ok=True); f = os.path.join(ROOT, r); open(f, "wb").write(b"x" * besar)
        t.say(Status="active")
        for i in range(1, 40): GLib.timeout_add(10 * i, lambda i=i: (t.say(Transferred=besar * i // 40), False)[1])
        def akhir():
            if hasil == "error": os.remove(f)
            t.say(Status=hasil); return False
        GLib.timeout_add(450, akhir); GLib.timeout_add(700, lanjut)
    def tidak(e): print("ditolak", e.get_dbus_name(), flush=True); GLib.timeout_add(100, lanjut)
    bus.call_async(agen[0], agen[1], "org.bluez.obex.Agent1", "AuthorizePush", "o", [dbus.ObjectPath(base + "/transfer0")], ya, tidak, timeout=60)
class Root(dbus.service.Object):
    n = -1
    @dbus.service.method("org.bluez.obex.AgentManager1", in_signature="o", sender_keyword="dari")
    def RegisterAgent(self, path, dari=None): print("agen", path, flush=True); GLib.timeout_add(200, lambda: (kirim((dari, path)), False)[1])
    @dbus.service.method("org.bluez.obex.Client1", in_signature="sa{sv}", out_signature="o")
    def CreateSession(self, mac, args):
        print("sesi", mac, dict(args), flush=True)
        if mac.startswith("00"): raise dbus.DBusException("Unable to find service record", name="org.bluez.obex.Error.Failed")
        Root.n += 1; path = f"/org/bluez/obex/client/session{Root.n}"; self.s = Session(bus, path); return dbus.ObjectPath(path)
Root(bus, "/org/bluez/obex"); GLib.MainLoop().run()
