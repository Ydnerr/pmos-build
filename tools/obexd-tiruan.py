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
class Root(dbus.service.Object):
    n = -1
    @dbus.service.method("org.bluez.obex.Client1", in_signature="sa{sv}", out_signature="o")
    def CreateSession(self, mac, args):
        print("sesi", mac, dict(args), flush=True)
        if mac.startswith("00"): raise dbus.DBusException("Unable to find service record", name="org.bluez.obex.Error.Failed")
        Root.n += 1; path = f"/org/bluez/obex/client/session{Root.n}"; self.s = Session(bus, path); return dbus.ObjectPath(path)
Root(bus, "/org/bluez/obex"); GLib.MainLoop().run()
