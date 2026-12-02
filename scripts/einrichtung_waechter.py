#!/usr/bin/env python3
"""Wächter über die Einrichtungsanleitungen unter connector-specs/<schluessel>/einrichtung.md.

Die Regeln und Muster stammen aus dem Kern (cmd/jnpt/connector_anleitung_test.go und
cmd/jnpt-docs/scrub_test.go) und gelten hier mit derselben Bedeutung. Nicht übernommen ist die
Prüfung der admin_-Werkzeugnamen und von admin_get_doc id=: Die Werkzeugliste gibt es in diesem
Repo nicht, das prüft der Kern.

Das CI-Protokoll ist öffentlich: Eine Meldung nennt Datei und Regel, nie den getroffenen Wert.
Nur die Python-Standardbibliothek.
"""

import re
import sys
from pathlib import Path

ABSCHNITTE = (
    "Voraussetzungen auf der Gegenseite",
    "Was angelegt wird",
    "Welche Werte JanuaPort braucht",
    "Prüfen",
    "Grenzen und Datenschutz",
    "Quellen",
)
WERTE_ABSCHNITT = ABSCHNITTE[2]

MELDUNG_ABSCHNITTE = "Abschnitte: erwartet werden genau die sechs H2 in fester Reihenfolge"
MELDUNG_TICKET = "Scrub: Ticketverweis"
MELDUNG_IPV4 = "Scrub: IP-Adresse"
MELDUNG_EMAIL = "Scrub: E-Mail-Adresse"
MELDUNG_GUID = "Scrub: GUID außer der Null-GUID"
MELDUNG_TSNET = "Scrub: Tailnet-Host (.ts.net)"
MELDUNG_TOKEN = "Scrub: Token- oder Schlüsselwert"
MELDUNG_KLICK = "das Wort „klick“ (Heuristik gegen Klickpfade)"
MELDUNG_GEPRUEFT = "Quellen: die Zeile „Geprüft am: JJJJ-MM-TT“ fehlt"
MELDUNG_VORLAGENZEILE = "Abschnitt 3: die erste Zeile ist keine Zeile „Vorlagen: `name` (N.x)“"
MELDUNG_VORLAGE_OHNE_SPEC = "Abschnitt 3: nennt eine Vorlage, zu der es hier keine Spec gibt"
MELDUNG_SPEC_OHNE_ANLEITUNG = "Spec ohne Einrichtungsanleitung (connector-specs/<schluessel>/einrichtung.md)"
MELDUNG_SPEC_MEHRFACH = "Spec wird von mehreren Einrichtungsanleitungen genannt"
MELDUNG_SPEC_OHNE_NAME = "Spec ohne lesbare Zeile „name:“"

# Scrub-Muster wörtlich aus dem Kern. re.ASCII, weil \d und \b in Go ASCII-only sind.
NULL_GUID = "00000000-0000-0000-0000-000000000000"
BEISPIEL_DOMAINS = ("example.com", "example.org", "example.net")
RE_TICKET = re.compile(r"#\d{2,4}\b", re.ASCII)
RE_IPV4 = re.compile(r"\b(25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)(\.(25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)){3}\b", re.ASCII)
RE_EMAIL = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b", re.ASCII)
RE_GUID = re.compile(r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b", re.ASCII)
RE_TSNET = re.compile(r"\b[A-Za-z0-9-]+\.ts\.net\b", re.ASCII)
RE_TOKEN = tuple(
    re.compile(muster, re.ASCII)
    for muster in (
        r"-----BEGIN [A-Z ]+-----",
        r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b",
        r"\bBearer [A-Za-z0-9._-]{20,}\b",
    )
)

RE_GEPRUEFT = re.compile(r"^Geprüft am: \d{4}-\d{2}-\d{2}\s*$", re.MULTILINE)
RE_H2 = re.compile(r"^## (.+?)\s*$")
RE_ZAUN = re.compile(r"^\s{0,3}(`{3,}|~{3,})")
RE_VORLAGE = re.compile(r"`([a-z0-9][a-z0-9-]*)` \((\d+)\.x\)", re.ASCII)
RE_SPEC_NAME = re.compile(r'^name:\s*"?([^"\s#]+)"?\s*$', re.MULTILINE)

SPECS_VERZEICHNIS = "connector-specs"
ANLEITUNG_DATEI = "einrichtung.md"


def _zeilen(text):
    return text.replace("\r\n", "\n").split("\n")


def _h2_abschnitte(text):
    """Liefert (Überschrift, Zeilen bis zum nächsten H2) je H2; Zäune (``` und ~~~) bleiben Text."""
    abschnitte, im_zaun = [], None
    for zeile in _zeilen(text):
        zaun = RE_ZAUN.match(zeile)
        if zaun:
            zeichen = zaun.group(1)[0]
            im_zaun = None if im_zaun == zeichen else (im_zaun or zeichen)
        treffer = None if im_zaun or zaun else RE_H2.match(zeile)
        if treffer:
            abschnitte.append((treffer.group(1), []))
        elif abschnitte:
            abschnitte[-1][1].append(zeile)
    return abschnitte


def scrub_funde(text):
    """Die Scrub-Meldungen für text, ohne Ausnahmeliste außer der Null-GUID und den Beispieldomains."""
    funde = []
    if RE_TICKET.search(text):
        funde.append(MELDUNG_TICKET)
    if RE_IPV4.search(text):
        funde.append(MELDUNG_IPV4)
    if any(m.rsplit("@", 1)[1].lower() not in BEISPIEL_DOMAINS for m in RE_EMAIL.findall(text)):
        funde.append(MELDUNG_EMAIL)
    if any(m != NULL_GUID for m in RE_GUID.findall(text)):
        funde.append(MELDUNG_GUID)
    if RE_TSNET.search(text):
        funde.append(MELDUNG_TSNET)
    if any(muster.search(text) for muster in RE_TOKEN):
        funde.append(MELDUNG_TOKEN)
    return funde


def anleitung_verstoesse(text):
    """Die Verstöße EINER Anleitung gegen die Regeln des Dokuments selbst (leer = sauber)."""
    verstoesse = []
    if tuple(name for name, _ in _h2_abschnitte(text)) != ABSCHNITTE:
        verstoesse.append(MELDUNG_ABSCHNITTE)
    verstoesse += scrub_funde(text)
    if "klick" in text.lower():
        verstoesse.append(MELDUNG_KLICK)
    if not RE_GEPRUEFT.search(text.replace("\r\n", "\n")):
        verstoesse.append(MELDUNG_GEPRUEFT)
    return verstoesse


def parse_vorlagen_zeile(zeile):
    """Liest „Vorlagen: `name` (N.x)[, `name` (N.x)…]“; alles andere ergibt None."""
    rest = zeile.strip()
    if not rest.startswith("Vorlagen: "):
        return None
    vorlagen = []
    for teil in rest[len("Vorlagen: "):].split(", "):
        treffer = RE_VORLAGE.fullmatch(teil.strip())
        if not treffer:
            return None
        vorlagen.append((treffer.group(1), int(treffer.group(2))))
    return vorlagen or None


def vorlagen_der_anleitung(text):
    """Die Vorlagen aus der ersten nicht leeren Zeile von Abschnitt 3, oder None, wenn sie nicht lesbar ist."""
    for name, zeilen in _h2_abschnitte(text):
        if name == WERTE_ABSCHNITT:
            erste = next((z.strip() for z in zeilen if z.strip()), "")
            return parse_vorlagen_zeile(erste)
    return None


def spec_name(text):
    treffer = RE_SPEC_NAME.search(text.replace("\r\n", "\n"))
    return treffer.group(1) if treffer else None


def _lies(pfad):
    return pfad.read_text(encoding="utf-8")


def pruefe(wurzel):
    """Prüft connector-specs/ unter wurzel; liefert die Meldungen „Datei: Regel“, sortiert und stabil."""
    verz = Path(wurzel) / SPECS_VERZEICHNIS
    meldungen, spec_pfade, nennungen = [], {}, {}

    def rel(pfad):
        return pfad.relative_to(wurzel).as_posix()

    for pfad in sorted(verz.glob("*.yaml")):
        name = spec_name(_lies(pfad))
        if name is None:
            meldungen.append(f"{rel(pfad)}: {MELDUNG_SPEC_OHNE_NAME}")
        else:
            spec_pfade[name] = pfad

    for pfad in sorted(verz.glob(f"*/{ANLEITUNG_DATEI}")):
        text = _lies(pfad)
        meldungen += [f"{rel(pfad)}: {v}" for v in anleitung_verstoesse(text)]
        vorlagen = vorlagen_der_anleitung(text)
        if vorlagen is None:
            meldungen.append(f"{rel(pfad)}: {MELDUNG_VORLAGENZEILE}")
            continue
        for name, _ in vorlagen:
            nennungen.setdefault(name, []).append(pfad)
            if name not in spec_pfade:
                meldungen.append(f"{rel(pfad)}: {MELDUNG_VORLAGE_OHNE_SPEC}")

    for name, pfad in sorted(spec_pfade.items(), key=lambda e: e[1]):
        if not nennungen.get(name):
            meldungen.append(f"{rel(pfad)}: {MELDUNG_SPEC_OHNE_ANLEITUNG}")
        elif len(nennungen[name]) > 1:
            meldungen.append(f"{rel(pfad)}: {MELDUNG_SPEC_MEHRFACH}")
    return meldungen


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    wurzel = Path(argv[0]) if argv else Path(__file__).resolve().parent.parent
    if not (wurzel / SPECS_VERZEICHNIS).is_dir():
        print(f"Verzeichnis {SPECS_VERZEICHNIS}/ nicht gefunden")
        return 2
    meldungen = pruefe(wurzel)
    for meldung in meldungen:
        print(meldung)
    if meldungen:
        print(f"Einrichtungsanleitungen: {len(meldungen)} Verstoß/Verstöße")
        return 1
    print("Einrichtungsanleitungen: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
