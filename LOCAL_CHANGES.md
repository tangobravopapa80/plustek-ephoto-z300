# Local build (private)

This is a private copy of https://github.com/bosstschopp-star/plustek-ephoto-z300
(GPL-2.0-or-later), based on upstream commit `23846c4`, with three local changes on branch `z300-local`:

| Change | Files | Upstream |
|---|---|---|
| AFE gain/offset from **this scanner's** flash header (300 dpi 0x10A/0x10A/0x10E/0x28/0x10/0x0B, 600 dpi 0x109/0x108/0x10C/0x22/0x06/0x00) | `sane/ephoto_sequence.h` | issue #5 |
| App starts on libadwaita 1.5 (Ubuntu 24.04): fallbacks for `Adw.Spinner` / `Adw.ButtonRow` | `app/ephoto_scan.py` | issue #6 |
| App: "Straighten automatically" (auto-deskew) | `app/ephoto_scan.py`, `app/filters.py`, `app/locale/de.po` | issue #7 |

**The AFE values only fit one specific scanner.** On another Z300 use upstream's values or that unit's own.

## Install

```sh
git clone https://github.com/tangobravopapa80/plustek-ephoto-z300-local.git
cd plustek-ephoto-z300-local
sudo bash install.sh                  # build deps, udev rule, SANE backend
scanimage -L

sudo apt install python3-gi gir1.2-gtk-4.0 gir1.2-adw-1 tesseract-ocr tesseract-ocr-deu
bash app/install_app.sh               # Python venv + menu entry "ePhoto Scan"
```

The menu entry points to the folder you cloned into, so keep that folder.
`install.sh` adds `ephoto` to `/etc/sane.d/dll.conf`. If `/etc/sane.d/dll.d/ephoto` also exists
from an earlier manual install, remove one of them so the backend is listed only once.

## Updating from upstream

```sh
git remote add upstream https://github.com/bosstschopp-star/plustek-ephoto-z300.git
git fetch upstream && git rebase upstream/main
```
