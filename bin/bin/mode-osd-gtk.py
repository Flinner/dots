#!/usr/bin/env python3
"""Centred on-screen popup for a key-mode change: a toggle switch that slides.

A small service: started once (by ~/bin/mode-osd, which preloads gtk4-layer-shell),
it keeps GTK loaded and listens on $XDG_RUNTIME_DIR/mode-osd.sock for a mode name per
connection, so a popup appears at once. It only maps and unmaps its layer surface:
Hyprland animates that (layer rule "mode-osd" + the layers* animations), at full
frame rate.  Usage: mode-osd-gtk.py   (then: printf tuios | ncat -U --send-only SOCK)
"""
import os
import socket

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Gtk4LayerShell", "1.0")
from gi.repository import GLib, Gtk, Gtk4LayerShell as LayerShell  # noqa: E402

SOCK = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "mode-osd.sock")
SHOW_MS = 700          # on screen, before Hyprland fades it out
FLIP_DELAY_MS = 120    # the switch starts in the old position, then slides

MODES = {               # name: (label, switch on?, accent)
    "hyprland": ("HYPRLAND", False, "#89b4fa"),
    "tuios":    ("TUIOS",    True,  "#cba6f7"),
}

CSS = """
window.mode-osd { background: transparent; }
.pill {
  background: alpha(#1e1e2e, 0.94);
  border: 2px solid @accent;
  border-radius: 22px;
  padding: 18px 30px;
}
.pill label {
  color: @accent;
  font-family: "FiraCode Nerd Font";
  font-weight: 800;
  font-size: 22pt;
  letter-spacing: 3px;
}
.pill label.sub { color: #a6adc8; font-size: 10pt; font-weight: 500; letter-spacing: 1px; }
switch { min-width: 64px; min-height: 30px; border-radius: 16px; background: #45475a; border: none; }
switch:checked { background: @accent; }
switch slider { min-width: 26px; min-height: 26px; border-radius: 14px; background: #cdd6f4; }
"""


class Osd:
    def __init__(self, app):
        self.css = Gtk.CssProvider()
        Gtk.StyleContext.add_provider_for_display(
            Gtk.Widget.get_display(Gtk.Label()), self.css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        self.win = win = Gtk.Window(application=app)
        win.add_css_class("mode-osd")
        LayerShell.init_for_window(win)
        LayerShell.set_layer(win, LayerShell.Layer.OVERLAY)
        LayerShell.set_namespace(win, "mode-osd")
        LayerShell.set_keyboard_mode(win, LayerShell.KeyboardMode.NONE)
        LayerShell.set_exclusive_zone(win, -1)
        # no anchors: the compositor centres the surface

        self.switch = Gtk.Switch(can_target=False, valign=Gtk.Align.CENTER)
        self.name = Gtk.Label(xalign=0)
        self.hint = Gtk.Label(xalign=0)
        self.hint.add_css_class("sub")
        text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, valign=Gtk.Align.CENTER)
        text.append(self.name)
        text.append(self.hint)
        pill = Gtk.Box(spacing=22)
        pill.add_css_class("pill")
        pill.append(self.switch)
        pill.append(text)
        win.set_child(pill)
        win.set_can_target(False)  # clicks go through
        self.timers = []

    def show(self, mode):
        mode = mode.strip().lower() or "hyprland"
        if mode == "reset":
            mode = "hyprland"
        label, on, accent = MODES.get(mode, (mode.upper(), True, "#f9e2af"))
        for t in self.timers:
            GLib.source_remove(t)
        self.timers = []

        self.css.load_from_string(f"@define-color accent {accent};\n" + CSS)
        self.name.set_label(label)
        self.hint.set_label("super keys → " + ("tuios" if on else "hyprland"))
        if not self.win.get_visible():
            self.switch.set_active(not on)       # appear in the old position ...
        self.win.set_visible(True)

        def flip():
            self.switch.set_active(on)           # ... then slide
            return False

        def hide():
            self.win.set_visible(False)          # Hyprland fades it out
            self.timers = []
            return False

        self.timers = [GLib.timeout_add(FLIP_DELAY_MS, flip), GLib.timeout_add(SHOW_MS, hide)]


def serve(osd):
    try:
        os.unlink(SOCK)
    except FileNotFoundError:
        pass
    srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    srv.bind(SOCK)
    os.chmod(SOCK, 0o600)
    srv.listen(8)
    srv.setblocking(False)

    def accept(*_):
        try:
            conn, _ = srv.accept()
        except BlockingIOError:
            return True
        conn.settimeout(0.5)
        data = b""
        try:
            while chunk := conn.recv(256):
                data += chunk
                if len(data) > 1024:
                    break
        except OSError:
            pass
        finally:
            conn.close()
        osd.show(data.decode(errors="replace"))
        return True

    GLib.io_add_watch(srv.fileno(), GLib.IO_IN, accept)


def main():
    app = Gtk.Application(application_id=None)

    def activate(app):
        app.hold()                               # keep running with no window shown
        serve(Osd(app))

    app.connect("activate", activate)
    app.run([])


if __name__ == "__main__":
    main()
