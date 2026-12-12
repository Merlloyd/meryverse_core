"""Popups und Rückmeldungen (UI-Kit Phase 4, seit 0.15.0): modal, toast, Ebenen.

Die Dateien sind handgeschrieben; das Portal vendort sie nach apps/static/core/.
"""
import re
from pathlib import Path

from meryverse_core import design

ROOT = Path(__file__).resolve().parent.parent
JS = ROOT / "js"


def _lies(name):
    return (JS / name).read_text(encoding="utf-8")


def test_ebenen_reihenfolge():
    # Feedback-Knopf unter App-Dialogen, App-Dialoge unter mxhModal (Rückfrage
    # über einem Dialog), Toast und Tooltip ganz oben.
    css = design.get_tokens_css()
    werte = {k: int(v) for k, v in re.findall(r"--z-([a-z]+):\s*(\d+)", css)}
    assert werte["fab"] < werte["overlay"] < werte["modal"] < werte["menu"] < werte["toast"] < werte["tooltip"]


def test_komponenten_nutzen_die_ebenen():
    # Keine festen z-index-Zahlen mehr in den geteilten Komponenten.
    for name in ("modal.css", "feedback.css", "toast.css", "status.css", "tooltip.css", "menu.css", "datepicker.css"):
        for wert in re.findall(r"z-index\s*:\s*([^;]+);", _lies(name)):
            assert wert.strip().startswith("var(--z-"), (name, wert)


def test_modal_fokusfalle_und_rueckgabe():
    js = _lies("modal.js")
    assert "e.key !== 'Tab'" in js            # Tab wird abgefangen
    assert "ausloeser" in js                  # Fokus kehrt zum Auslöser zurück
    assert "aria-labelledby" in js
    assert ".mxh-modal-x" in _lies("modal.css")


def test_confirm_gefahr_fokussiert_abbrechen():
    assert "(opts.danger ? ab : ok).focus()" in _lies("modal.js")


def test_toast_api():
    js = _lies("toast.js")
    assert "global.mxhToast = mxhToast" in js
    assert "role', k === 'err' ? 'alert' : 'status'" in js
    css = _lies("toast.css")
    for teil in (".mxh-toast-host {", ".mxh-toast {", ".mxh-toast--err {", "--toast-unten"):
        assert teil in css, teil


def test_keine_harten_weiss_und_rottoene():
    for name in ("modal.css", "toast.css", "feedback.css", "status.css", "tooltip.css"):
        text = re.sub(r"/\*.*?\*/", "", _lies(name), flags=re.S)
        for verboten in ("#fff;", "#ef4444", "#dc2626", "color: #0c3242"):
            assert verboten not in text, (name, verboten)


def test_status_bausteine():
    css = _lies("status.css")
    for teil in (".mxh-overlay {", ".mxh-overlay[hidden]", ".mxh-dialog {", ".mxh-x {",
                 ".mxh-empty {", ".mxh-loading {", ".mxh-spinner", ".mxh-progress {",
                 ".mxh-flash--ok {", ".mxh-flash--err {", "var(--z-overlay"):
        assert teil in css, teil


def test_status_nur_mxh_klassen():
    ohne = re.sub(r"/\*.*?\*/", "", _lies("status.css"), flags=re.S)
    for m in re.finditer(r"([^{}]*)\{[^{}]*\}", ohne):
        for s in m.group(1).split(","):
            s = s.strip()
            if s and not s.startswith(("@", "to", "from")):
                assert s.startswith(".mxh-"), s


def test_tooltip():
    js = _lies("tooltip.js")
    assert "global.mxhTip" in js and "'[data-tip-t], [data-tip]'" in js
    assert "esc(titel)" in js and "esc(text)" in js        # kein HTML aus Attributen
    assert "var(--z-tooltip" in _lies("tooltip.css")


def test_fokusfalle_fuer_app_dialoge():
    # Seit 0.17.0: fokus.js (lädt auf jeder Seite) fängt Tab in jedem sichtbaren
    # .mxh-overlay, ohne dass die Apps etwas aufrufen; mxhModal hat Vorrang.
    js = _lies("fokus.js")
    assert "querySelectorAll('.mxh-overlay')" in js
    assert "MutationObserver" in js and "attributeFilter: ['hidden', 'class', 'style']" in js
    assert "getElementById('mxh-modal-root')" in js           # Vorrang mxhModal
    assert "ausloeser" in js                                  # Fokus zurück
    assert ".focus()" not in js.split("function fokusRein")[1].split("}")[0].replace("d.focus(", "")  # nie ins erste Feld


# ── Menü (UI-Kit Phase 5, seit 0.18.0) ──

def test_menu_api_und_tastatur():
    js = _lies("menu.js")
    assert "global.mxhMenu = api" in js
    for teil in ("case 'ArrowDown'", "case 'ArrowUp'", "case 'Home'", "case 'End'", "case 'ArrowRight'",
                 "case 'ArrowLeft'", "case 'Escape'", "case 'Tab'", "aria-expanded", "aria-haspopup",
                 "menuitemradio", "menuitemcheckbox", "aria-checked", "'listbox'"):
        assert teil in js, teil


def test_menu_escaped_texte():
    js = _lies("menu.js")
    assert "esc(it.label)" in js and "esc(it.hint)" in js and "esc(st.opts.title)" in js


def test_menu_css():
    css = _lies("menu.css")
    for teil in (".mxh-menu {", "var(--z-menu", ".mxh-menu--sheet", ".mxh-menu-item {", "min-height: var(--ctl-h"):
        assert teil in css, teil
    ohne = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    for m in re.finditer(r"([^{}]*)\{[^{}]*\}", ohne):
        for s in m.group(1).split(","):
            s = s.strip()
            if s and not s.startswith("@"):
                assert s.startswith(".mxh-"), s


def test_auswahl_faengt_nur_das_oeffnen_ab():
    # F8: <select class="mxh-input"> öffnet die Meryverse-Liste; das Select
    # bleibt das Feld (Klassen, Maße, Wert, change-Event unverändert).
    js = _lies("menu.js")
    assert "global.mxhAuswahl" in js
    assert "'select.mxh-input, select.mxh-modal-input, select[data-mxh-auswahl]'" in js
    for teil in ("addEventListener('mousedown'", "addEventListener('touchend'", "e.key === 'Enter'",
                 "new Event('change', { bubbles: true })", "data-mxh-nativ"):
        assert teil in js, teil


def _menu_lauf():
    import json
    import shutil
    import subprocess

    import pytest

    node = shutil.which("node")
    if not node:
        pytest.skip("node nicht verfügbar")
    res = subprocess.run([node, str(ROOT / "tests" / "js" / "menu_harness.js"), str(JS / "menu.js")],
                         capture_output=True, text=True, check=True)
    return json.loads(res.stdout)


def test_auswahl_per_finger_ohne_fokus_rueckgabe():
    # iOS Safari öffnet bei focus() auf ein <select> während einer Berührung die
    # native Auswahl: nach dem Tippen auf einen Eintrag ging sie über dem Feld
    # noch einmal auf (0.24.1). Per Finger geöffnet → kein Fokus zurück ans Select,
    # auch nicht bei Esc; Wert und Ereignisse bleiben wie gehabt.
    r = _menu_lauf()
    assert r["touchOffen"] is True
    assert r["touchWahlFokus"] == 0
    assert r["touchWert"] == {"idx": 2, "ev": ["input", "change"], "zu": True, "expanded": "false"}
    assert r["touchEscFokus"] == 0 and r["touchEscZu"] is True


def test_auswahl_maus_und_tastatur_behalten_fokus_rueckgabe():
    r = _menu_lauf()
    assert r["mausOffen"] is True and r["mausWahlFokus"] == 1 and r["mausWert"] == 1
    assert r["tastaturOffen"] is True and r["tastaturWahlFokus"] == 1
    # mxhMenu.open: Standard gibt den Fokus zurück, fokusZurueck: false nicht
    assert r["menuStandardFokus"] == 1 and r["menuOhneFokus"] == 0


# ── Datum und Uhrzeit (UI-Kit Phase 6, seit 0.21.0) ──

def test_datum_wertet_native_felder_auf():
    # F9: kein natives Datums-/Zeitfeld. Das Feld bleibt das Feld, .value bleibt ISO.
    js = _lies("datepicker.js")
    assert "global.mxhDatum" in js
    for teil in ("input[type=date], input[type=time], input[type=datetime-local]",
                 "input[data-mxh-datum], input[data-mxh-zeit], input[data-mxh-datumzeit]",
                 "data-mxh-nativ", "Object.defineProperty(inp, 'value'", "new MutationObserver",
                 "new Event('change', { bubbles: true })", "h.type = 'hidden'"):
        assert teil in js, teil


def test_datum_tastatur_touch_und_feiertage():
    js = _lies("datepicker.js")
    for teil in ("'PageUp'", "'PageDown'", "'Home'", "'End'", "'Escape'", "e.stopPropagation()",
                 "inputmode', 'none'", "aria-current', 'date'", "aria-pressed", "Fronleichnam",
                 "Allerheiligen", "(erster.getDay() + 6) % 7"):
        assert teil in js, teil
    # iPhone-Regel (Phase 5): keine Reaktion auf Hover im Skript
    assert "mouseover" not in js and "mouseenter" not in js


def test_datum_lesen_und_anzeige():
    js = _lies("datepicker.js")
    # 4-stelliges Jahr in der Anzeige, Tippen wie im Timetracker
    assert "m[3] + '.' + m[2] + '.' + m[1]" in js
    assert '"930"→09:30' in js


def test_datum_css():
    css = _lies("datepicker.css")
    for teil in (".mxh-dp {", "var(--z-menu", ".mxh-dp--sheet", "height: 40px", "input.mxh-dp-feld",
                 '.mxh-dp-tag[aria-pressed="true"]'):
        assert teil in css, teil
    for zeile in css.splitlines():
        s = zeile.strip()
        if s.endswith("{") and not s.startswith("@"):
            for sel in s[:-1].split(","):
                sel = sel.strip()
                assert sel.startswith(".mxh-") or sel.startswith("input.mxh-dp-feld"), sel


def _toast_lauf():
    import json
    import shutil
    import subprocess

    import pytest

    node = shutil.which("node")
    if not node:
        pytest.skip("node nicht verfügbar")
    res = subprocess.run([node, str(ROOT / "tests" / "js" / "toast_harness.js"), str(JS / "toast.js")],
                         capture_output=True, text=True, check=True)
    return json.loads(res.stdout)


def test_toast_option_aktion_vorhanden():
    js = _lies("toast.js")
    assert "opts.aktion" in js and "aktion" in js.split("(function")[0]
    css = _lies("toast.css")
    for teil in (".mxh-toast--aktion", ".mxh-toast-text", ".mxh-toast-aktionen", "min-height: 44px",
                 "flex-wrap: wrap", "gap: 6px 12px", "text-align: left"):
        assert teil in css, teil
    # only token colours: no hex colours in the new rules
    neu = css.split("/* Mit Aktion")[1]
    assert "#" not in neu and "rgb" not in neu


def test_toast_aktion_struktur_und_klick():
    r = _toast_lauf()
    s = r["struct"]
    assert s["text"] == "Gelöscht" and s["n"] == 2
    assert s["tags"] == ["button", "button"] and s["types"] == ["button", "button"]
    assert s["c0"] == "mxh-btn mxh-btn--primary" and s["c1"] == "mxh-btn mxh-btn--ghost"
    assert s["role"] == "status" and r["errRole"] == "alert" and r["singleBtn"] == 1
    assert r["textKlickSchliesst"] is False
    assert r["knopfKlick"] == {"calls": 1, "ev": 1, "weg": True}


def test_toast_timer_pausiert_bei_maus_und_fokus():
    r = _toast_lauf()
    assert r["mausPause"] and r["mausNochDa"] and r["mausWeg"]
    assert r["touchWeg"]
    assert r["fokusPause"] and r["fokusNochDa"] and r["fokusWeg"]


def test_toast_ohne_aktion_unveraendert():
    r = _toast_lauf()
    assert r["plain"] == {"txt": "Plain", "kids": 0, "cls": "mxh-toast mxh-toast--ok is-sichtbar"}
    assert r["plainKlick"] is True
