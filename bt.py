#!/usr/bin/env python3
# Cheip rolex: send files over Bluetooth (OBEX Object Push) through obexd.
# One process keeps the session: obexd drops a session as soon as the
# D-Bus client that created it goes away.
# Usage: cheip-btsend.py MAC FILE...   (exit 0 = every file sent)
import sys
import dbus
import dbus.mainloop.glib
from gi.repository import GLib

if len(sys.argv) < 3:
    print("usage: cheip-btsend.py MAC FILE...", file=sys.stderr)
    sys.exit(2)
mac, files = sys.argv[1], sys.argv[2:]

dbus.mainloop.glib.DBusGMainLoop(set_as_default=True)
bus = dbus.SessionBus()
client = dbus.Interface(bus.get_object("org.bluez.obex", "/org/bluez/obex"),
                        "org.bluez.obex.Client1")
loop = GLib.MainLoop()
state = {"status": None}


def changed(iface, props, invalidated, path=None):
    st = props.get("Status")
    if st is not None and path == state.get("transfer"):
        print("status %s: %s" % (path, st), flush=True)
        if st in ("complete", "error"):
            state["status"] = str(st)
            loop.quit()


bus.add_signal_receiver(changed, dbus_interface="org.freedesktop.DBus.Properties",
                        signal_name="PropertiesChanged", bus_name="org.bluez.obex",
                        path_keyword="path")

try:
    session = client.CreateSession(mac, {"Target": "opp"}, timeout=60)
except dbus.DBusException as e:
    print("CreateSession failed: %s" % e, flush=True)
    sys.exit(5)
print("session:", session, flush=True)
opp = dbus.Interface(bus.get_object("org.bluez.obex", session), "org.bluez.obex.ObjectPush1")

rc = 0
for f in files:
    try:
        transfer, props = opp.SendFile(f, timeout=60)
    except dbus.DBusException as e:
        print("SendFile %s failed: %s" % (f, e), flush=True)
        rc = 6
        break
    print("send %s -> %s" % (f, transfer), flush=True)
    state.update(transfer=str(transfer), status=None)
    if str(props.get("Status", "")) in ("complete", "error"):
        state["status"] = str(props["Status"])
    else:
        # 10 minutes per file at most (the other phone has to accept it)
        timer = GLib.timeout_add_seconds(600, loop.quit)
        loop.run()
        GLib.source_remove(timer) if state["status"] else None
    print("result %s: %s" % (f, state["status"] or "timeout"), flush=True)
    if state["status"] != "complete":
        rc = 7
        break

try:
    client.RemoveSession(session)
except dbus.DBusException:
    pass
sys.exit(rc)
