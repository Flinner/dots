#!/usr/bin/env python3
"""A dashboard column beside the swaync notification panel: date, prayer times, weather.

It follows `swaync-client -s` and shows itself while the panel is open, anchored just
to the left of it. Prayer times come from the month cache kept by ~/bin/prayer-times
(~/.local/share/prayers.json); weather from wttr.in's JSON (located by IP, as
`weather` in .zshrc), fetched in the background every 30 minutes.

Run through ~/bin/hub, which preloads gtk4-layer-shell.
"""
import datetime as dt
import json
import math
import os
import subprocess
import threading
import urllib.request

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Gtk4LayerShell", "1.0")
from gi.repository import GLib, Gtk, Gtk4LayerShell as LayerShell  # noqa: E402

HOME = os.path.expanduser("~")
PRAYERS = os.path.join(HOME, ".local/share/prayers.json")
SWAYNC_CONFIG = os.path.join(HOME, ".config/swaync/config.json")
WEATHER_EVERY_S = 30 * 60
RECENT = dt.timedelta(minutes=25)   # a prayer counts as "now" for this long after it starts
NAMES = ("Fajr", "Dhuhr", "Asr", "Maghrib", "Isha")
P_ICONS = {"Fajr": "󰖜", "Dhuhr": "󰖙", "Asr": "󰖨", "Maghrib": "󰖛", "Isha": "󰖔"}

# Catppuccin Mocha
C = dict(base="#1e1e2e", mantle="#181825", crust="#11111b", surface0="#313244",
         surface1="#45475a", surface2="#585b70", overlay0="#6c7086", subtext0="#a6adc8",
         text="#cdd6f4", mauve="#cba6f7", blue="#89b4fa", sapphire="#74c7ec", teal="#94e2d5",
         green="#a6e3a1", yellow="#f9e2af", peach="#fab387", red="#f38ba8", pink="#f5c2e7")

CSS = """
window.hub { background: transparent; }
.col { padding: 0; }
.card {
  background: alpha(#11111b, 0.9);
  border: 1px solid #45475a;
  border-radius: 20px;
  padding: 16px 18px;
  box-shadow: 0 12px 40px rgba(0, 0, 0, 0.55);
}
.card label { color: #cdd6f4; font-family: "FiraCode Nerd Font"; }
.kicker { color: #6c7086; font-size: 10pt; font-weight: 700; letter-spacing: 2px; }
.big-day { color: #cba6f7; font-size: 26pt; font-weight: 800; }
.sub { color: #a6adc8; font-size: 10.5pt; }
.hijri { color: #a6e3a1; font-size: 10.5pt; font-weight: 600; }

.wx-icon { font-size: 44pt; }
.wx-temp { font-size: 34pt; font-weight: 800; color: #cdd6f4; }
.wx-cond { color: #a6adc8; font-size: 11pt; }
.chip {
  background: #313244; border-radius: 99px; padding: 4px 12px;
  color: #cdd6f4; font-size: 10pt;
}
.hour { background: alpha(#313244, 0.6); border-radius: 14px; padding: 8px 6px; min-width: 52px; }
.hour .h-time { color: #6c7086; font-size: 9pt; }
.hour .h-icon { font-size: 16pt; }
.hour .h-temp { color: #cdd6f4; font-weight: 700; font-size: 10pt; }

.ring-big { color: #cdd6f4; font-size: 17pt; font-weight: 800; }
.ring-small { color: #a6adc8; font-size: 9.5pt; }
.p-name { font-size: 9pt; color: #6c7086; }
.p-time { font-size: 10pt; color: #a6adc8; font-weight: 600; }
.p-icon { font-size: 15pt; color: #585b70; }
.past .p-icon { color: #6c7086; }
.past .p-name, .past .p-time { color: #585b70; }
.next .p-icon { color: #f9e2af; }
.next .p-name { color: #f9e2af; font-weight: 800; }
.next .p-time { color: #cdd6f4; font-weight: 800; }
.now .p-icon { color: #a6e3a1; }
.now .p-name { color: #a6e3a1; font-weight: 800; }
.now .p-time { color: #cdd6f4; font-weight: 800; }
.badge { background: alpha(#a6e3a1, 0.18); color: #a6e3a1; border-radius: 99px; padding: 2px 10px;
         font-size: 9pt; font-weight: 800; letter-spacing: 1px; }
.big-day.now-name { color: #a6e3a1; }

.keys { padding: 12px 16px; }
.key { background: #313244; color: #cba6f7; border-radius: 7px; padding: 1px 8px;
       font-size: 9.5pt; font-weight: 800; border-bottom: 2px solid #45475a; }
.key-what { color: #a6adc8; font-size: 9.5pt; }

calendar { background: transparent; border: none; color: #cdd6f4; font-family: "FiraCode Nerd Font"; }
calendar > header { color: #89b4fa; font-weight: 700; }
calendar > header > button { color: #a6adc8; background: transparent; border: none; }
calendar > grid > label.day-name { color: #6c7086; font-size: 9pt; }
calendar > grid > label.day-number { padding: 4px; border-radius: 99px; }
calendar > grid > label.today { background: #cba6f7; color: #11111b; font-weight: 800; }
calendar > grid > label.other-month { color: #45475a; }
"""

# wttr.in weather codes (WWO) -> (Nerd Font icon day, night, colour)
WX = {
    113: ("󰖙", "󰖔", "yellow"), 116: ("󰖕", "󰼱", "yellow"), 119: ("󰖐", "󰖐", "subtext0"),
    122: ("󰖐", "󰖐", "overlay0"), 143: ("󰖑", "󰖑", "subtext0"), 248: ("󰖑", "󰖑", "subtext0"),
    260: ("󰖑", "󰖑", "subtext0"), 176: ("󰼳", "󰼳", "sapphire"), 263: ("󰖗", "󰖗", "sapphire"),
    266: ("󰖗", "󰖗", "sapphire"), 293: ("󰖗", "󰖗", "sapphire"), 296: ("󰖗", "󰖗", "sapphire"),
    299: ("󰖖", "󰖖", "blue"), 302: ("󰖖", "󰖖", "blue"), 305: ("󰖖", "󰖖", "blue"),
    308: ("󰖖", "󰖖", "blue"), 353: ("󰼳", "󰼳", "sapphire"), 356: ("󰖖", "󰖖", "blue"),
    359: ("󰖖", "󰖖", "blue"), 200: ("󰖓", "󰖓", "mauve"), 386: ("󰙾", "󰙾", "mauve"),
    389: ("󰙾", "󰙾", "mauve"), 179: ("󰖘", "󰖘", "text"), 227: ("󰼶", "󰼶", "text"),
    230: ("󰼶", "󰼶", "text"),
}


def wx_icon(code, night=False):
    day_i, night_i, col = WX.get(int(code), ("󰖐", "󰖐", "subtext0"))
    return (night_i if night else day_i), C[col]


def label(text="", *classes, xalign=None, **kw):
    lb = Gtk.Label(label=text, **kw)
    for c in classes:
        lb.add_css_class(c)
    if xalign is not None:
        lb.set_xalign(xalign)
    return lb


def box(vertical=False, spacing=0, *classes, **kw):
    b = Gtk.Box(orientation=Gtk.Orientation.VERTICAL if vertical else Gtk.Orientation.HORIZONTAL,
                spacing=spacing, **kw)
    for c in classes:
        b.add_css_class(c)
    return b


def rgba(hexcol, a=1.0):
    h = hexcol.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)) + (a,)


# ---------------- data ----------------
def prayer_day(now):
    try:
        data = json.load(open(PRAYERS))["data"]
    except (OSError, ValueError, KeyError):
        return None
    for d in data:
        if d["date"]["gregorian"]["date"] == now.strftime("%d-%m-%Y"):
            return d
    return None


def prayer_state(now):
    """(times, previous name/time, next name/time, hijri text) or None."""
    day = prayer_day(now)
    if not day:
        return None
    times = {n: dt.datetime.combine(now.date(), dt.time.fromisoformat(day["timings"][n].split()[0]))
             for n in NAMES}
    upcoming = [n for n in NAMES if times[n] > now]
    if upcoming:
        nxt, nxt_t = upcoming[0], times[upcoming[0]]
        i = NAMES.index(nxt)
        prev, prev_t = (NAMES[i - 1], times[NAMES[i - 1]]) if i else ("Isha", times["Isha"] - dt.timedelta(days=1))
    else:
        nxt, nxt_t = "Fajr", times["Fajr"] + dt.timedelta(days=1)
        prev, prev_t = "Isha", times["Isha"]
    h = day["date"].get("hijri", {})
    hijri = f'{h.get("day", "")} {h.get("month", {}).get("en", "")} {h.get("year", "")} AH'.strip()
    return times, (prev, prev_t), (nxt, nxt_t), hijri


def fetch_weather():
    req = urllib.request.Request("https://wttr.in/?format=j1", headers={"User-Agent": "curl"})
    return json.loads(urllib.request.urlopen(req, timeout=10).read().decode())


# ---------------- widgets ----------------
class Ring(Gtk.DrawingArea):
    """a countdown ring: the arc is the part of the wait that has passed."""

    def __init__(self, size=104):
        super().__init__()
        self.set_content_width(size)
        self.set_content_height(size)
        self.frac = 0.0
        self.colors = ("yellow", "peach")
        self.set_draw_func(self.draw)

    def draw(self, _area, cr, w, h):
        r = min(w, h) / 2 - 7
        cx, cy = w / 2, h / 2
        cr.set_line_width(9)
        cr.set_source_rgba(*rgba(C["surface0"]))
        cr.arc(cx, cy, r, 0, 2 * math.pi)
        cr.stroke()
        if self.frac > 0:
            import cairo
            g = cairo.LinearGradient(0, 0, w, h)
            g.add_color_stop_rgba(0, *rgba(C[self.colors[0]]))
            g.add_color_stop_rgba(1, *rgba(C[self.colors[1]]))
            cr.set_source(g)
            cr.set_line_cap(1)  # round
            start = -math.pi / 2
            cr.arc(cx, cy, r, start, start + 2 * math.pi * min(self.frac, 1))
            cr.stroke()


class Hub:
    def __init__(self, app):
        css = Gtk.CssProvider()
        css.load_from_string(CSS)
        Gtk.StyleContext.add_provider_for_display(
            Gtk.Widget.get_display(Gtk.Label()), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        self.win = win = Gtk.Window(application=app)
        win.add_css_class("hub")
        LayerShell.init_for_window(win)
        LayerShell.set_layer(win, LayerShell.Layer.OVERLAY)
        LayerShell.set_namespace(win, "hub")
        LayerShell.set_keyboard_mode(win, LayerShell.KeyboardMode.NONE)
        LayerShell.set_anchor(win, LayerShell.Edge.TOP, True)
        LayerShell.set_anchor(win, LayerShell.Edge.RIGHT, True)
        self.place()

        col = box(True, 12, "col")
        col.set_size_request(340, -1)
        col.append(self.date_card())
        col.append(self.prayer_card())
        col.append(self.weather_card())
        col.append(self.keys_card())
        win.set_child(col)

        self.refresh_time()
        GLib.timeout_add_seconds(30, lambda: (self.refresh_time(), True)[1])
        self.load_weather()
        GLib.timeout_add_seconds(WEATHER_EVERY_S, lambda: (self.load_weather(), True)[1])

    def place(self):
        """just left of the swaync panel (its width and margins come from its config)."""
        try:
            cfg = json.load(open(SWAYNC_CONFIG))
        except (OSError, ValueError):
            cfg = {}
        LayerShell.set_margin(self.win, LayerShell.Edge.TOP, int(cfg.get("control-center-margin-top", 10)))
        LayerShell.set_margin(self.win, LayerShell.Edge.RIGHT,
                              int(cfg.get("control-center-margin-right", 10))
                              + int(cfg.get("control-center-width", 440)) + 12)

    # -- date --
    def date_card(self):
        card = box(True, 2, "card")
        self.kicker_date = label("", "kicker", xalign=0)
        self.day = label("", "big-day", xalign=0)
        self.greg = label("", "sub", xalign=0)
        self.hijri = label("", "hijri", xalign=0)
        cal = Gtk.Calendar()
        cal.set_margin_top(8)
        for w in (self.kicker_date, self.day, self.greg, self.hijri, cal):
            card.append(w)
        self.cal = cal
        return card

    # -- prayers --
    def prayer_card(self):
        card = box(True, 12, "card")
        card.append(label("PRAYER", "kicker", xalign=0))
        top = box(False, 16)
        over = Gtk.Overlay()
        self.ring = Ring()
        over.set_child(self.ring)
        mid = box(True, 0, valign=Gtk.Align.CENTER, halign=Gtk.Align.CENTER)
        self.ring_big = label("", "ring-big")
        self.ring_small = label("", "ring-small")
        mid.append(self.ring_big)
        mid.append(self.ring_small)
        over.add_overlay(mid)
        top.append(over)
        info = box(True, 2, valign=Gtk.Align.CENTER)
        self.badge = label("NOW", "badge", halign=Gtk.Align.START)
        self.next_name = label("", "big-day", xalign=0)
        self.next_at = label("", "sub", xalign=0)
        info.append(self.badge)
        info.append(self.next_name)
        info.append(self.next_at)
        top.append(info)
        card.append(top)

        row = box(False, 0, homogeneous=True)
        self.p_cells = {}
        for n in NAMES:
            cell = box(True, 2)
            ic = label(P_ICONS[n], "p-icon")
            nm = label(n, "p-name")
            tm = label("--:--", "p-time")
            for w in (ic, nm, tm):
                cell.append(w)
            row.append(cell)
            self.p_cells[n] = (cell, tm)
        card.append(row)
        return card

    # -- weather --
    def weather_card(self):
        card = box(True, 10, "card")
        self.wx_kicker = label("WEATHER", "kicker", xalign=0)
        card.append(self.wx_kicker)
        top = box(False, 14)
        self.wx_icon = label("󰖐", "wx-icon")
        top.append(self.wx_icon)
        t = box(True, 0, valign=Gtk.Align.CENTER)
        self.wx_temp = label("--°", "wx-temp", xalign=0)
        self.wx_cond = label("loading…", "wx-cond", xalign=0)
        t.append(self.wx_temp)
        t.append(self.wx_cond)
        top.append(t)
        card.append(top)
        self.chips = box(False, 6)
        card.append(self.chips)
        self.hours = box(False, 6, homogeneous=True)
        card.append(self.hours)
        return card

    # -- the panel's keys --
    def keys_card(self):
        card = box(True, 8, "card", "keys")
        card.append(label("KEYS", "kicker", xalign=0))
        grid = Gtk.Grid(column_spacing=10, row_spacing=6)
        # swaync's own keys: it passes every key to its notification list, so Tab never
        # reaches the buttons (checked in its controlCenter.vala); use the mouse for those
        keys = (("↑ ↓", "notifications"), ("⏎", "open"), ("⌫", "dismiss"),
                ("⇧ C", "clear all"), ("⇧ D", "do not disturb"), ("Esc", "close"))
        for i, (k, what) in enumerate(keys):
            r, c = divmod(i, 2)
            cell = box(False, 8)
            cell.append(label(k, "key"))
            cell.append(label(what, "key-what", xalign=0))
            grid.attach(cell, c, r, 1, 1)
        card.append(grid)
        return card

    # ---------------- updates ----------------
    def refresh_time(self):
        now = dt.datetime.now()
        self.kicker_date.set_label(now.strftime("TODAY"))
        self.day.set_label(now.strftime("%A"))
        self.greg.set_label(now.strftime("%-d %B %Y"))
        st = prayer_state(now)
        if not st:
            self.hijri.set_label("")
            self.next_name.set_label("—")
            self.next_at.set_label("run prayer-times to fetch this month")
            return
        times, (prev, prev_t), (nxt, nxt_t), hijri = st
        self.hijri.set_label(hijri)
        since = now - prev_t
        recent = since <= RECENT            # the prayer that just started still shows, for 25 min
        if recent:
            ago = int(since.total_seconds() // 60)
            self.ring_big.set_label(f"{ago}m")
            self.ring_small.set_label("ago")
            self.ring.colors = ("green", "teal")
            self.ring.frac = since / RECENT  # fills up over the 25 minutes
            self.badge.set_visible(True)
            self.next_name.set_label(prev)
            self.next_name.add_css_class("now-name")
            self.next_at.set_label(f"started {prev_t:%H:%M}  ·  next {nxt} {nxt_t:%H:%M}")
        else:
            left = nxt_t - now
            mins = int(left.total_seconds() // 60)
            self.ring_big.set_label(f"{mins // 60}h{mins % 60:02d}" if mins >= 60 else f"{mins}m")
            self.ring_small.set_label("left")
            self.ring.colors = ("yellow", "peach")
            self.ring.frac = 1 - left / (nxt_t - prev_t)
            self.badge.set_visible(False)
            self.next_name.set_label(nxt)
            self.next_name.remove_css_class("now-name")
            self.next_at.set_label(f"at {nxt_t:%H:%M}  ·  {P_ICONS[nxt]}")
        self.ring.queue_draw()
        for n, (cell, tm) in self.p_cells.items():
            tm.set_label(f"{times[n]:%H:%M}")
            for c in ("past", "next", "now"):
                cell.remove_css_class(c)
            if recent and n == prev:
                cell.add_css_class("now")
            elif n == nxt:
                cell.add_css_class("next")
            elif times[n] <= now:
                cell.add_css_class("past")

    def load_weather(self):
        def work():
            try:
                data = fetch_weather()
            except Exception:
                data = None
            GLib.idle_add(self.show_weather, data)
        threading.Thread(target=work, daemon=True).start()

    def show_weather(self, data):
        if not data:
            if self.wx_temp.get_label() == "--°":
                self.wx_cond.set_label("weather unavailable")
            return False
        cur = data["current_condition"][0]
        area = (data.get("nearest_area") or [{}])[0]
        city = (area.get("areaName") or [{}])[0].get("value", "")
        hour_now = dt.datetime.now().hour
        night = hour_now < 6 or hour_now >= 18
        icon, col = wx_icon(cur["weatherCode"], night)
        self.wx_kicker.set_label(("WEATHER · " + city.upper()) if city else "WEATHER")
        self.wx_icon.set_label(icon)
        self.wx_icon.set_markup(f'<span foreground="{col}">{GLib.markup_escape_text(icon)}</span>')
        self.wx_temp.set_label(f'{cur["temp_C"]}°')
        self.wx_cond.set_label(f'{cur["weatherDesc"][0]["value"]} · feels {cur["FeelsLikeC"]}°')

        while (c := self.chips.get_first_child()):
            self.chips.remove(c)
        for text in (f'󰖝 {cur["windspeedKmph"]} km/h', f'󰖎 {cur["humidity"]}%', f'󰖗 {cur["precipMM"]} mm'):
            self.chips.append(label(text, "chip"))

        while (c := self.hours.get_first_child()):
            self.hours.remove(c)
        slots = []
        for d_i, day in enumerate(data.get("weather", [])[:2]):
            for h in day.get("hourly", []):
                hh = int(h["time"]) // 100
                if d_i == 0 and hh <= hour_now:
                    continue
                slots.append((hh, h))
        for hh, h in slots[:5]:
            cell = box(True, 2, "hour")
            ic, col = wx_icon(h["weatherCode"], hh < 6 or hh >= 18)
            il = label("", "h-icon")
            il.set_markup(f'<span foreground="{col}">{GLib.markup_escape_text(ic)}</span>')
            for w in (label(f"{hh:02d}:00", "h-time"), il, label(f'{h["tempC"]}°', "h-temp")):
                cell.append(w)
            self.hours.append(cell)
        return False

    def set_visible(self, on):
        if on:
            self.place()
            self.refresh_time()
            now_d = GLib.DateTime.new_now_local()
            (self.cal.set_date if hasattr(self.cal, "set_date") else self.cal.select_day)(now_d)
        self.win.set_visible(on)


def follow_swaync(hub):
    """swaync-client -s prints one JSON line per change, with "visible" for the panel."""
    try:
        p = subprocess.Popen(["swaync-client", "-s", "-sw"], stdout=subprocess.PIPE, text=True)
    except OSError:
        return

    def work():
        for line in p.stdout:
            try:
                visible = bool(json.loads(line).get("visible"))
            except ValueError:
                continue
            GLib.idle_add(hub.set_visible, visible)
        GLib.timeout_add_seconds(3, lambda: (follow_swaync(hub), False)[1])   # swaync restarted
    threading.Thread(target=work, daemon=True).start()


def main():
    app = Gtk.Application(application_id=None)

    def activate(app):
        app.hold()
        hub = Hub(app)
        follow_swaync(hub)

    app.connect("activate", activate)
    app.run([])


if __name__ == "__main__":
    main()
