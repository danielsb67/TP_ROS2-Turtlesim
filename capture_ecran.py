#!/usr/bin/env python3
"""Capture l'écran entier (Wayland, via le portail xdg-desktop-portal) et la range dans figures_rapport/<nom>.png"""
import os, shutil, sys, urllib.parse
from gi.repository import Gio, GLib

nom = sys.argv[1]
dossier = os.path.expanduser('~/ros2_ws/figures_rapport')
os.makedirs(dossier, exist_ok=True)

bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
loop = GLib.MainLoop()
res = {}
token = 'cap' + str(os.getpid())
sender = bus.get_unique_name()[1:].replace('.', '_')
req = f'/org/freedesktop/portal/desktop/request/{sender}/{token}'
bus.signal_subscribe(None, 'org.freedesktop.portal.Request', 'Response', req, None,
                     Gio.DBusSignalFlags.NONE, lambda *a: (res.update(r=a[5].unpack()), loop.quit()), None)
bus.call_sync('org.freedesktop.portal.Desktop', '/org/freedesktop/portal/desktop',
              'org.freedesktop.portal.Screenshot', 'Screenshot',
              GLib.Variant('(sa{sv})', ('', {'handle_token': GLib.Variant('s', token),
                                              'interactive': GLib.Variant('b', False)})),
              None, Gio.DBusCallFlags.NONE, 5000, None)
GLib.timeout_add_seconds(20, loop.quit)
loop.run()

code, data = res.get('r', (1, {}))
if code != 0 or 'uri' not in data:
    sys.exit('capture échouée')
src = urllib.parse.unquote(data['uri'][len('file://'):])
shutil.move(src, os.path.join(dossier, nom + '.png'))
print('capture :', os.path.join(dossier, nom + '.png'))
