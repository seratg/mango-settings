"""Read Mango's options from its source code: type, default, range and description.

The app uses this to find options that are newer than its catalog.json, and
tools/build-catalog.py to make that catalog.
"""
import io
import re
import tarfile
import urllib.request

ARCHIVE = "https://github.com/mangowm/mango/archive/{}.tar.gz"
# Keywords that may appear many times or open a section, so they are no options
NOT_OPTIONS = {"key_mode", "var", "monitor_rule", "tag_rule", "layer_rule", "window_rule",
               "window_rule_once", "device_rule"}
# Constants used as defaults; None means "unset"
CONSTANTS = {"HORIZONTAL": "1", "BOTTOM_LEFT": "2", "TEARING_DISABLED": "0", "ANIM_TYPE_UNSET": None,
             "SHORTCUTS_INHIBIT_ENABLE": "1", "MANGO_RENDER_BIT_DEPTH_10": "2",
             "WORKSPACE_OVERVIEW_SCROLL_VERTICAL": "vertical", "LIBINPUT_CONFIG_ACCEL_PROFILE_ADAPTIVE": "2",
             "LIBINPUT_CONFIG_SEND_EVENTS_ENABLED": "0", "LIBINPUT_CONFIG_TAP_MAP_LRM": "0",
             "LIBINPUT_CONFIG_SCROLL_2FG": "1", "LIBINPUT_CONFIG_CLICK_METHOD_BUTTON_AREAS": "1"}
CONSTANTS_MAX = {"tag_num_MAX": "31"}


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
    """Mango's source from a tar archive with everything in one top folder."""

    def __init__(self, archive):
        with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
            self.files = {m.name.partition("/")[2]: tar.extractfile(m).read().decode()
                          for m in tar if m.isfile() and m.name.endswith((".c", ".md"))}
        self.defs = self.files["src/config/option_defs.c"]
        self.docs = {f[5:-3]: text for f, text in self.files.items()
                     if f.startswith("docs/") and f.endswith(".md") and "nix" not in f and "patches" not in f}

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


def value_type(name, code):
    for mark, t in (("parse_color(", "color"), ("parse_animation_curve", "curve"),
                    ("atof(", "float"), ("atoi(", "int")):
        if mark in code:
            return t
    return "font" if name.endswith("font_desc") else "layouts" if name == "circle_layout" else "text"


def options(src, choices={}, ranges={}, confirm=()):
    """{name: spec} of all options. The arguments hold what a person decided about
    some of them; without a range there or in the source, min and max are None."""
    rows, defaults, source_ranges = src.tables(), src.defaults(), src.ranges()
    out = {}
    for names, code in src.arms():
        for name in names:
            if name in NOT_OPTIONS:
                continue
            field = re.search(r"config->([\w.]+)", code)[1]
            cells = rows.get(name, [])
            documented = next((c.strip("` ") for c in cells[:-1] if re.fullmatch(r"`[^`]+`", c)
                               and c not in ("`string`", "`int`")), None)
            o = {"type": value_type(name, code), "desc": clean(cells[-1]) if cells else "",
                 "default": defaults[field] if field in defaults else documented}
            if name in confirm:
                o["confirm"] = True
            low, high = ranges.get(name) or source_ranges.get(field, (None, None))
            if name in choices:
                o |= {"type": "enum", "choices": list(choices[name].items())}
            elif (o["type"], low, high) == ("int", 0, 1):
                o["type"] = "bool"
            elif o["type"] in ("int", "float"):
                o |= {"min": low, "max": high}
            out[name] = o
    return out


def describe(name, option):
    """Stand-ins for the label and text of an option that nobody has reviewed."""
    option["label"] = name.replace("_", " ").capitalize()
    option["desc"] = option["desc"] or "Not described in Mango's docs yet."


def is_newer(version, rev, known):
    """Whether a Mango can have options that are not in the catalog of version `known`.

    An older one can't: what it has in addition was removed from Mango since.
    """
    installed, known = ([int(n) for n in v.split(".")] for v in (version, known))
    return installed > known or (installed == known and rev != version)


def new_options(rev, known, cache):
    """{name: spec} of the options of Mango `rev` (tag or commit) that are not in `known`.

    The source comes from GitHub once and is then kept in the folder `cache`.
    """
    file = cache / f"mango-{rev}.tar.gz"
    if saved := file.exists():
        archive = file.read_bytes()
    else:
        with urllib.request.urlopen(ARCHIVE.format(rev), timeout=20) as reply:
            archive = reply.read()
    new = {name: o for name, o in options(Source(archive)).items() if name not in known}
    for name, o in new.items():
        describe(name, o)
        o["confirm"] = True  # nobody checked which values hide windows or stop the input
        if o.get("min", 0) is None:
            o |= {"min": -99999, "max": 99999}
    if not saved:
        cache.mkdir(parents=True, exist_ok=True)
        for old in cache.glob("mango-*.tar.gz"):
            old.unlink()
        part = file.with_suffix(".part")
        part.write_bytes(archive)
        part.replace(file)
    return new
