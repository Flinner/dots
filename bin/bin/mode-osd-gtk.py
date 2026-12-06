#!/usr/bin/env python3
"""Centred on-screen popups: key mode, keyboard layout, volume, mic, brightness, media.

A small service: started once (by ~/bin/mode-osd, which preloads gtk4-layer-shell),
it keeps GTK loaded and listens on $XDG_RUNTIME_DIR/mode-osd.sock for one word per
connection, so a popup appears at once:

    hyprland | tuios | <submap>   key mode switch (Hyprland submaps)
    volume | mic                  read from wpctl and shown
    brightness                    read from brightnessctl and shown
    media                         the playing track, read from playerctl

The keyboard layout popup needs no message: the service follows Hyprland's event
socket (activelayout). It only maps and unmaps its layer surface; Hyprland animates
that (layer rule "mode-osd" + the layers* animations).
"""
import os
import re
import shutil
import socket
import subprocess

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Gtk4LayerShell", "1.0")
from gi.repository import GLib, Gtk, Gtk4LayerShell as LayerShell  # noqa: E402

RUNTIME = os.environ.get("XDG_RUNTIME_DIR", "/tmp")
SOCK = os.path.join(RUNTIME, "mode-osd.sock")
SHOW_MS = 700          # on screen, before Hyprland fades it out
SHOW_MEDIA_MS = 1800   # a track title takes longer to read
FLIP_DELAY_MS = 120    # a switch starts in the old position, then slides

# Catppuccin Mocha
BLUE, MAUVE, YELLOW, GREEN, RED, PEACH, TEAL = (
    "#89b4fa", "#cba6f7", "#f9e2af", "#a6e3a1", "#f38ba8", "#fab387", "#94e2d5")

MODES = {               # submap: (label, switch on?, accent)
    "hyprland": ("HYPRLAND", False, BLUE),
    "tuios":    ("TUIOS",    True,  MAUVE),
}
LAYOUTS = {             # xkb layout name prefix: (short label, accent)
    "English": ("EN", BLUE),
    "Arabic":  ("ع", GREEN),
}

CSS = """
window.mode-osd { background: transparent; }
.pill {
  background: alpha(#1e1e2e, 0.94);
  border: 2px solid @accent;
  border-radius: 22px;
  padding: 18px 30px;
}
.pill label { color: @accent; font-family: "FiraCode Nerd Font"; }
.pill label.icon { font-size: 30pt; min-width: 48px; }
.pill label.title { font-weight: 800; font-size: 22pt; letter-spacing: 3px; }
.pill label.sub { color: #a6adc8; font-size: 10pt; font-weight: 500; letter-spacing: 1px; }
.pill label.value { font-weight: 800; font-size: 16pt; min-width: 64px; }
switch { min-width: 64px; min-height: 30px; border-radius: 16px; background: #45475a; border: none; }
switch:checked { background: @accent; }
switch slider { min-width: 26px; min-height: 26px; border-radius: 14px; background: #cdd6f4; }
levelbar { min-width: 220px; }
levelbar trough { min-height: 10px; border-radius: 5px; background: #45475a; border: none; padding: 0; }
levelbar block { border-radius: 5px; border: none; }
levelbar block.filled { background: @accent; }
levelbar block.empty { background: transparent; }
"""


def run(*argv):
    """a command's stdout, or "" when it is missing or fails."""
    if not shutil.which(argv[0]):
        return ""
    try:
        return subprocess.run(argv, capture_output=True, text=True, timeout=1).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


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
        win.set_can_target(False)  # clicks go through
        self.timers = []
        self.kind = None
        self.switch = None
        self.accent = None
        self.level = None      # (icon, title, bar, value) of a level popup on screen

    def _style(self, accent):
        if accent != self.accent:              # restyling is the slow part: only on a colour change
            self.css.load_from_string(f"@define-color accent {accent};\n" + CSS)
            self.accent = accent

    def _rearm(self, show_ms=SHOW_MS):
        for t in self.timers:
            GLib.source_remove(t)

        def hide():
            self.win.set_visible(False)          # Hyprland fades it out
            self.timers = []
            return False
        self.timers = [GLib.timeout_add(show_ms, hide)]

    # ---- layout ----
    def _texts(self, title, sub):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, valign=Gtk.Align.CENTER)
        t = Gtk.Label(label=title, xalign=0, ellipsize=3, max_width_chars=28)
        t.add_css_class("title")
        box.append(t)
        if sub:
            s = Gtk.Label(label=sub, xalign=0, ellipsize=3, max_width_chars=40)
            s.add_css_class("sub")
            box.append(s)
        return box

    def _present(self, kind, accent, children, show_ms=SHOW_MS):
        self._style(accent)
        pill = Gtk.Box(spacing=22)
        pill.add_css_class("pill")
        for c in children:
            pill.append(c)
        self.win.set_child(pill)
        self.kind = kind
        self.level = None
        self.win.set_visible(True)
        self._rearm(show_ms)

    def switch_popup(self, kind, title, sub, on, accent):
        was_on = self.switch.get_active() if (self.win.get_visible() and self.kind == kind and self.switch) else not on
        self.switch = Gtk.Switch(active=was_on, can_target=False, valign=Gtk.Align.CENTER)
        self._present(kind, accent, [self.switch, self._texts(title, sub)])
        sw = self.switch
        self.timers.append(GLib.timeout_add(FLIP_DELAY_MS, lambda: (sw.set_active(on), False)[1]))

    def level_popup(self, kind, icon, title, frac, accent, muted=False):
        value = 0 if muted else min(max(frac, 0), 1)
        text = "muted" if muted else f"{round(frac * 100)}%"
        if self.level and self.kind == kind and self.win.get_visible():
            ic, _, bar, val = self.level        # already on screen: move the slider, nothing else
            self._style(accent)
            ic.set_label(icon)
            bar.set_value(value)
            val.set_label(text)
            self._rearm()
            return
        ic = Gtk.Label(label=icon)
        ic.add_css_class("icon")
        bar = Gtk.LevelBar(min_value=0, max_value=1, value=0 if muted else min(max(frac, 0), 1),
                           valign=Gtk.Align.CENTER)
        bar.remove_offset_value("low")
        bar.remove_offset_value("high")
        bar.remove_offset_value("full")
        val = Gtk.Label(label="muted" if muted else f"{round(frac * 100)}%", xalign=1)
        val.add_css_class("value")
        col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, valign=Gtk.Align.CENTER)
        col.append(self._texts(title, None))
        col.append(bar)
        self._present(kind, accent, [ic, col, val])
        self.level = (ic, title, bar, val)

    # ---- the popups ----
    def show(self, msg):
        msg = msg.strip().lower() or "hyprland"
        if msg == "reset":
            msg = "hyprland"
        if msg == "volume":
            return self.volume("@DEFAULT_AUDIO_SINK@", "VOLUME")
        if msg == "mic":
            return self.mic()
        if msg == "brightness":
            return self.brightness()
        if msg == "media":
            return GLib.timeout_add(350, self.media)   # let the player change track first
        label, on, accent = MODES.get(msg, (msg.upper(), True, YELLOW))
        self.switch_popup("mode", label, "super keys → " + ("tuios" if on else "hyprland"), on, accent)

    def volume(self, target, title):
        out = run("wpctl", "get-volume", target)           # "Volume: 0.37 [MUTED]"
        m = re.search(r"([\d.]+)", out)
        if not m:
            return
        muted = "MUTED" in out
        frac = float(m.group(1))
        icon = "󰝟" if muted else ("󰕿" if frac < 0.34 else "󰖀" if frac < 0.67 else "󰕾")
        self.level_popup("volume", icon, title, frac, PEACH if muted else TEAL, muted)

    def mic(self):
        out = run("wpctl", "get-volume", "@DEFAULT_AUDIO_SOURCE@")
        if not out:
            return
        live = "MUTED" not in out
        self.switch_popup("mic", "MIC " + ("ON" if live else "MUTED"),
                          "microphone is " + ("live" if live else "off"), live, GREEN if live else RED)

    def brightness(self):
        out = run("brightnessctl", "-m")                   # "dev,class,cur,37%,max"
        parts = out.split(",")
        if len(parts) < 4:
            return
        frac = int(parts[3].rstrip("%") or 0) / 100
        self.level_popup("brightness", "󰃠", "BRIGHTNESS", frac, YELLOW)

    def media(self):
        out = run("playerctl", "metadata", "--format", "{{status}}\t{{title}}\t{{artist}}")
        if out:
            status, title, artist = (out.split("\t") + ["", "", ""])[:3]
            icon = "󰏤" if status == "Paused" else "󰐊"
            ic = Gtk.Label(label=icon)
            ic.add_css_class("icon")
            self._present("media", MAUVE, [ic, self._texts(title or "Unknown", artist)], SHOW_MEDIA_MS)
        return False

    def layout(self, name):
        for prefix, (short, accent) in LAYOUTS.items():
            if name.startswith(prefix):
                break
        else:
            short, accent = name[:2].upper(), YELLOW
        ic = Gtk.Label(label="󰌌")
        ic.add_css_class("icon")
        self._present("layout", accent, [ic, self._texts(short, name)])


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


def follow_layout(osd):
    """Hyprland's event socket: a popup when the keyboard layout changes."""
    sig = os.environ.get("HYPRLAND_INSTANCE_SIGNATURE")
    if not sig:
        return
    path = os.path.join(RUNTIME, "hypr", sig, ".socket2.sock")
    state = {"last": None, "buf": b""}

    def connect():
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        try:
            s.connect(path)
        except OSError:
            GLib.timeout_add_seconds(5, lambda: (connect(), False)[1])
            return
        s.setblocking(False)

        def read(*_):
            try:
                chunk = s.recv(65536)
            except BlockingIOError:
                return True
            if not chunk:                       # Hyprland went away: try again later
                s.close()
                GLib.timeout_add_seconds(5, lambda: (connect(), False)[1])
                return False
            state["buf"] += chunk
            *lines, state["buf"] = state["buf"].split(b"\n")
            for line in lines:
                if line.startswith(b"activelayout>>"):
                    name = line.decode(errors="replace").split(",", 1)[-1]
                    # every keyboard reports the switch: show it once
                    if name != state["last"]:
                        state["last"] = name
                        osd.layout(name)
            return True
        GLib.io_add_watch(s.fileno(), GLib.IO_IN | GLib.IO_HUP, read)

    connect()


def main():
    app = Gtk.Application(application_id=None)

    def activate(app):
        app.hold()                               # keep running with no window shown
        osd = Osd(app)
        serve(osd)
        follow_layout(osd)

    app.connect("activate", activate)
    app.run([])


if __name__ == "__main__":
    main()
