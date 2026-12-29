# Mango Settings

A settings app for the [Mango](https://github.com/mangowm/mango) Wayland compositor.
It shows every global option with a description, its default and the file that sets it.

**Last tested with Mango 0.19.22** (December 2026, Arch Linux package `mangowm`).

> [!WARNING]
> **This app is vibe coded:** an AI (Claude) wrote practically all of it, code, tests and docs.
> It edits your Mango config files. Back them up first and use it at your own risk.
> There is no warranty and no liability for any damage, see [License](#license).

![Mango Settings](data/screenshot.png)

- **Find options:** search everything, or show only what you changed or never set.
- **Your files stay yours:** values are edited in place in your `~/.config/mango/*.conf`
  files, across `source=` includes. Comments and layout are kept.
- **Checked before saving:** a change is written only if `mango -p` reports no new problem.
  Each change can be undone.
- **Guardrails:** no invisible windows or zero key delay. Changes that could cut you off
  (keyboard layout, turning off the mouse) revert after 15 seconds unless you keep them.
- **Reset:** one option, or all of them at once, with a backup in `~/.local/state/mango-settings`.
- **Finds new options:** with a Mango newer than the version above, the app reads the options it
  doesn't know yet from Mango's source code and shows them on a page "New". Nobody has checked their
  values, so each change reverts after 15 seconds unless you keep it.
- **Works with DankMaterialShell and Noctalia:** their generated files are read, never written.

The option list is made for the Mango version above, also shown at the bottom left of the app.
With another version the app should still work; Mango rejects options it doesn't know, and nothing is saved.
To find new options, the app downloads Mango's source code (about 0.5 MB) from GitHub once per Mango version
and keeps it in `~/.cache/mango-settings`. It does this only if your Mango is newer than the option list.

Not covered yet: editing keybinds, rules, autostart and environment variables.
Only the `.conf` format is supported, not `config.toml`.

## Install

### Arch Linux

```bash
git clone https://github.com/seratg/mango-settings.git
cd mango-settings
makepkg -si
```

"Mango Settings" is then in your app launcher. To update, run
`git checkout PKGBUILD && git pull && makepkg -si` (`makepkg` writes the version into `PKGBUILD`).
To remove it, run `sudo pacman -R mango-settings-git`.

### Other distributions

Needs Mango, Python 3.11 or newer, PyGObject, GTK 4 and libadwaita 1.6 or newer.

```bash
sudo make install      # or: make install PREFIX=~/.local
```

## Development

```bash
app/mango-settings [path/to/config.conf]   # run without installing
make test                                  # needs mango for the full set
tools/build-catalog.py [TAG_OR_COMMIT]     # update the option list, default: installed Mango
```

`app/catalog.json` holds the options, generated from Mango's source and docs. Rebuild it after
a Mango release. The script names options that are new or gone; page, label and safe range are
set at the top of it. `app/mango_source.py` reads the source, for the script and for the page "New".

## License

Copyright © 2026 seratg

[GPL-3.0-or-later](LICENSE), like Mango, whose documentation the option descriptions are based on.
You may use, change and share this app under the terms of that license.

The app comes **without any warranty**, and the author is **not liable** for any damage from
using it, to the extent the law allows. Sections 15 and 16 of the license have the exact terms.

This is an unofficial project, not affiliated with Mango, DankMaterialShell or Noctalia.
