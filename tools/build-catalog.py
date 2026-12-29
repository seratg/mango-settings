#!/usr/bin/env python3
"""Rebuild catalog.json from Mango's source: every option with type, range,
default and description, plus bind actions and rule fields.

Usage: build-catalog.py [TAG_OR_COMMIT]

Defaults to the installed Mango, so just run it after a Mango update. The source
is cloned to ~/.cache/mango-settings and updated there. Options that are new in Mango land on the page
"New"; give them a place and a label in PAGES below.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

UPSTREAM = "https://github.com/mangowm/mango.git"
CLONE = Path.home() / ".cache/mango-settings/mango.git"
CATALOG = Path(__file__).resolve().parent.parent / "app/catalog.json"

# "# page | icon", "## section | note", "option  Label", optionally "-- description"
# where Mango's docs have none or it is misleading.
PAGES = """
# Layout | view-grid-symbolic
## Tags and layouts
tag_num                              Number of tags
tag_gather                           Close gaps between tags
tag_carousel                         Wrap around at the last tag
view_current_to_back                 Current tag key goes back -- Pressing the key of the tag you are on returns to the previous tag.
circle_layout                        Layouts to cycle through -- What switch_layout steps through. Without a selection it uses all of them.
## Gaps
gap_inner_horizontal                 Between windows, horizontal
gap_inner_vertical                   Between windows, vertical -- Vertical gap between windows.
gap_outer_horizontal                 At screen edges, horizontal
gap_outer_vertical                   At screen edges, vertical -- Vertical gap between windows and screen edges.
smart_gaps                           No gaps for a single window
## Master-stack
new_is_master                        New window becomes master
default_master_factor                Master size
default_master_count                 Master windows
center_master_overspread             Center tile: full width without a stack -- In center_tile, the master fills the screen while there is no stack.
center_when_single_stack             Center tile: keep master centered -- In center_tile, center the master even with a single stack window.
## Scroller
scroller_default_proportion          Window width
scroller_ignore_proportion_single    Full width for a single window -- Ignore the width setting below while only one window is open.
scroller_default_proportion_single   Width of a single window -- Only used when "Full width for a single window" is off.
scroller_proportion_preset           Width presets -- Widths that switch_proportion_preset cycles through, separated by commas.
scroller_structs                     Side margin -- Space kept free at the sides for a full-width window.
scroller_focus_center                Always center the focused window -- Keep the focused window in the middle of the screen.
scroller_prefer_center               Center when coming into view
scroller_prefer_overspread           Fill leftover space
edge_scroller_pointer_focus          Focus partly hidden windows by pointer
edge_scroller_focus_allow_speed      Minimum pointer speed for that
## Dwindle
dwindle_split_ratio                  Split ratio -- Share of the space for new splits.
dwindle_horizontal_split             New window in side-by-side splits -- Where the new window goes.
dwindle_vertical_split               New window in stacked splits -- Where the new window goes.
dwindle_smart_split                  Split where the pointer is
dwindle_preserve_split               Keep split direction on close
dwindle_drop_simple_split            Simple drop preview -- When dragging a window: two drop zones instead of four quadrants.
dwindle_manual_split                 Split manually -- Choose the direction yourself with the dwindle_split_* actions.
## Monocle and deck
monocle_tab_mode                     Tab bar in monocle
monocle_right_button_close           Right click on a tab closes it
monocle_no_border                    No borders in monocle
monocle_no_gap                       No gaps in monocle
monocle_no_radius                    No rounded corners in monocle
deck_tab_mode                        Tab bar in deck

# Appearance | applications-graphics-symbolic
## Borders and corners
border_px                            Border width
border_radius                        Corner radius
no_border_when_single                No border for a single window
no_radius_when_single                No rounded corners for a single window
## Opacity and dimming
focused_opacity                      Focused window opacity
unfocused_opacity                    Other windows' opacity
dim_enable                           Dim windows
dim_focused_color                    Dim color, focused window
dim_unfocused_color                  Dim color, other windows
## Blur
blur                                 Blur behind windows
blur_layer                           Blur behind bars and launchers
blur_optimized                       Cache the blurred wallpaper -- Uses far less GPU. Recommended.
blur_params_radius                   Strength
blur_params_num_passes               Passes
blur_params_noise                    Noise
blur_params_brightness               Brightness
blur_params_contrast                 Contrast
blur_params_saturation               Saturation
## Shadows
shadows                              Window shadows
shadow_only_floating                 Only for floating windows
layer_shadows                        Shadows for bars and launchers
shadows_size                         Size
shadows_blur                         Softness
shadows_position_x                   Horizontal offset
shadows_position_y                   Vertical offset
shadows_color                        Color

# Colors | color-select-symbolic
## Window borders | The color follows the state of the window.
focus_color                          Focused window -- Border of the active window.
border_color                         Other windows -- Border of inactive windows.
urgent_color                         Urgent window -- Border of a window that asks for attention.
maximized_screen_color               Maximized window -- Border of a maximized window.
scratchpad_color                     Scratchpad window -- Border of a scratchpad window.
global_color                         Global window -- Border of a window that is pinned to all tags.
overlay_color                        Overlay window -- Border of a window that is kept on top.
## Background and hints
root_color                           Background -- Shown where there is no wallpaper.
drop_color                           Drop target -- Marks where a dragged window will land.
split_color                          Split direction -- Marks the split side in the manual dwindle layout.

# Bars and labels | tab-new-symbolic
## Tab bar | Shown above windows in the monocle and deck layouts.
tab_bar_height                       Height
tab_bar_decorate_font_desc           Font -- Not scaled to the bar, so a low bar needs a small font.
tab_bar_decorate_fg_color            Text -- Text color.
tab_bar_decorate_bg_color            Background
tab_bar_decorate_focus_fg_color      Text, focused
tab_bar_decorate_focus_bg_color      Background, focused
tab_bar_decorate_border_color        Border
tab_bar_decorate_border_width        Border width
tab_bar_decorate_corner_radius       Corner radius
tab_bar_decorate_padding_x           Horizontal padding
tab_bar_decorate_padding_y           Vertical padding
## Group bar | Shown above grouped windows.
always_show_group_bar                Show on every window
group_bar_height                     Height
group_bar_close_button_enable        Close button
group_bar_button_size                Close button size
group_bar_button_margin              Close button margin
group_bar_button_color               Close button color
group_bar_decorate_font_desc         Font
group_bar_decorate_fg_color          Text -- Text color.
group_bar_decorate_bg_color          Background
group_bar_decorate_focus_fg_color    Text, focused
group_bar_decorate_focus_bg_color    Background, focused
group_bar_decorate_border_color      Border
group_bar_decorate_border_width      Border width
group_bar_decorate_corner_radius     Corner radius
group_bar_decorate_padding_x         Horizontal padding
group_bar_decorate_padding_y         Vertical padding
## Title bar | Shown below the selected window in the window switchers.
title_message_bar_height             Height -- 0 hides it.
title_message_bar_gap                Distance to the window -- Gap between the window and its title bar.
title_message_bar_decorate_font_desc Font
title_message_bar_decorate_fg_color  Text
title_message_bar_decorate_bg_color  Background
title_message_bar_decorate_focus_fg_color Text, focused
title_message_bar_decorate_focus_bg_color Background, focused
title_message_bar_decorate_border_color Border
title_message_bar_decorate_border_width Border width
title_message_bar_decorate_corner_radius Corner radius
title_message_bar_decorate_padding_x Horizontal padding
title_message_bar_decorate_padding_y Vertical padding
## Jump labels | Letters on the windows in the overview's jump mode.
jump_labels                          Letters -- Used in this order. More letters allow more labelled windows.
jump_label_decorate_font_desc        Font
jump_label_decorate_fg_color         Text
jump_label_decorate_bg_color         Background
jump_label_decorate_focus_fg_color   Text, focused
jump_label_decorate_focus_bg_color   Background, focused
jump_label_decorate_border_color     Border
jump_label_decorate_border_width     Border width
jump_label_decorate_corner_radius    Corner radius
jump_label_decorate_padding_x        Horizontal padding
jump_label_decorate_padding_y        Vertical padding

# Animations | media-playback-start-symbolic
## General
animations                           Window animations -- Animate windows when they open, close and move.
layer_animations                     Animate bars and launchers -- Animate layer surfaces such as bars, launchers and notifications.
animation_type_open                  Windows open with -- Style of the opening animation.
animation_type_close                 Windows close with -- Style of the closing animation.
layer_animation_type_open            Launchers open with -- Opening animation of layer surfaces.
layer_animation_type_close           Launchers close with -- Closing animation of layer surfaces.
tag_animation_direction              Tag switch direction -- Which way tags slide.
## Fade and zoom
animation_fade_in                    Fade in -- Fade windows in when they open.
animation_fade_out                   Fade out -- Fade windows out when they close.
fade_in_begin_opacity                Fade in from -- Opacity at the start of the fade.
fade_out_begin_opacity               Fade out from -- Opacity at the start of the fade.
zoom_initial_ratio                   Zoom in from -- Window size at the start of the zoom.
zoom_end_ratio                       Zoom out to -- Window size at the end of the zoom.
## Durations | In milliseconds.
animation_duration_open              Open
animation_duration_close             Close
animation_duration_move              Move
animation_duration_tag               Switch tag
animation_duration_focus             Change focus
animation_duration_overview          Window overview
animation_duration_workspace_overview_open Workspace overview opens
animation_duration_workspace_overview_close Workspace overview closes
animation_duration_workspace_overview_move Workspace overview moves
## Curves | A name such as easeOutCubic, or a cubic bezier x1,y1,x2,y2.
animation_curve_open                 Open
animation_curve_close                Close
animation_curve_move                 Move
animation_curve_tag                  Switch tag
animation_curve_focus                Change focus
animation_curve_opacity_fade_in      Fade in
animation_curve_opacity_fade_out     Fade out
animation_curve_overview             Window overview
animation_curve_workspace_overview_open Workspace overview opens
animation_curve_workspace_overview_close Workspace overview closes
animation_curve_workspace_overview_move Workspace overview moves

# Focus and windows | focus-windows-symbolic
## Focus
sloppy_focus                         Focus follows the mouse
focus_on_activate                    Focus windows that ask for it
warp_cursor                          Move pointer to the focused window
cursor_open_warp                     Move pointer to new windows -- Center the pointer on a new window that gets focus. Needs the option above.
focus_cross_monitor                  Directional focus crosses monitors
focus_cross_tag                      Directional focus crosses tags
focus_direction_only_zone_overlap    Only focus windows directly beside -- Directional focus skips windows that don't overlap the current one on the other axis.
## Moving and resizing
exchange_cross_monitor               Move and swap across monitors
drag_tile_to_tile                    Swap tiled windows by dragging
enable_floating_snap                 Snap floating windows
snap_distance                        Snap distance
enable_border_resize                 Resize by dragging the border
border_resize_size                   Border grab width -- In pixels, measured inward. 0 uses the border width.
drag_corner                          Corner used for resizing -- Which corner follows the pointer when resizing with a mouse bind.
drag_warp_cursor                     Move pointer to that corner -- Jump to the corner when resizing with a mouse bind starts.
float_full_to_top                    Fullscreen and floating share a layer -- They can then cover each other. Off: floating windows stay below fullscreen ones.
## Scratchpad
scratchpad_width_ratio               Width -- Share of the screen width.
scratchpad_height_ratio              Height -- Share of the screen height.
single_scratchpad                    One scratchpad at a time
scratchpad_cross_monitor             Share across monitors
## Special workspace | The overlay opened by toggle_special_tag.
special_dim                          Dim the background -- How much everything behind it is darkened.
special_gap_inner_horizontal         Between windows, horizontal -- Gap between windows.
special_gap_inner_vertical           Between windows, vertical -- Gap between windows.
special_gap_outer_horizontal         At screen edges, horizontal -- Gap to the screen edges.
special_gap_outer_vertical           At screen edges, vertical -- Gap to the screen edges.
special_tag_cross_monitor            Share across monitors -- Opening it brings the special windows of other monitors along.

# Overview | view-app-grid-symbolic
## Hot corner
enable_hotarea                       Open the overview from a corner -- Move the pointer into the corner to open the overview.
hotarea_corner                       Corner -- Which corner triggers it.
hotarea_size                         Size
hotarea_disable_on_fullscreen        Off while in fullscreen
## Window overview
overview_gap_inner                   Between windows
overview_gap_outer                   At screen edges
overcircle_center_ratio              Selected window size -- Width of the centered window in the overcircle switcher, as share of the screen.
## Workspace overview
workspace_overview_gap               Between previews
workspace_overview_border_width      Border width
workspace_overview_focused_dim_opacity Dim the selected preview
workspace_overview_unfocused_dim_opacity Dim other previews
workspace_overview_occupied_keep_seen_tags Keep visited empty tags
workspace_overview_drag_threshold    Drag threshold
workspace_overview_scroll_direction  Scroll direction -- Direction of the strip in the scrolling variants.
workspace_overview_scroll_ratio      Preview size when scrolling
workspace_overview_drag_scroll_speed Edge scroll speed
workspace_overview_scroll_decel_start_interval Slow down fast scrolling below -- Interval between scroll events in ms. Faster ones are slowed down.
workspace_overview_scroll_decel_gain Slowdown factor

# Input | input-keyboard-symbolic
## Keyboard
xkb_rules_layout                     Layouts
xkb_rules_variant                    Variants
xkb_rules_options                    Options
xkb_rules_model                      Model
xkb_rules_rules                      Rules file
repeat_rate                          Repeat rate
repeat_delay                         Repeat delay
numlock_on                           NumLock on at start
## Cursor
cursor_theme                         Theme -- Name of an installed cursor theme.
cursor_size                          Size -- In pixels.
cursor_hide_timeout                  Hide after -- Seconds without movement. 0 never hides it.
cursor_hide_on_keypress              Hide while typing
## Mouse
mouse_natural_scrolling              Natural scrolling
mouse_accel_profile                  Acceleration -- How pointer speed reacts to how fast you move.
mouse_accel_speed                    Speed
mouse_left_handed                    Left-handed
mouse_middle_button_emulation        Middle click with left + right
axis_scroll_factor                   Scroll speed
axis_bind_apply_timeout              Pause between scroll binds
mouse_scroll_method                  Scroll method -- How the device scrolls.
mouse_scroll_button                  Scroll button -- Held for the "button" scroll method.
mouse_click_method                   Click method -- How the device detects clicks.
mouse_send_events_mode               Enabled -- When the mouse is active.
## Trackpad
disable_trackpad                     Turn off the trackpad
tap_to_click                         Tap to click
tap_and_drag                         Tap and drag
drag_lock                            Drag lock -- Keep dragging when the finger is lifted briefly.
button_map                           Two- and three-finger tap -- Which buttons they press.
trackpad_natural_scrolling           Natural scrolling
trackpad_disable_while_typing        Off while typing
trackpad_accel_profile               Acceleration -- How pointer speed reacts to how fast you move.
trackpad_accel_speed                 Speed
trackpad_scroll_factor               Scroll speed
trackpad_scroll_method               Scroll method -- How the trackpad scrolls.
trackpad_scroll_button               Scroll button -- Held for the "button" scroll method.
trackpad_click_method                Click method -- How the trackpad detects clicks.
trackpad_left_handed                 Left-handed
trackpad_middle_button_emulation     Middle click with left + right
trackpad_send_events_mode            Enabled -- When the trackpad is active.
## Gestures
gesture_live                         Follow the fingers -- Tag, focus and overview gestures move along. Off: they act on release.
gesture_swipe_distance               Swipe distance
gesture_swipe_cancel_ratio           Commit after
gesture_swipe_min_speed_to_force     Flick speed
swipe_min_threshold                  Minimum swipe
## Touch and tablet
touch_enable                         Touchscreen -- Turn touchscreen support on.
touch_enable_mouse_emulation         Touch acts as mouse -- For apps that don't support touch.
send_events_mode                     Touch and tablet devices -- When these devices are active.

# System | preferences-system-symbolic
## Displays | Resolution, position and scale are monitor rules, see Rules.
allow_tearing                        Tearing -- Lower latency in games at the cost of torn frames.
hdr_depth                            HDR color depth -- Used when a monitor rule turns on HDR.
## Idle and lock screen
idle_inhibit_when_fullscreen         Stay awake in fullscreen
idle_inhibit_ignore_visible          Hidden windows can keep it awake
allow_lock_transparent               Transparent lock screen
## Compatibility
allow_shortcuts_inhibit              Apps may capture shortcuts -- Virtual machines and remote desktops can then receive your keybinds.
disable_middle_paste                 No middle-click paste
xwayland_persistence                 Keep XWayland running
xwayland_ignore_scale                Don't scale XWayland apps -- Sharp but small on scaled monitors.
sync_obj_enable                      Explicit sync
## Config
auto_reload_config                   Reload on save
"""

ACCEL = {"0": "None", "1": "Flat", "2": "Adaptive"}
SCROLL = {"0": "Off", "1": "Two fingers", "2": "Edge", "4": "Button"}
CLICK = {"0": "Default", "1": "Button areas", "2": "Number of fingers"}
EVENTS = {"0": "Always", "1": "Never", "2": "Without an external mouse"}
BUTTON = {"272": "Left", "273": "Right", "274": "Middle", "275": "Side",
          "276": "Extra", "277": "Forward", "278": "Back", "279": "Task"}
TAP = {"0": "Right, middle", "1": "Middle, right"}
ANIMATION = {"slide": "Slide", "zoom": "Zoom", "fade": "Fade", "none": "None"}
CHOICES = {
    "tag_animation_direction": {"1": "Horizontal", "0": "Vertical"},
    "animation_type_open": ANIMATION, "animation_type_close": ANIMATION,
    "layer_animation_type_open": ANIMATION, "layer_animation_type_close": ANIMATION,
    "dwindle_horizontal_split": {"0": "Pointer side", "1": "Right", "2": "Left"},
    "dwindle_vertical_split": {"0": "Pointer side", "1": "Below", "2": "Above"},
    "hotarea_corner": {"0": "Top left", "1": "Top right", "2": "Bottom left", "3": "Bottom right"},
    "drag_corner": {"0": "Top left", "1": "Top right", "2": "Bottom left", "3": "Bottom right",
                    "4": "Nearest to the pointer"},
    "workspace_overview_scroll_direction": {"vertical": "Vertical", "horizontal": "Horizontal"},
    "allow_tearing": {"0": "Off", "1": "On", "2": "Only fullscreen"},
    "hdr_depth": {"0": "Default", "1": "8 bit", "2": "10 bit"},
    "button_map": TAP, "send_events_mode": EVENTS, "type": {
        t: t.capitalize() for t in ("keyboard", "pointer", "trackpad", "touch", "switch", "tablet", "pad")},
    "accel_profile": ACCEL, "scroll_method": SCROLL, "scroll_button": BUTTON, "click_method": CLICK,
    "rr": {"0": "None", "1": "90°", "2": "180°", "3": "270°", "4": "Flipped",
           "5": "Flipped 90°", "6": "Flipped 180°", "7": "Flipped 270°"},
}
for device in ("mouse", "trackpad"):
    CHOICES |= {f"{device}_accel_profile": ACCEL, f"{device}_scroll_method": SCROLL,
                f"{device}_scroll_button": BUTTON, f"{device}_click_method": CLICK,
                f"{device}_send_events_mode": EVENTS}

# Ranges the source checks in its own way instead of with CLAMP_*, or not at all
RANGES = {"tag_carousel": (0, 1), "monocle_tab_mode": (0, 1), "deck_tab_mode": (0, 1),
          "gesture_swipe_cancel_ratio": (0.05, 0.95), "gesture_swipe_min_speed_to_force": (0, 1000)}
# Guardrails: Mango accepts more, but those values leave windows invisible or
# without space, the keyboard or pointer unusable, or the GPU overloaded.
GAP, BAR, TIME, SHARE = (0, 200), (0, 100), (0, 3000), (0.2, 1)
SAFE = {
    "focused_opacity": (0.3, 1), "unfocused_opacity": (0.3, 1), "special_dim": (0, 0.9),
    "border_px": (0, 50), "snap_distance": GAP, "scroller_structs": GAP, "hotarea_size": (1, 200),
    "overview_gap_inner": GAP, "overview_gap_outer": GAP, "workspace_overview_gap": GAP,
    "scratchpad_width_ratio": SHARE, "scratchpad_height_ratio": SHARE,
    "cursor_size": (12, 128), "repeat_rate": (5, 100), "repeat_delay": (100, 2000),
    "blur_params_num_passes": (0, 6), "blur_params_radius": (0, 20),
    "blur_params_brightness": (0.2, 2), "blur_params_contrast": (0.2, 2),
    "tab_bar_height": BAR, "group_bar_height": BAR, "title_message_bar_height": BAR,
    **{f"{prefix}gap_{side}_{axis}": GAP for prefix in ("", "special_")
       for side in ("inner", "outer") for axis in ("horizontal", "vertical")},
    **{f"animation_duration_{what}": TIME for what in ("open", "close", "move", "tag", "focus", "overview")},
    **{f"animation_duration_workspace_overview_{what}": (1, 3000) for what in ("open", "close", "move")},
}
# These can take away the pointer, the keyboard or the picture, so the app
# reverts them unless the change is confirmed.
CONFIRM = {"disable_trackpad", "mouse_send_events_mode", "trackpad_send_events_mode", "touch_enable",
           "dim_enable", "dim_focused_color", "dim_unfocused_color", "xkb_rules_layout",
           "xkb_rules_variant", "xkb_rules_options", "xkb_rules_model", "xkb_rules_rules"}
# Constants used as defaults; None means "unset"
CONSTANTS = {"HORIZONTAL": "1", "BOTTOM_LEFT": "2", "TEARING_DISABLED": "0", "ANIM_TYPE_UNSET": None,
             "SHORTCUTS_INHIBIT_ENABLE": "1", "MANGO_RENDER_BIT_DEPTH_10": "2",
             "WORKSPACE_OVERVIEW_SCROLL_VERTICAL": "vertical", "LIBINPUT_CONFIG_ACCEL_PROFILE_ADAPTIVE": "2",
             "LIBINPUT_CONFIG_SEND_EVENTS_ENABLED": "0", "LIBINPUT_CONFIG_TAP_MAP_LRM": "0",
             "LIBINPUT_CONFIG_SCROLL_2FG": "1", "LIBINPUT_CONFIG_CLICK_METHOD_BUTTON_AREAS": "1"}

# Rule fields and actions that Mango's docs don't list in a table
FIELD_DOCS = {
    "device_rule": {
        "name": "Match by device name, as shown by mmsg get all-devices",
        "type": "Match all devices of a type", "kb_rules": "XKB rules file", "kb_model": "XKB model",
        "repeat_rate": "Key repeats per second", "repeat_delay": "Delay before a held key repeats, in ms",
        "scroll_button": "Button held for button scrolling", "click_method": "How clicks are detected",
        "drag_lock": "Keep dragging when the finger is lifted briefly",
        "button_map": "Buttons for two- and three-finger tap"},
}
ACTION_DOCS = {
    "moveresize": ("curmove/curresize", "Move or resize the window with the mouse. For mouse binds."),
    "togglehdr": ("[on/off/toggle],[monitor/all]", "Toggle HDR on a monitor."),
    "chvt": ("number", "Switch to another virtual terminal."),
    "viewnext_have_client": ("[synctag]", "View the next tag that has windows."),
    "viewprev_have_client": ("[synctag]", "View the previous tag that has windows."),
}


def clean(text):
    """Markdown table cell to one plain sentence."""
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text).replace("\\|", "|")
    text = re.sub(r"[`*]", "", text)
    text = re.sub(r"\s*(Range: [^.]*\d\.?\d*( ms)?\.?|\((0: disabled, 1: enabled|1 = enable)\)|\(default \d\))", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:1].upper() + text[1:]


def number(text):
    """C float literal or `0xad / 255.0f` to a short decimal string."""
    top, _, bottom = (part.strip() for part in text.partition("/"))
    value = int(top, 16) if top.startswith("0x") else float(top.rstrip("f"))
    value /= float(bottom.rstrip("f")) if bottom else 1
    return f"{value:.6f}".rstrip("0").rstrip(".") or "0"


class Source:
    def __init__(self, repo, rev):
        self.git = lambda *a: subprocess.run(["git", "-C", repo, *a], check=True, text=True,
                                             stdout=subprocess.PIPE).stdout
        self.rev = self.git("rev-parse", "--short=8", rev).strip()
        self.tag = self.git("describe", "--tags", "--abbrev=0", rev).strip()
        self.defs = self.read("src/config/option_defs.c")
        docs = [f for f in self.git("ls-tree", "-r", "--name-only", rev, "docs").split("\n")
                if f.endswith(".md") and "nix" not in f and "patches" not in f]
        self.docs = {f[5:-3]: self.read(f) for f in docs}

    def read(self, path):
        return self.git("show", f"{self.rev}:{path}")

    def arms(self):
        """(names, code) for each branch of parse_option's if/else chain."""
        body = self.defs[self.defs.index("bool parse_option("):self.defs.index("bool apply_option_expanded(")]
        for arm in re.split(r"\n\t(?:\} else )?if \(", body)[1:]:
            head, _, code = arm.partition("{")
            names = re.findall(r'strcmp\(\s*key,\s*"(\w+)"\)', head)
            names += [f"title_message_bar_decorate_{n}" for n in
                      re.findall(r'is_title_message_bar_decorate_key\(\s*key,\s*"(\w+)"\)', head)]
            yield names, code

    def tables(self, *pages):
        """Rows of the docs' tables: {name in the first column: other cells}."""
        rows = {}
        for page in pages or self.docs:
            for line in self.docs[page].split("\n"):
                if m := re.match(r"\|\s*`(\w+)`\s*\|(.*)\|\s*$", line):
                    rows.setdefault(m[1], [c.strip() for c in re.split(r"(?<!\\)\|", m[2])])
        return rows

    def defaults(self):
        """{C field: default} from set_value_default()."""
        body = self.defs[self.defs.index("void set_value_default("):self.defs.index("void override_config(")]
        out, colors = {}, {}
        for m in re.finditer(r"config\.([\w.]+)(?:\[(\d)\])?\s*=\s*([^;]+);|"
                             r"set_bezier_curve\(&config\.(\w+),([^;]+)\);", body):
            field, index, value, curve, points = m.groups()
            if curve:
                out[curve] = ",".join(number(p) for p in points.split(","))
            elif value.startswith("config."):  # struct copy
                source = value[7:]
                if source in out:
                    out[field] = out[source]
                out |= {field + k[len(source):]: v for k, v in out.items() if k.startswith(source + ".")}
            elif index:
                colors.setdefault(field, []).append(round(float(number(value)) * 255))
                if len(colors[field]) == 4:
                    out[field] = "0x" + "".join(f"{c:02x}" for c in colors[field])
            else:
                # An unknown constant leaves the default empty, which the tests report
                out[field] = CONSTANTS.get(value) if value[0].isalpha() else number(value)
        return out

    def ranges(self):
        body = self.defs[self.defs.index("void override_config("):]
        return {m[1]: (float(number(m[2])), float(number(CONSTANTS_MAX.get(m[3], m[3])))) for m in re.finditer(
            r"CLAMP_(?:INT|FLOAT)\(\s*config\.([\w.]+),\s*([-\d.f]+),\s*([\w.]+)\)", body)}


CONSTANTS_MAX = {"tag_num_MAX": "31"}


def value_type(name, code):
    if name in CHOICES:
        return "enum"
    for mark, t in (("parse_color(", "color"), ("parse_animation_curve", "curve"),
                    ("atof(", "float"), ("atoi(", "int")):
        if mark in code:
            return t
    return "font" if name.endswith("font_desc") else "layouts" if name == "circle_layout" else "text"


def options(src):
    rows, defaults, ranges = src.tables(), src.defaults(), src.ranges()
    lists = {"key_mode", "var", "monitor_rule", "tag_rule", "layer_rule", "window_rule",
             "window_rule_once", "device_rule"}
    out, missing = {}, []
    for names, code in src.arms():
        for name in names:
            if name in lists:
                continue
            field = re.search(r"config->([\w.]+)", code)[1]
            cells = rows.get(name, [])
            documented = next((c.strip("` ") for c in cells[:-1] if re.fullmatch(r"`[^`]+`", c)
                               and c not in ("`string`", "`int`")), None)
            o = {"type": value_type(name, code), "desc": clean(cells[-1]) if cells else "",
                 "default": defaults[field] if field in defaults else documented}
            if name in CONFIRM:
                o["confirm"] = True
            low, high = SAFE.get(name) or RANGES.get(name) or ranges.get(field, (None, None))
            if o["type"] == "enum":
                o["choices"] = list(CHOICES[name].items())
            elif (o["type"], low, high) == ("int", 0, 1):
                o["type"] = "bool"
            elif o["type"] in ("int", "float"):
                if low is None:
                    missing.append(name)
                o |= {"min": low, "max": high}
            out[name] = o
    if missing:
        sys.exit(f"no range found, add to RANGES: {', '.join(missing)}")
    return out


def pages(opts):
    out, placed = [], set()
    for line in filter(None, PAGES.split("\n")):
        if line.startswith("## "):
            title, _, note = line[3:].partition(" | ")
            out[-1]["sections"].append({"title": title, "note": note, "options": []})
        elif line.startswith("# "):
            title, _, icon = line[2:].partition(" | ")
            out.append({"title": title, "icon": icon, "sections": []})
        else:
            name, label = line.split(None, 1)
            label, _, desc = label.partition(" -- ")
            if name not in opts:
                print(f"gone from Mango, remove it from PAGES: {name}")
                continue
            opts[name]["label"] = label.strip()
            opts[name]["desc"] = desc or opts[name]["desc"]
            out[-1]["sections"][-1]["options"].append(name)
            placed.add(name)
    if new := [n for n in opts if n not in placed]:
        print("new in Mango, add to PAGES:", ", ".join(new))
        for name in new:
            opts[name]["label"] = name.replace("_", " ").capitalize()
            opts[name]["desc"] = opts[name]["desc"] or "Not described in Mango's docs yet."
        out.append({"title": "New", "icon": "starred-symbolic",
                    "sections": [{"title": "Not sorted yet", "note": "", "options": new}]})
    return out


def rules(src):
    """{rule: {field: spec}}; the fields come from the source, their text from the docs."""
    text = src.docs["window-management/rules"]
    window, rest = text.split("\n## Tag Rules")
    tag, layer = rest.split("\n## Layer Rules")
    docs = {"window_rule": window, "tag_rule": tag, "layer_rule": layer,
            "monitor_rule": src.docs["configuration/monitors"], "device_rule": src.docs["configuration/input"]}
    out = {}
    for names, code in src.arms():
        for rule in {n for n in names if n in docs}:
            src.docs["_"] = docs[rule]
            rows = src.tables("_")
            if rule == "device_rule":  # its first column is the device category
                rows = {m[1]: [m[2]] for m in re.finditer(r"\|\s*\w[^|]*\|\s*`(\w+)`\s*\|([^|]+)\|", docs[rule])}
            fields = out[rule] = {}
            for m in re.finditer(r'strcmp\(key, "(\w+)"\) == 0\) \{(.*?)(?=\} else)', code, re.S):
                name, body = m.groups()
                if name == "window_rule_once":  # the keyword itself, checked in the same branch
                    continue
                desc = FIELD_DOCS.get(rule, {}).get(name) or clean(rows.get(name, [""])[-1])
                kind = value_type(name, body)
                clamp = re.search(r"CLAMP_\w+\(\w+\(val\),\s*([-\d.f]+),\s*([\w.]+)\)", body)
                f = fields[name] = {"type": kind, "label": name, "desc": desc or name.replace("_", " ").capitalize()}
                if kind == "enum":
                    f["choices"] = list(CHOICES[name].items())
                elif clamp and kind == "int" and clamp.groups() == ("0", "1"):
                    f["type"] = "bool"
                elif kind in ("int", "float"):
                    high = "99999" if not clamp or clamp[2] == "INT32_MAX" else clamp[2]
                    low = clamp[1] if clamp else "-99999"
                    f |= {"min": float(number(low)), "max": float(number(high))}
    out["window_rule_once"] = out["window_rule"]
    return {r: out[r] for r in ("window_rule", "window_rule_once", "layer_rule", "tag_rule",
                                "monitor_rule", "device_rule")}


def actions(src):
    code = src.read("src/config/binding_parse.c")
    known = set(re.findall(r'strcmp\(func_name, "(\w+)"', code))
    rows = src.tables("bindings/keys")
    out = {n: {"params": clean(c[0]).strip("-"), "desc": clean(c[-1])} for n, c in rows.items() if n in known}
    for name in sorted(known - set(out)):
        params, desc = ACTION_DOCS.get(name, ("", "Not described in Mango's docs yet."))
        out[name] = {"params": params, "desc": desc}
    return out


def main():
    if CLONE.exists():
        subprocess.run(["git", "-C", CLONE, "fetch", "-q", "--tags", "origin", "+refs/heads/*:refs/heads/*"], check=True)
    else:
        subprocess.run(["git", "clone", "-q", "--bare", UPSTREAM, CLONE], check=True)
    if len(sys.argv) > 1:
        rev = sys.argv[1]
    else:  # "mango 0.19.22(release)" or, for git builds, "mango 0.19.1(b2ddb1a5)"
        version, build = re.search(r"([\d.]+)\((\w+)\)", subprocess.run(
            ["mango", "-v"], text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT).stdout).groups()
        rev = version if build == "release" else build
    src = Source(CLONE, rev)
    opts = options(src)
    layouts = re.findall(r'^\t\{"[^"]*", \w+, "(\w+)"', src.read("src/layout/arrange.c"), re.M)
    catalog = {"mango": {"version": src.tag, "commit": src.rev}, "pages": pages(opts), "options": opts,
               "layouts": layouts, "actions": actions(src), "rules": rules(src)}
    CATALOG.write_text(json.dumps(catalog, indent=1, ensure_ascii=False) + "\n")
    print(f"catalog.json: Mango {src.tag} ({src.rev}), {len(opts)} options, "
          f"{len(catalog['actions'])} actions, {len(layouts)} layouts")


if __name__ == "__main__":
    main()
