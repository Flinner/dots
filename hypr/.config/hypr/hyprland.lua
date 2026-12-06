-- Hyprland 0.57+ config, translated from hyprland.conf (which 0.57 no longer reads).
-- Syntax: https://wiki.hypr.land/configuring/  (source: github.com/hyprwm/hyprland-wiki)

------------------
---- MONITORS ----
------------------

-- MAIN: hl.monitor({ output = mainMonitor, mode = "highres", position = "0x0", scale = 1.25 })
hl.monitor({
    output   = "",
    mode     = "highres",
    position = "auto",
    scale    = 1,
})


---------------------
---- MY PROGRAMS ----
---------------------

local terminal    = "kitty"
local fileManager = "dolphin"
local menu        = "rofi -show drun"

-- dashboard-agent control socket
local function dashboard(command)
    return hl.dsp.exec_cmd("printf '" .. command .. "\\n' | ncat -U --send-only \"$XDG_RUNTIME_DIR/dashboard-agent/control.sock\"")
end


-------------------
---- AUTOSTART ----
-------------------

hl.on("hyprland.start", function()
    hl.exec_cmd("nm-applet & (sleep 3 && nextcloud --background ) & (sleep 3 && udiskie --tray ) &")
    hl.exec_cmd("(sleep 3 && kdeconnect-indicator)")
    hl.exec_cmd("(sleep 3 && blueberry)")
    hl.exec_cmd("env XDG_CURRENT_DESKTOP=sway XDG_SESSION_DESKTOP=sway QT_QPA_PLATFORM=wayland flameshot")
    hl.exec_cmd("waybar & hyprpaper")
    hl.exec_cmd("(sleep 5 && syncthing -no-browser)")

    hl.exec_cmd("firefox",               { workspace = "1 silent" })
    hl.exec_cmd(terminal,                { workspace = "8 silent" })
    hl.exec_cmd("keepassxc",             { workspace = "9 silent" })
    hl.exec_cmd("zsh -c emacs",          { workspace = "9 silent" })
    hl.exec_cmd("thunderbird",           { workspace = "10 silent" })

    hl.exec_cmd("wl-paste --type text --watch cliphist store")
    hl.exec_cmd("wl-paste --type image --watch cliphist store")
    hl.exec_cmd("swayidle -w")
    hl.exec_cmd("~/bin/mode-osd --start")   -- warm the mode popup service
    hl.exec_cmd("~/bin/hub")                 -- dashboard beside the notification panel
end)


-------------------------------
---- ENVIRONMENT VARIABLES ----
-------------------------------

hl.env("XCURSOR_SIZE", "24")
hl.env("HYPRCURSOR_SIZE", "24")
hl.env("ELECTRON_OZONE_PLATFORM_HINT", "auto")


-----------------------
---- LOOK AND FEEL ----
-----------------------

hl.config({
    xwayland = {
        force_zero_scaling = true,
    },

    general = {
        gaps_in  = 5,
        gaps_out = { top = 0, right = 10, bottom = 10, left = 10 },

        border_size = 2,

        -- rainbow, rotating (see the borderangle animation below)
        col = {
            active_border   = { colors = { "rgba(FF0000ee)", "rgba(FFFF00ee)", "rgba(00FF00ee)",
                                           "rgba(00FFFFee)", "rgba(0000FFee)", "rgba(FF00FFee)" }, angle = 270 },
            inactive_border = { colors = { "rgba(FF000055)", "rgba(FFFF0055)", "rgba(00FF0055)",
                                           "rgba(00FFFF55)", "rgba(0000FF55)", "rgba(FF00FF55)" }, angle = 270 },
        },

        resize_on_border  = false,
        allow_tearing     = false,
        layout            = "dwindle",
        no_focus_fallback = true,
    },

    decoration = {
        rounding = 10,

        active_opacity   = 1.0,
        inactive_opacity = 1.0,

        shadow = {
            enabled      = false,
            range        = 4,
            render_power = 3,
            color        = 0xee1a1a1a,
        },

        blur = {
            enabled  = false,
            popups   = false,
            special  = true, -- this is an expensive operation
            size     = 3,
            passes   = 1,
            vibrancy = 0.1696,
        },
    },

    animations = {
        enabled = true,
    },
})

hl.curve("easeOutQuint",   { type = "bezier", points = { {0.23, 1},    {0.32, 1}  } })
hl.curve("easeInOutCubic", { type = "bezier", points = { {0.65, 0.05}, {0.36, 1}  } })
hl.curve("linear",         { type = "bezier", points = { {0, 0},       {1, 1}     } })
hl.curve("almostLinear",   { type = "bezier", points = { {0.5, 0.5},   {0.75, 1}  } })
hl.curve("quick",          { type = "bezier", points = { {0.15, 0},    {0.1, 1}   } })

hl.animation({ leaf = "global",        enabled = true, speed = 10,   bezier = "default" })
hl.animation({ leaf = "border",        enabled = true, speed = 5.39, bezier = "easeOutQuint" })
hl.animation({ leaf = "borderangle",   enabled = true, speed = 100,  bezier = "linear",       style = "loop" })
hl.animation({ leaf = "windows",       enabled = true, speed = 4.79, bezier = "easeOutQuint" })
hl.animation({ leaf = "windowsIn",     enabled = true, speed = 4.1,  bezier = "easeOutQuint", style = "popin 87%" })
hl.animation({ leaf = "windowsOut",    enabled = true, speed = 1.49, bezier = "linear",       style = "popin 87%" })
hl.animation({ leaf = "fadeIn",        enabled = true, speed = 1.73, bezier = "almostLinear" })
hl.animation({ leaf = "fadeOut",       enabled = true, speed = 1.46, bezier = "almostLinear" })
hl.animation({ leaf = "fade",          enabled = true, speed = 3.03, bezier = "quick" })
hl.animation({ leaf = "layers",        enabled = true, speed = 3.81, bezier = "easeOutQuint" })
hl.animation({ leaf = "layersIn",      enabled = true, speed = 4,    bezier = "easeOutQuint", style = "fade" })
hl.animation({ leaf = "layersOut",     enabled = true, speed = 1.5,  bezier = "linear",       style = "fade" })
hl.animation({ leaf = "fadeLayersIn",  enabled = true, speed = 1.79, bezier = "almostLinear" })
hl.animation({ leaf = "fadeLayersOut", enabled = true, speed = 1.39, bezier = "almostLinear" })
hl.animation({ leaf = "workspaces",    enabled = true, speed = 1.94, bezier = "almostLinear", style = "fade" })
hl.animation({ leaf = "workspacesIn",  enabled = true, speed = 1.21, bezier = "almostLinear", style = "fade" })
hl.animation({ leaf = "workspacesOut", enabled = true, speed = 1.94, bezier = "almostLinear", style = "fade" })

hl.config({
    dwindle = {
        preserve_split = true,
        force_split    = 2, -- right or bottom
    },
    master = {
        new_status = "master",
    },
    misc = {
        force_default_wallpaper = -1,
        disable_hyprland_logo   = false,
        enable_swallow          = false,
        swallow_regex           = "^(Alacritty|kitty|footclient)$",
        swallow_exception_regex = "^(ueberzugpp_.*|flameshot)",
    },
    binds = {
        movefocus_cycles_fullscreen = false,
        allow_workspace_cycles      = true,
    },
})


---------------
---- INPUT ----
---------------

hl.config({
    input = {
        kb_layout  = "us,ara",
        kb_variant = "",
        kb_model   = "",
        kb_options = "altwin:swap_lalt_lwin, ctrl:swapcaps, grp:shifts_toggle",
        kb_rules   = "",

        follow_mouse = 1,
        sensitivity  = 0,

        touchpad = {
            natural_scroll = false,
        },
    },
})

hl.device({ name = "epic-mouse-v1", sensitivity = -0.5 })
-- the Scylla does its own key layout: none of the laptop's swaps
hl.device({ name = "bastard-keyboards-scylla-splinky",                  kb_options = "" })
hl.device({ name = "bastard-keyboards-scylla-splinky-system-control",   kb_options = "" })
hl.device({ name = "bastard-keyboards-scylla-splinky-consumer-control", kb_options = "" })


---------------------
---- KEYBINDINGS ----
---------------------

local mainMod = "SUPER"
local secMod  = "ALT"

local function key(mods, k) return mods .. " + " .. k end

hl.bind(key(mainMod, "Return"),       hl.dsp.exec_cmd("kitty --single-instance --directory ~"))
hl.bind(key(mainMod, "SHIFT + Q"),    hl.dsp.window.close())
hl.bind(key(mainMod, "E"),            hl.dsp.exec_cmd("emacsclient -nc -alternate-editor=\"emacs\""))
hl.bind(key(mainMod, "bracketright"), hl.dsp.exec_cmd("~/bin/rofi_bin_launcher.py"))
hl.bind(key(mainMod, "bracketleft"),  hl.dsp.exec_cmd("rofi -show calc"))
hl.bind(key(mainMod, "R"),            hl.dsp.exec_cmd(menu))
hl.bind(key(mainMod, "V"),            hl.dsp.exec_cmd("cliphist list | rofi -dmenu | cliphist decode | wl-copy"))
hl.bind("Print",                      hl.dsp.exec_cmd("flameshot-gui"))

-- Toggle bar
hl.bind(key(mainMod, "B"), hl.dsp.exec_cmd("killall -SIGUSR1 waybar"))

-- Lock
hl.bind(key(mainMod, "HOME"), function()
    hl.dispatch(dashboard("lock_screen"))
    hl.dispatch(hl.dsp.exec_cmd("hyprlock >> ~/hyprlock_logfile.txt"))
end)

-- Between workspaces
hl.bind(key(mainMod, "Tab"), hl.dsp.focus({ workspace = "previous" }))

-- Cycle windows and raise the new one
local function cycle_and_raise()
    hl.dispatch(hl.dsp.window.cycle_next())
    hl.dispatch(hl.dsp.window.alter_zorder({ mode = "top" }))
end
hl.bind(key(mainMod, "W"),     cycle_and_raise)

hl.bind(key(mainMod, "S"),         hl.dsp.window.float({ action = "toggle" }))
hl.bind(key(mainMod, "SHIFT + T"), hl.dsp.window.pseudo())
hl.bind(key(mainMod, "T"),         hl.dsp.window.float({ action = "disable" }))   -- settiled
hl.bind(key(mainMod, "P"),         hl.dsp.window.pin())
hl.bind(key(mainMod, "M"),         hl.dsp.window.fullscreen({ mode = "maximized" }))  -- monocle
hl.bind(key(mainMod, "F"),         hl.dsp.window.fullscreen({ mode = "fullscreen" }))
hl.bind(key(mainMod, "SPACE"),     hl.dsp.layout("togglesplit"))                  -- dwindle

-- Focus and swap, vim keys
for k, dir in pairs({ H = "left", L = "right", K = "up", J = "down" }) do
    hl.bind(key(mainMod, k),             hl.dsp.focus({ direction = dir }))
    hl.bind(key(mainMod, "SHIFT + " .. k), hl.dsp.window.swap({ direction = dir }))
end

-- Workspaces 1-10; SHIFT moves the window there silently
for i = 1, 10 do
    local k = tostring(i % 10)
    hl.bind(key(mainMod, k),             hl.dsp.focus({ workspace = tostring(i) }))
    hl.bind(key(mainMod, "SHIFT + " .. k), hl.dsp.window.move({ workspace = tostring(i), follow = false }))
end

-- Next/prev workspace on this monitor; CTRL: including empty ones
hl.bind(key(mainMod, "I"),                hl.dsp.focus({ workspace = "m+1" }))
hl.bind(key(mainMod, "U"),                hl.dsp.focus({ workspace = "m-1" }))
hl.bind(key(mainMod, "SHIFT + CTRL + I"), hl.dsp.focus({ workspace = "r+1" }))
hl.bind(key(mainMod, "SHIFT + CTRL + U"), hl.dsp.focus({ workspace = "r-1" }))
-- Move window to next/prev workspace (same monitor)
hl.bind(key(mainMod, "SHIFT + I"), hl.dsp.window.move({ workspace = "r+1", follow = false }))
hl.bind(key(mainMod, "SHIFT + U"), hl.dsp.window.move({ workspace = "r-1", follow = false }))

-- Special workspaces (scratchpads)
hl.bind(key(mainMod, "X"),         hl.dsp.workspace.toggle_special("magic"))
hl.bind(key(mainMod, "SHIFT + X"), hl.dsp.window.move({ workspace = "special:magic", follow = false }))
hl.bind(key(mainMod, "D"),         hl.dsp.workspace.toggle_special("forest"))
hl.bind(key(mainMod, "SHIFT + D"), hl.dsp.window.move({ workspace = "special:forest", follow = false }))

-- Minimize: N sends a window away; SHIFT+N shows them and picks one back
hl.bind(key(mainMod, "N"), hl.dsp.window.move({ workspace = "special:minimized", follow = false }))
hl.bind(key(mainMod, "SHIFT + N"), function()
    hl.dispatch(hl.dsp.workspace.toggle_special("minimized"))
    hl.dispatch(hl.dsp.submap("minimized"))
end)
hl.define_submap("minimized", function()
    local function restore()
        hl.dispatch(hl.dsp.window.move({ workspace = "+0", follow = true }))
        hl.dispatch(hl.dsp.submap("reset"))
    end
    hl.bind("F4",        hl.dsp.window.close())
    hl.bind("Return",    restore)
    hl.bind("mouse:272", restore)
    hl.bind("Escape", function()
        hl.dispatch(hl.dsp.workspace.toggle_special("minimized"))
        hl.dispatch(hl.dsp.submap("reset"))
    end)
end)

-- tuios passthrough: super+Escape hands every super key to the focused window
-- (tuios binds the same keys), super+Escape again gives them back to Hyprland
hl.bind(key(mainMod, "Escape"), hl.dsp.submap("tuios"))
hl.define_submap("tuios", function()
    hl.bind(key(mainMod, "Escape"), hl.dsp.submap("reset"))
end)

-- A short popup whenever the key mode (submap) changes; "" is the default one
hl.layer_rule({ name = "mode-osd", match = { namespace = "^(mode-osd)$" }, animation = "popin 85%" })
hl.on("keybinds.submap", function(name)
    hl.exec_cmd("~/bin/mode-osd " .. (name == "" and "hyprland" or name))
end)

-- Scroll through existing workspaces
hl.bind(key(mainMod, "mouse_down"), hl.dsp.focus({ workspace = "e+1" }))
hl.bind(key(mainMod, "mouse_up"),   hl.dsp.focus({ workspace = "e-1" }))

-- Move/resize with the mouse
hl.bind(key(mainMod, "mouse:272"), hl.dsp.window.drag(),   { mouse = true })
hl.bind(key(mainMod, "mouse:273"), hl.dsp.window.resize(), { mouse = true })

-- Media keys
hl.bind("XF86AudioRaiseVolume",  hl.dsp.exec_cmd("wpctl set-volume @DEFAULT_AUDIO_SINK@ 2%+ && ~/bin/mode-osd volume"),      { locked = true, repeating = true, submap_universal = true })
hl.bind("XF86AudioLowerVolume",  hl.dsp.exec_cmd("wpctl set-volume @DEFAULT_AUDIO_SINK@ 2%- && ~/bin/mode-osd volume"),      { locked = true, repeating = true, submap_universal = true })
hl.bind("XF86AudioMute",         hl.dsp.exec_cmd("wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle && ~/bin/mode-osd volume"),     { locked = true, repeating = true, submap_universal = true })
hl.bind("XF86AudioMicMute",      hl.dsp.exec_cmd("wpctl set-mute @DEFAULT_AUDIO_SOURCE@ toggle && ~/bin/mode-osd mic"),   { locked = true, repeating = true, submap_universal = true })
hl.bind("XF86MonBrightnessUp",   hl.dsp.exec_cmd("brightnessctl s 10%+ && ~/bin/mode-osd brightness"),                           { locked = true, repeating = true, submap_universal = true })
hl.bind("XF86MonBrightnessDown", hl.dsp.exec_cmd("brightnessctl s 10%- && ~/bin/mode-osd brightness"),                           { locked = true, repeating = true, submap_universal = true })
hl.bind("XF86AudioNext",  hl.dsp.exec_cmd("playerctl next && ~/bin/mode-osd media"),       { locked = true, submap_universal = true })
hl.bind("XF86AudioPause", hl.dsp.exec_cmd("playerctl play-pause && ~/bin/mode-osd media"), { locked = true, submap_universal = true })
hl.bind("XF86AudioPlay",  hl.dsp.exec_cmd("playerctl play-pause && ~/bin/mode-osd media"), { locked = true, submap_universal = true })
hl.bind("XF86AudioPrev",  hl.dsp.exec_cmd("playerctl previous && ~/bin/mode-osd media"),   { locked = true, submap_universal = true })

-- Mouse zoom (magnifier around the cursor)
local function zoom(by)
    return function()
        local f = tonumber((hl.get_config("cursor.zoom_factor"))) or 1
        f = math.max(f, 1) * by
        hl.config({ cursor = { zoom_factor = math.max(f, 1) } })
    end
end
hl.bind(key(mainMod, "ALT + mouse_up"),   zoom(1.25),     { repeating = true })
hl.bind(key(mainMod, "ALT + mouse_down"), zoom(1 / 1.25), { repeating = true })

-- Resize the active window with accelerating steps
local function resize_by(x, y)
    return hl.dsp.exec_cmd("s=$(~/bin/mouse_accel.sh); hyprctl dispatch \"hl.dsp.window.resize({ x = "
        .. x .. " * $s, y = " .. y .. " * $s, relative = true })\"")
end
hl.bind(key(mainMod, "ALT + right"), resize_by(1, 0),  { repeating = true })
hl.bind(key(mainMod, "ALT + left"),  resize_by(-1, 0), { repeating = true })
hl.bind(key(mainMod, "ALT + up"),    resize_by(0, -1), { repeating = true })
hl.bind(key(mainMod, "ALT + down"),  resize_by(0, 1),  { repeating = true })

-- Keyboard mouse (ydotool)
hl.bind(key(mainMod, "CTRL + H"), hl.dsp.exec_cmd("ydotool mousemove -- -$(~/bin/mouse_accel.sh) 0"), { repeating = true })
hl.bind(key(mainMod, "CTRL + J"), hl.dsp.exec_cmd("ydotool mousemove -- 0 $(~/bin/mouse_accel.sh)"),  { repeating = true })
hl.bind(key(mainMod, "CTRL + K"), hl.dsp.exec_cmd("ydotool mousemove -- 0 -$(~/bin/mouse_accel.sh)"), { repeating = true })
hl.bind(key(mainMod, "CTRL + L"), hl.dsp.exec_cmd("ydotool mousemove -- $(~/bin/mouse_accel.sh) 0"),  { repeating = true })
hl.bind(key(mainMod, "CTRL + U"), hl.dsp.exec_cmd("ydotool click 0xC0"))   -- left click
hl.bind(key(mainMod, "CTRL + I"), hl.dsp.exec_cmd("ydotool click 0xC2"))   -- middle click
hl.bind(key(mainMod, "CTRL + O"), hl.dsp.exec_cmd("ydotool click 0xC1"))   -- right click

-- Dashboard agent
hl.bind(key(secMod, "up"),    dashboard("scroll_up"), { submap_universal = true })
hl.bind(key(secMod, "down"),  dashboard("scroll_down"), { submap_universal = true })
hl.bind(key(secMod, "left"),  dashboard("previous"), { submap_universal = true })
hl.bind(key(secMod, "right"), dashboard("next"), { submap_universal = true })
hl.bind(key(secMod, "HOME"),  dashboard("lock_screen"), { submap_universal = true })
-- alt+space is the tuios leader:
-- hl.bind(key(secMod, "SPACE"), dashboard("clear_notifications"))

-- Notifications (swaync): super+grave dismisses popups, super+shift+grave opens the panel (both also in the tuios submap)
hl.bind(key(mainMod, "grave"),        hl.dsp.exec_cmd("swaync-client --hide-all"), { submap_universal = true })
hl.bind(key(mainMod, "SHIFT + grave"), hl.dsp.exec_cmd("swaync-client -t"), { submap_universal = true })


--------------------------------
---- WINDOWS AND WORKSPACES ----
--------------------------------

hl.window_rule({
    name  = "suppress-maximize-events",
    match = { class = ".*" },
    suppress_event = "maximize",
})

hl.window_rule({
    name  = "fix-xwayland-drags",
    match = { class = "^$", title = "^$", xwayland = true, float = true, fullscreen = false, pin = false },
    no_focus = true,
})

hl.window_rule({
    name  = "ueberzugpp",
    match = { class = "^(ueberzugpp.*)$" },
    float           = true,
    no_anim         = true,
    border_size     = 0,
    no_focus        = true,
    no_follow_mouse = true,
    no_blur         = true,
})

hl.window_rule({ match = { title = "^(Save screenshot)" }, float = true })

-- MATLAB popups must not steal focus
local matlab = "^(MATLAB [\\w\\d]* - academic use)$"
for _, t in ipairs({ "^(Command HistoryWindow)$", "^(TabCompletionPopup)$", "^(FunctionHints)$" }) do
    hl.window_rule({ match = { class = matlab, title = t }, no_focus = true, border_size = 0, opacity = "1.0 override" })
end
hl.window_rule({ match = { class = matlab, title = "^(DefaultOverlayManager\\.JWindow)$" }, no_focus = true })

hl.window_rule({ match = { class = "(yad)" },       float = true })
hl.window_rule({ match = { title = "(Prayers)" },   move = { "cursor_x", "50" } })
hl.window_rule({ match = { class = "^(flameshot)$" }, no_anim = true })
hl.window_rule({ match = { class = "^(flameshot)$", title = "^(flameshot-pin)$" }, float = true, pin = true })
hl.window_rule({ match = { class = "^(com.gabm.satty)$", title = "^(satty)$" }, fullscreen = true, float = true })

-- Workspaces 1-5 on the main monitor, 6-10 on the second. Disabled: mainMonitor and
-- secondMonitor were never defined in hyprland.conf either. Set them to output names to use it.
-- local mainMonitor, secondMonitor = "DP-1", "HDMI-A-1"
-- for i = 1, 10 do
--     hl.workspace_rule({ workspace = tostring(i), monitor = i <= 5 and mainMonitor or secondMonitor })
-- end
