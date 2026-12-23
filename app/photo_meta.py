"""
Photo details for ePhoto Scan: date taken and description, written into saved files.

The date is typed as the user knows it: a year (1978), month and year (06.1978,
1978-06) or a full date (15.06.1978, 1978-06-15).  The file formats need a full
date, so missing month/day become 1, and the time is set to noon so that a
photo manager that converts time zones does not move the photo into the
previous day or year.

JPEG and PNG get standard EXIF fields (ImageDescription, DateTimeOriginal).
TIFF gets the same fields as plain TIFF tags in the main directory, because this
Pillow version cannot write the EXIF sub-directory together with compression.
The description is stored as UTF-8, which exiftool, exiv2 and photo managers read.
"""
import re
from datetime import date

from PIL import Image

SOFTWARE = "ePhoto Scan"

TAG_DESCRIPTION = 0x010E        # ImageDescription
TAG_SOFTWARE = 0x0131           # Software
TAG_DATETIME = 0x0132           # DateTime (TIFF: also read as a fallback for the date taken)
TAG_EXIF_IFD = 0x8769           # pointer to the EXIF sub-directory
TAG_DATE_ORIGINAL = 0x9003      # DateTimeOriginal (date taken)

_PATTERNS = (                   # (regex, group order) -> year, month, day
    (re.compile(r"(\d{4})"), "y"),
    (re.compile(r"(\d{4})-(\d{1,2})"), "ym"),
    (re.compile(r"(\d{4})-(\d{1,2})-(\d{1,2})"), "ymd"),
    (re.compile(r"(\d{1,2})[./](\d{4})"), "my"),
    (re.compile(r"(\d{1,2})[./](\d{1,2})[./](\d{4})"), "dmy"),
)


def empty():
    return {"date": "", "description": ""}


def parse_date(text):
    """Typed date -> EXIF date string ("1978:06:15 12:00:00"), or None if empty.
    Raises ValueError if the text is not a date in one of the accepted forms."""
    text = (text or "").strip()
    if not text:
        return None
    for rx, order in _PATTERNS:
        m = rx.fullmatch(text)
        if m:
            parts = dict(zip(order, map(int, m.groups())))
            d = date(parts["y"], parts.get("m", 1), parts.get("d", 1))   # ValueError if impossible
            if d.year < 1800 or d > date.today():
                raise ValueError(text)
            return d.strftime("%Y:%m:%d 12:00:00")
    raise ValueError(text)


def is_valid_date(text):
    try:
        parse_date(text)
        return True
    except ValueError:
        return False


def _fields(meta):
    meta = meta or {}
    when = parse_date(meta.get("date", ""))
    desc = (meta.get("description") or "").strip()
    return when, desc


def exif_for(meta):
    """EXIF block for JPEG and PNG."""
    when, desc = _fields(meta)
    ex = Image.Exif()
    ex[TAG_SOFTWARE] = SOFTWARE
    if desc:
        ex[TAG_DESCRIPTION] = desc.encode("utf-8")
    if when:
        ex[TAG_EXIF_IFD] = {TAG_DATE_ORIGINAL: when}
    return ex


def tiffinfo_for(meta):
    """Tags for TIFF (main directory)."""
    when, desc = _fields(meta)
    info = {TAG_SOFTWARE: SOFTWARE}
    if desc:
        info[TAG_DESCRIPTION] = desc.encode("utf-8")
    if when:
        info[TAG_DATE_ORIGINAL] = when
        info[TAG_DATETIME] = when
    return info


def _text(v):
    if isinstance(v, bytes):
        v = v.decode("utf-8", "replace")
    elif isinstance(v, str):
        try:                     # Pillow reads UTF-8 bytes as Latin-1
            v = v.encode("latin-1").decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            pass
    return (v or "").strip("\x00 ") if isinstance(v, str) else ""


def read_from(im):
    """Date taken and description of an opened image, or None if it has neither."""
    try:
        ex = im.getexif()
        desc = _text(ex.get(TAG_DESCRIPTION))
        when = ex.get_ifd(TAG_EXIF_IFD).get(TAG_DATE_ORIGINAL) or ex.get(TAG_DATE_ORIGINAL)
    except Exception:  # noqa: BLE001 — broken metadata must not stop opening the image
        return None
    when = _text(when)
    m = re.match(r"(\d{4}):(\d{2}):(\d{2})", when)
    shown = f"{m.group(3)}.{m.group(2)}.{m.group(1)}" if m else ""
    if not (desc or shown):
        return None
    return {"date": shown, "description": desc}
