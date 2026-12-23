# Changes in this fork

This is a fork of https://github.com/bosstschopp-star/plustek-ephoto-z300 (GPL-2.0-or-later).
Branch `z300-improvements` is upstream commit `23846c4` plus the changes below. Everything else
is upstream's.

| Change | Files | Upstream issue |
|---|---|---|
| The backend reads the AFE gain/offset (the scanner's analogue brightness settings) from **each scanner's own** shading header in flash at scan time, like the Windows driver, instead of using values recorded on one unit. If the header looks invalid, it falls back to upstream's values. `EPHOTO_AFE=builtin` forces upstream's values. | `sane/ephoto.c` | [#5](https://github.com/bosstschopp-star/plustek-ephoto-z300/issues/5) |
| The app starts on libadwaita 1.5 (Ubuntu 24.04): fallbacks for `Adw.Spinner` and `Adw.ButtonRow` | `app/ephoto_scan.py` | [#6](https://github.com/bosstschopp-star/plustek-ephoto-z300/issues/6) |
| App: "Straighten automatically" (auto-deskew) switch in the Geometry group | `app/ephoto_scan.py`, `app/filters.py`, `app/locale/de.po` | [#7](https://github.com/bosstschopp-star/plustek-ephoto-z300/issues/7) |
| App: Danish translation, used when the system language is Danish | `app/locale/da.po` | — |
| App: "Photo details" per photo: **date taken** (year only, month and year, or full date) and **description**, saved in JPEG, PNG and TIFF files (EXIF/TIFF tags) and read back when such a file is opened. Details carry over to the next scan, so a batch from one album needs them typed once. | `app/photo_meta.py`, `app/ephoto_scan.py`, `app/export.py`, `app/locale/*.po` | — |
| App: only one window. Starting the app again brings the open window to the front (a file it was given opens there). Two windows both polled the paper sensor in automatic mode and broke each other's scans with `Error during device I/O`. | `app/ephoto_scan.py` | — |
| App: the status light turns **blue as soon as the app opens**, like the Windows software, instead of only at the first scan. If the scanner is still in its power-on state (yellow light), the app writes the GPIO register block of the backend's own init table once (same values, same order); it never touches a scanner that is already set up. | `app/paper.py` | — |
| `install.sh` comments and messages in English; `README.md`: German summary removed, fork note added at the top | `install.sh`, `README.md` | — |

**Why the AFE change matters:** with the built-in values, bright areas of photos (skin, white
clothes) can come out blown-out white on scanners other than the one the values were recorded on.
With each scanner's own values, scans match the Windows driver. To see which values are used:
`EPHOTO_DEBUG=1 scanimage ... 2>&1 | grep AFE`.

**Tested on:** one Z300 (07b3:143d, bcdDevice 7.02), at 300 and 600 dpi, on a system based on
Ubuntu 24.04. Not tested on other units or distributions. Auto-straighten has been tested on six
scans of one photo and on synthetic images, not on documents with white backgrounds.

## Install

```sh
git clone -b z300-improvements https://github.com/tangobravopapa80/plustek-ephoto-z300.git
cd plustek-ephoto-z300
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

---
*The analysis, code and text of these changes were prepared with an AI assistant (Claude by
Anthropic) and tested on the fork owner's own scanner. Please review them before relying on them.*
