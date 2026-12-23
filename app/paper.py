"""
Papiersensor des ePhoto Z300 abfragen — für den automatischen Scanstart.

Register 0x101, Bit 0x08 (DOCSENSOR): gesetzt = kein Papier.  Gelesen wird mit
einem einzelnen Vendor-Control-Transfer (dasselbe Protokoll wie sane/ephoto.c);
das Interface wird dabei nicht beansprucht, scanimage kann das Gerät also
jederzeit öffnen.  Während eines Scans ruht die Abfrage trotzdem, damit sie
nicht zwischen die Transfers des Backends gerät.
"""
import threading
import time

from i18n import _

VID, PID = 0x07B3, 0x143D
REG_STATUS, DOCSENSOR = 0x101, 0x08

# Status LED: yellow after power-on, blue once a driver has set the scanner up.  The Windows
# driver does that as soon as its software opens; the backend only at the first scan.  So the
# app writes the GPIO block of the backend's init table (same values, same order) when it finds
# a scanner that is still in its power-on state.  Without 0x34..0x36 (zero after power-on) the
# ready-LED bit in 0x32 does nothing.  Tested on one Z300, 2026-12-24.
V_WREG = 0x83
STATUS_POWER_ON = 0x48          # REG_STATUS before any driver has initialised the scanner
GPIO_INIT = ((0x31, 0x00), (0x32, 0x02), (0x33, 0x0C), (0x34, 0x80),
             (0x35, 0x0F), (0x36, 0x0C), (0x37, 0x00), (0x38, 0xC0))
LIGHT_CHECK = 2.0               # seconds between looks for a (re)connected scanner


class PaperWatcher:
    """Meldet über `on_paper()`, sobald ein Blatt `settle` Sekunden stabil eingelegt ist.

    Danach ruht er, bis das Blatt wieder heraus ist — ein Foto löst nur einen
    Scan aus.  `on_state(text)` beschreibt den Zustand für die Oberfläche.
    """

    def __init__(self, on_paper, on_state, interval=0.15, settle=0.8):
        self.on_paper, self.on_state = on_paper, on_state
        self.interval, self.settle = interval, settle
        self._armed = False
        self._paused = False
        self._wait_for_removal = False
        self._dev = None
        self._seen = None            # (bus, address) of the scanner the LED was handled for
        self._light_next = 0.0
        self._lock = threading.Lock()
        threading.Thread(target=self._run, daemon=True).start()

    # ---- Steuerung (aus dem GTK-Thread) ------------------------------------
    def set_armed(self, on):
        with self._lock:
            self._armed = on
            # liegt beim Einschalten schon ein Blatt im Einzug, zählt es als neu
            self._wait_for_removal = False

    def pause(self):
        """Vor dem Scan: Gerät freigeben und nicht mehr abfragen."""
        with self._lock:
            self._paused = True
            self._close()

    def resume(self, wait_for_removal=True):
        """Nach dem Scan: erst wieder auslösen, wenn das Blatt heraus ist."""
        with self._lock:
            self._paused = False
            self._wait_for_removal = wait_for_removal

    # ---- Abfrage ----------------------------------------------------------------
    def _open(self):
        import usb.core
        self._dev = usb.core.find(idVendor=VID, idProduct=PID)
        return self._dev is not None

    def _close(self):
        if self._dev is not None:
            try:
                import usb.util
                usb.util.dispose_resources(self._dev)
            except Exception:  # noqa: BLE001
                pass
        self._dev = None

    def _read_status(self):
        r = REG_STATUS
        b = bytes(self._dev.ctrl_transfer(0xC0, 0x04, 0x8E | (r & 0x100), ((r & 0xFF) << 8) | 0x22, 2, 500))
        if len(b) != 2 or b[1] != 0x55:
            raise IOError(f"unerwartete Antwort {b.hex()}")
        return b[0]

    def _paper_present(self):
        return not (self._read_status() & DOCSENSOR)

    def _light(self):
        """Turn the LED blue once per connected scanner, if it is still in its power-on state.
        Runs in the polling thread with the lock held, never during a scan."""
        now = time.monotonic()
        if now < self._light_next:
            return
        self._light_next = now + LIGHT_CHECK
        import usb.core
        dev = usb.core.find(idVendor=VID, idProduct=PID)
        if dev is None:
            self._seen = None
            self._close()
            return
        where = (dev.bus, dev.address)
        if where == self._seen:
            return
        try:
            self._close()            # a handle from before a replug points at the old connection
            self._dev = dev
            if self._read_status() == STATUS_POWER_ON:
                for reg, val in GPIO_INIT:
                    self._dev.ctrl_transfer(0x40, 0x04, V_WREG, 0, bytes([reg, val]), 500)
            self._seen = where
        except Exception:  # noqa: BLE001  (busy, unplugged: try again later)
            self._close()

    def _run(self):
        since = None
        last_state = None

        def state(text):
            nonlocal last_state
            if text != last_state:
                last_state = text
                self.on_state(text)

        while True:
            time.sleep(self.interval)
            with self._lock:
                armed, paused = self._armed, self._paused
                if not paused:
                    self._light()
                if not armed or paused:
                    since = None
                    if not armed:
                        self._close()
                        state(None)
                    continue
                try:
                    if self._dev is None and not self._open():
                        state(_("Scanner not found"))
                        time.sleep(1.5)
                        continue
                    present = self._paper_present()
                except Exception:  # noqa: BLE001  (abgezogen, belegt, Rechte)
                    self._close()
                    state(_("Scanner not reachable"))
                    time.sleep(1.5)
                    continue
                if self._wait_for_removal:
                    if present:
                        state(_("Remove the photo …"))
                        continue
                    self._wait_for_removal = False
                if not present:
                    since = None
                    state(_("Waiting for photo …"))
                    continue
                if since is None:
                    since = time.monotonic()
                    state(_("Photo detected …"))
                    continue
                if time.monotonic() - since < self.settle:
                    continue
                # auslösen: bis zum resume() ruhen
                since = None
                self._paused = True
                self._close()
            state(_("Scanning …"))
            self.on_paper()
