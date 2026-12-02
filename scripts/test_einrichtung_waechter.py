"""Tests des Wächters über die Einrichtungsanleitungen (einrichtung_waechter.py).

Jede Regel hat eine Gegenprobe: Ein gutes Dokument wird gezielt verdorben und muss
genau die eine Meldung der Regel auslösen. Geheimnis- und Adress-Beispiele sind aus
Teilen zusammengesetzt, damit der Secret-Scan dieses Repos die Testdatei nicht trifft.
"""

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import einrichtung_waechter as w  # noqa: E402

NULL_GUID = "00000000-0000-0000-0000-000000000000"

GUTES_DOKUMENT = (
    "# Beispiel anbinden\n"
    "\n"
    "## Voraussetzungen auf der Gegenseite\n"
    "\n"
    "Ein Konto mit Verwaltungsrechten.\n"
    "\n"
    "## Was angelegt wird\n"
    "\n"
    "Eine Anwendung ohne Rechte.\n"
    "\n"
    "## Welche Werte JanuaPort braucht\n"
    "\n"
    "Vorlagen: `demo-erp` (1.x)\n"
    "\n"
    "Die Anwendungs-ID ist kein Geheimnis, zum Beispiel " + NULL_GUID + ".\n"
    "Das Secret gibt ein Mensch ein, nie die KI.\n"
    "\n"
    "## Prüfen\n"
    "\n"
    "Ein Testaufruf zeigt, ob die Verbindung trägt.\n"
    "\n"
    "## Grenzen und Datenschutz\n"
    "\n"
    "Die Integration liest nur.\n"
    "\n"
    "## Quellen\n"
    "\n"
    "- https://learn.example.com/seite\n"
    "\n"
    "Geprüft am: 2026-11-30\n"
)

# Teile, aus denen die Fundstellen erst im Test entstehen (siehe Modul-Docstring).
FREMDE_MAIL = "kontakt" + "@" + "firma-beispiel.de"
BEISPIEL_MAIL = "nutzer" + "@" + "example.com"
ECHTE_GUID = "3f2b8c1a-4d5e-4f60-9a7b-1c2d3e4f5a6b"
KOPFWERT = "Bearer " + "jnpt" + "_5f8a3c9e2b1d4a7f6e0c8b3a9d2f1e4c"
JWT = ".".join(["eyJhbGciOiJIUzI1NiJ9", "eyJzdWIiOiIxMjM0NTY3ODkwIn0", "c2lnbmF0dXJlMTIzNDU2Nzg"])
PEM_KOPF = "-----" + "BEGIN PRIVATE KEY" + "-----"


def ersetze(alt, neu, text=GUTES_DOKUMENT):
    assert alt in text, f"Testfehler: {alt!r} steht nicht im Muster-Dokument"
    return text.replace(alt, neu, 1)


class AnleitungVerstoesse(unittest.TestCase):
    def test_gutes_dokument_ist_sauber(self):
        self.assertEqual(w.anleitung_verstoesse(GUTES_DOKUMENT), [])

    def test_crlf_ist_egal(self):
        self.assertEqual(w.anleitung_verstoesse(GUTES_DOKUMENT.replace("\n", "\r\n")), [])

    def test_gegenproben_je_regel(self):
        vertauscht = (
            GUTES_DOKUMENT.replace("## Prüfen", "## @@")
            .replace("## Grenzen und Datenschutz", "## Prüfen")
            .replace("## @@", "## Grenzen und Datenschutz")
        )
        faelle = [
            # (Name, verdorbenes Dokument, erwartete Meldungen genau in dieser Liste)
            ("Abschnitt fehlt", ersetze("## Prüfen\n", "## Pruefen\n"), [w.MELDUNG_ABSCHNITTE]),
            ("zusätzlicher H2", GUTES_DOKUMENT + "\n## Anhang\n\nText.\n", [w.MELDUNG_ABSCHNITTE]),
            ("falsche Reihenfolge", vertauscht, [w.MELDUNG_ABSCHNITTE]),
            ("H2 im Codeblock zählt nicht",
             ersetze("Eine Anwendung ohne Rechte.\n", "Eine Anwendung ohne Rechte.\n\n```\n## Anhang\n```\n"), []),
            ("Ticketverweis", ersetze("Die Integration liest nur.", "Die Integration liest nur (siehe #1234)."),
             [w.MELDUNG_TICKET]),
            ("IPv4", ersetze("Ein Konto", "Ein Konto auf 203.0.113.42"), [w.MELDUNG_IPV4]),
            ("fremde E-Mail", ersetze("Ein Konto", "Ein Konto von " + FREMDE_MAIL), [w.MELDUNG_EMAIL]),
            ("example.com ist erlaubt", ersetze("Ein Konto", "Ein Konto wie " + BEISPIEL_MAIL), []),
            ("echte GUID", ersetze("Ein Konto", "Ein Konto " + ECHTE_GUID), [w.MELDUNG_GUID]),
            ("Tailnet-Host", ersetze("Ein Konto", "Ein Konto auf rechner.tail1a2b3c.ts.net"), [w.MELDUNG_TSNET]),
            ("PEM-Kopf", ersetze("Ein Konto", "Ein Konto " + PEM_KOPF), [w.MELDUNG_TOKEN]),
            ("JWT-artig", ersetze("Ein Konto", "Ein Konto " + JWT), [w.MELDUNG_TOKEN]),
            ("Kopfzeilenwert", ersetze("Ein Konto", "Ein Konto mit " + KOPFWERT), [w.MELDUNG_TOKEN]),
            ("Klickpfad", ersetze("Ein Konto", "Ein Klick auf Einstellungen"), [w.MELDUNG_KLICK]),
            ("Klickpfad großgeschrieben", ersetze("Ein Konto", "KLICKEN Sie"), [w.MELDUNG_KLICK]),
            ("kein Prüfdatum", ersetze("Geprüft am: 2026-11-30", "Stand: neulich"), [w.MELDUNG_GEPRUEFT]),
            ("Prüfdatum ohne Tag", ersetze("Geprüft am: 2026-11-30", "Geprüft am: 2026-11"), [w.MELDUNG_GEPRUEFT]),
            ("Prüfzeile eingerückt", ersetze("Geprüft am: 2026-11-30", "  Geprüft am: 2026-11-30"),
             [w.MELDUNG_GEPRUEFT]),
        ]
        for name, text, erwartet in faelle:
            with self.subTest(name):
                self.assertEqual(w.anleitung_verstoesse(text), erwartet)

    def test_mehrere_verstoesse_werden_alle_gemeldet(self):
        text = ersetze("Ein Konto", "Ein Klick auf 203.0.113.42")
        self.assertEqual(w.anleitung_verstoesse(text), [w.MELDUNG_IPV4, w.MELDUNG_KLICK])

    def test_meldungen_nennen_nie_den_fund(self):
        funde = [ECHTE_GUID, FREMDE_MAIL, "203.0.113.42", "rechner.tail1a2b3c.ts.net", KOPFWERT, JWT, "1234"]
        text = ersetze("Ein Konto", "Ein Konto " + " ".join(funde[:-1]) + " #" + funde[-1])
        meldungen = "\n".join(w.anleitung_verstoesse(text))
        for fund in funde:
            with self.subTest(fund=fund[:6]):
                self.assertNotIn(fund, meldungen)


class ScrubMuster(unittest.TestCase):
    def test_guid_und_tailnet(self):
        faelle = [
            ("Platzhalter " + NULL_GUID, False),
            ("Mandant " + ECHTE_GUID, True),
            ("Großbuchstaben " + ECHTE_GUID.upper(), True),
            ("neben der Null-GUID " + NULL_GUID + " und 11111111-2222-3333-4444-555555555555", True),
            ("https://<ts-hostname>.<tailnet>.ts.net/me/callback", False),
            ("https://rechner.tail1a2b3c.ts.net/", True),
        ]
        for text, fund in faelle:
            with self.subTest(text=text):
                self.assertEqual(bool(w.scrub_funde(text)), fund)

    def test_ticket_ip_mail(self):
        faelle = [
            ("siehe #12", [w.MELDUNG_TICKET]),
            ("siehe #1234", [w.MELDUNG_TICKET]),
            ("Schritt #1 und #5", []),
            ("Nummer #12345 ist zu lang für ein Ticket", []),
            ("127.0.0.1 ist auch eine Adresse", [w.MELDUNG_IPV4]),
            ("Version 1.2.3 ist keine Adresse", []),
            ("999.1.1.1 ist keine Adresse", []),
            ("Mail " + BEISPIEL_MAIL, []),
            ("Mail nutzer" + "@" + "example.org und x" + "@" + "example.net", []),
            ("Mail nutzer" + "@" + "mail.example.com", [w.MELDUNG_EMAIL]),
            ("Mail " + FREMDE_MAIL, [w.MELDUNG_EMAIL]),
        ]
        for text, erwartet in faelle:
            with self.subTest(text=text):
                self.assertEqual(w.scrub_funde(text), erwartet)

    def test_token_und_schluessel(self):
        faelle = [
            (PEM_KOPF, True),
            ("-----" + "BEGIN CERTIFICATE" + "-----", True),
            (JWT, True),
            (KOPFWERT, True),
            ("Bearer <token>", False),
            ("Bearer kurz", False),
            ("eyJ" + "zu.kurz.fuer", False),
        ]
        for text, fund in faelle:
            with self.subTest(text=text[:20]):
                self.assertEqual(w.scrub_funde(text) == [w.MELDUNG_TOKEN], fund)


class VorlagenZeile(unittest.TestCase):
    def test_parse_vorlagen_zeile(self):
        faelle = [
            ("Vorlagen: `microsoft-graph-teams` (1.x)", [("microsoft-graph-teams", 1)]),
            ("Vorlagen: `a` (2.x), `b-c` (10.x)", [("a", 2), ("b-c", 10)]),
            ("Vorlagen: `a` (1.x)  ", [("a", 1)]),
            ("Vorlage: `a` (1.x)", None),
            ("Vorlagen: a (1.x)", None),
            ("Vorlagen: `a`", None),
            ("Vorlagen: `a` (1.2.3)", None),
            ("Vorlagen: `a` (1.x) und mehr Text", None),
            ("Vorlagen: `A` (1.x)", None),
            ("Vorlagen: ", None),
            ("", None),
        ]
        for zeile, erwartet in faelle:
            with self.subTest(zeile=zeile):
                self.assertEqual(w.parse_vorlagen_zeile(zeile), erwartet)

    def test_vorlagen_der_anleitung_liest_die_erste_zeile_von_abschnitt_3(self):
        self.assertEqual(w.vorlagen_der_anleitung(GUTES_DOKUMENT), [("demo-erp", 1)])
        mit_leerzeilen = ersetze("Vorlagen: `demo-erp` (1.x)\n", "\n\nVorlagen: `a` (1.x), `b` (2.x)\n")
        self.assertEqual(w.vorlagen_der_anleitung(mit_leerzeilen), [("a", 1), ("b", 2)])
        self.assertEqual(w.vorlagen_der_anleitung(GUTES_DOKUMENT.replace("\n", "\r\n")), [("demo-erp", 1)])

    def test_vorlagen_der_anleitung_ohne_lesbare_zeile(self):
        faelle = [
            ("andere erste Zeile", ersetze("Vorlagen: `demo-erp` (1.x)", "Die Vorlage heißt demo-erp.")),
            ("Abschnitt 3 fehlt", ersetze("## Welche Werte JanuaPort braucht", "## Welche Werte")),
            ("Abschnitt 3 leer bis zum nächsten H2",
             ersetze("Vorlagen: `demo-erp` (1.x)\n", "").replace(
                 "Die Anwendungs-ID ist kein Geheimnis, zum Beispiel " + NULL_GUID + ".\n"
                 "Das Secret gibt ein Mensch ein, nie die KI.\n", "")),
        ]
        for name, text in faelle:
            with self.subTest(name):
                self.assertIsNone(w.vorlagen_der_anleitung(text))


class SpecName(unittest.TestCase):
    def test_spec_name(self):
        faelle = [
            ('# Kommentar\nname: odoo\nversion: "4.0.1"\n', "odoo"),
            ('name: "odoo"\n', "odoo"),
            ("name: demo-erp\r\nversion: \"1.0.0\"\r\n", "demo-erp"),
            ("  name: eingerueckt\n", None),
            ("# name: nur-kommentar\n", None),
            ("version: \"1.0.0\"\n", None),
        ]
        for text, erwartet in faelle:
            with self.subTest(text=text):
                self.assertEqual(w.spec_name(text), erwartet)


class Repo(unittest.TestCase):
    """Der Wächter über ein ganzes Verzeichnis: Anleitungen gegen Specs."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.wurzel = Path(tmp.name)
        self.schreibe_spec("demo-erp")
        self.schreibe_anleitung("demo-erp", GUTES_DOKUMENT)

    def schreibe_spec(self, name):
        pfad = self.wurzel / "connector-specs" / f"{name}.yaml"
        pfad.parent.mkdir(parents=True, exist_ok=True)
        pfad.write_text(f'name: {name}\nversion: "1.0.0"\n', encoding="utf-8")

    def schreibe_anleitung(self, schluessel, text):
        pfad = self.wurzel / "connector-specs" / schluessel / "einrichtung.md"
        pfad.parent.mkdir(parents=True, exist_ok=True)
        pfad.write_text(text, encoding="utf-8", newline="")

    def test_sauberes_repo(self):
        self.assertEqual(w.pruefe(self.wurzel), [])

    def test_leeres_repo_ist_sauber(self):
        with tempfile.TemporaryDirectory() as leer:
            self.assertEqual(w.pruefe(Path(leer)), [])

    def test_regelverstoss_nennt_datei_und_regel(self):
        self.schreibe_anleitung("demo-erp", ersetze("Ein Konto", "Ein Klick auf Einstellungen"))
        self.assertEqual(
            w.pruefe(self.wurzel),
            ["connector-specs/demo-erp/einrichtung.md: " + w.MELDUNG_KLICK],
        )

    def test_spec_ohne_anleitung(self):
        self.schreibe_spec("zusatz")
        self.assertEqual(
            w.pruefe(self.wurzel),
            ["connector-specs/zusatz.yaml: " + w.MELDUNG_SPEC_OHNE_ANLEITUNG],
        )

    def test_anleitung_nennt_unbekannte_vorlage(self):
        self.schreibe_anleitung("demo-erp", ersetze("`demo-erp` (1.x)", "`demo-erp` (1.x), `gibt-es-nicht` (1.x)"))
        self.assertEqual(
            w.pruefe(self.wurzel),
            ["connector-specs/demo-erp/einrichtung.md: " + w.MELDUNG_VORLAGE_OHNE_SPEC],
        )

    def test_vorlage_in_zwei_anleitungen(self):
        self.schreibe_anleitung("zweite", GUTES_DOKUMENT)
        self.assertEqual(
            w.pruefe(self.wurzel),
            ["connector-specs/demo-erp.yaml: " + w.MELDUNG_SPEC_MEHRFACH],
        )

    def test_eine_anleitung_deckt_mehrere_specs(self):
        self.schreibe_spec("demo-erp-manage")
        self.schreibe_anleitung("demo-erp", ersetze("`demo-erp` (1.x)", "`demo-erp` (1.x), `demo-erp-manage` (1.x)"))
        self.assertEqual(w.pruefe(self.wurzel), [])

    def test_unlesbare_vorlagenzeile(self):
        self.schreibe_anleitung("demo-erp", ersetze("Vorlagen: `demo-erp` (1.x)", "Die Vorlage demo-erp"))
        self.assertEqual(
            w.pruefe(self.wurzel),
            ["connector-specs/demo-erp/einrichtung.md: " + w.MELDUNG_VORLAGENZEILE,
             "connector-specs/demo-erp.yaml: " + w.MELDUNG_SPEC_OHNE_ANLEITUNG],
        )

    def test_spec_ohne_name_wird_gemeldet(self):
        (self.wurzel / "connector-specs" / "namenlos.yaml").write_text('version: "1.0.0"\n', encoding="utf-8")
        self.assertEqual(
            w.pruefe(self.wurzel),
            ["connector-specs/namenlos.yaml: " + w.MELDUNG_SPEC_OHNE_NAME],
        )

    def test_meldungen_sind_deterministisch_sortiert(self):
        self.schreibe_spec("b-spec")
        self.schreibe_spec("a-spec")
        self.assertEqual(
            w.pruefe(self.wurzel),
            ["connector-specs/a-spec.yaml: " + w.MELDUNG_SPEC_OHNE_ANLEITUNG,
             "connector-specs/b-spec.yaml: " + w.MELDUNG_SPEC_OHNE_ANLEITUNG],
        )


class Main(unittest.TestCase):
    def lauf(self, wurzel):
        ausgabe = io.StringIO()
        with contextlib.redirect_stdout(ausgabe), contextlib.redirect_stderr(ausgabe):
            code = w.main([str(wurzel)])
        return code, ausgabe.getvalue()

    def test_exit_0_bei_sauberem_repo(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "connector-specs").mkdir()
            code, ausgabe = self.lauf(tmp)
        self.assertEqual(code, 0)
        self.assertIn("ok", ausgabe)

    def test_exit_1_und_kein_fund_im_protokoll(self):
        with tempfile.TemporaryDirectory() as tmp:
            pfad = Path(tmp) / "connector-specs" / "demo-erp" / "einrichtung.md"
            pfad.parent.mkdir(parents=True)
            pfad.write_text(ersetze("Ein Konto", "Ein Konto " + ECHTE_GUID + " " + FREMDE_MAIL), encoding="utf-8")
            (Path(tmp) / "connector-specs" / "demo-erp.yaml").write_text("name: demo-erp\n", encoding="utf-8")
            code, ausgabe = self.lauf(tmp)
        self.assertEqual(code, 1)
        self.assertIn("connector-specs/demo-erp/einrichtung.md", ausgabe)
        self.assertNotIn(ECHTE_GUID, ausgabe)
        self.assertNotIn(FREMDE_MAIL, ausgabe)

    def test_ohne_connector_specs_ist_ein_fehler(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, _ = self.lauf(tmp)
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
