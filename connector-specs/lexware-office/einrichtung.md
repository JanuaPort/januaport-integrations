# Lexware Office anbinden

Einrichtungsanleitung für die Vorlage `lexware-office`: Belege, Rechnungen und Kontakte in Lexware Office lesen, Belegdateien ablegen oder an einen Beleg hängen sowie Kunden und Verkaufsrechnungen anlegen, mit einem API-Schlüssel, der nur die Bereiche der freigegebenen Werkzeuge trägt.

## Voraussetzungen auf der Gegenseite

- **Lexware Office in der Version XL.** Laut Hersteller steht die Public API ab dieser Version bereit; ihre Nutzung kostet nichts extra.
- **Wer den Account verwaltet und API-Schlüssel anlegen darf.** Wer das genau sein muss, nennt die Hersteller-Doku nicht: **offen**, im Account klären.
- **Eine Entscheidung, ob Lesen und Schreiben getrennt laufen.** Ein Schlüssel gilt für den ganzen Account; die Rechte des Schlüssels sind der einzige Schutz auf der Gegenseite (siehe unten).
- **Der Datenschutz ist geklärt.** Kontakte und Belege tragen Namen, Adressen und Beträge; bei Privatkunden sind sie personenbezogen. Der Betreiber ist Verantwortlicher, JanuaPort bewertet das nicht für ihn.
- **Eine laufende JanuaPort-Anlage** mit Admin-MCP, in der die Vorlage im Katalog steht (`admin_list_catalog`).

## Was angelegt wird

1. **Ein API-Schlüssel mit individuellen Berechtigungen** statt „alle Berechtigungen". Lexware erlaubt mehrere Schlüssel je Account und die Wahl der Bereiche je Schlüssel. Gewählt werden nur die Bereiche, die die freigegebenen Werkzeuge brauchen; ein fehlender Bereich antwortet mit 403. **Ein Schlüssel kann seine Bereiche nachträglich nicht ändern;** wer andere braucht, legt einen neuen Schlüssel an. Ein vor einer neuen Schnittstelle angelegter Schlüssel bekommt deren Bereich nicht. Die Namen der Bereiche je Schnittstelle nennt die öffentliche Doku nicht: **offen**, im Dialog des Accounts ablesen.
2. **Eine JanuaPort-Integration aus der Vorlage.** Die Basisadresse ist fest; es gibt keine Instanzwerte. Die Werkzeuge:

   | Werkzeug | Art | Zweck |
   |---|---|---|
   | `list_vouchers` | lesend | Belegindex nach Typ und Status (beide Pflicht), Datum, Seite |
   | `get_voucher` | lesend | ein Einkaufsbeleg mit Positionen und der Liste `files` |
   | `get_invoice` | lesend | eine Verkaufsrechnung |
   | `list_contacts` | lesend | Kontakte nach Name oder E-Mail (mindestens drei Zeichen) |
   | `upload_voucher_file` | schreibend | Datei in den Belegeingang (neuer, ungebuchter Beleg) |
   | `attach_file_to_voucher` | schreibend | Datei an einen bestehenden Beleg hängen (leere `files`) |
   | `create_contact` | schreibend | Kunden anlegen (Firma oder Person, Rechnungsadresse) |
   | `create_invoice` | schreibend | festgeschriebene Verkaufsrechnung mit bis zu drei Positionen |

   Die vier schreibenden Werkzeuge brauchen je ihr **eigenes Recht** (`admin_set_team_scopes`); ein Recht auf die ganze Integration gibt sie nicht frei. Wer nur liest, legt die Integration ohne sie an. Soll ein Team lesen und ein anderes schreiben, entstehen zwei Schlüssel mit je eigenem Credential und zwei Integrationen (`admin_create_integration` mit eigenem Namen).

**Nicht vergeben werden:** Rechte auf Bereiche, die kein freigegebenes Werkzeug braucht, und der Schlüssel „alle Berechtigungen".

## Welche Werte JanuaPort braucht

Vorlagen: `lexware-office` (3.x)

| Wert | Geheim? | Woher | Wohin |
|---|---|---|---|
| **API-Schlüssel** | **ja** | Verwaltung der Public API im Account, einmal sichtbar | **nur** in den Vault, Name `lexware` |

Weitere Werte gibt es nicht; die Adresse `https://api.lexware.io` steht fest in der Vorlage. Eine KI legt die Integration mit `admin_create_integration` an (Vorlage `lexware-office`, die gewünschten Lese- und Schreibwerkzeuge getrennt, Credential `lexware`). Für eine zweite Integration mit anderem Schlüssel nimmt sie einen eigenen Credential-Namen.

**Den API-Schlüssel gibt ausschließlich ein Mensch ein**, über die Admin-GUI, die REST-Schnittstelle oder die Kommandozeile (`jnpt credential set --name lexware`, Wert über die Standardeingabe). Die KI fragt nie danach und schreibt ihn nirgends hin. Sie kann mit `admin_prepare_credential` nur die leere Stelle im Vault anlegen.

## Prüfen

1. `admin_check_connector` für die neue Integration. Die Vorlage markiert keine eigene Probe; die vierte Stufe wählt das erste lesende Werkzeug ohne Pflichtparameter und ruft damit `list_contacts` auf. Sie belegt, dass Schlüssel und Bereich Kontakte lesen dürfen, nicht die übrigen Bereiche.
2. **Gegenprobe je Bereich:** `list_vouchers` mit Typ und Status (beide Pflicht, ein Status je Aufruf) und `get_invoice` mit einer ID aus dieser Liste; ein 403 benennt den fehlenden Bereich des Schlüssels.
3. Schreibende Werkzeuge nur mit einem Testkontakt und nur einmal erproben: Weder `create_contact` noch `create_invoice` noch die Dateiwerkzeuge sind wiederholbar, ein zweiter Aufruf legt einen zweiten Datensatz an.
4. Erst danach vergibt der Mensch die Lese-Berechtigung und, getrennt, jede Schreibberechtigung (`admin_set_team_scopes`).

| Meldung | Meist die Ursache |
|---|---|
| HTTP 401 | Schlüssel falsch, gelöscht oder abgelaufen. |
| HTTP 403 | Dem Schlüssel fehlt der Bereich für diese Schnittstelle. |
| HTTP 400 | Bei `get_voucher` eine ID, die kein Einkaufsbeleg ist; bei `list_vouchers` mehrere Status in einem Aufruf; bei `create_contact` Firma und Person zugleich oder keines von beiden. |
| HTTP 406 | Lexware lehnt eine Rechnung ab, etwa ohne `payment_term_label`. |
| HTTP 429 | Mehr als zwei Anfragen je Sekunde; Lexware führt den Aufruf dann nicht aus, JanuaPort wiederholt bewusst nicht. |

Belegt: `create_contact` und `create_invoice` laufen live, `upload_voucher_file` ist im Produktiveinsatz. **`attach_file_to_voucher` hat keinen Live-Beleg.**

## Grenzen und Datenschutz

- **`create_invoice` ist endgültig.** Die Rechnung entsteht festgeschrieben; Lexware vergibt die Nummer, und Status und Inhalt lassen sich über die Schnittstelle nicht mehr ändern (eine Korrektur ist eine Gutschrift in Lexware). Es gibt weder Versand noch Zahlung, keinen Idempotenzschlüssel (ein wiederholter Aufruf, auch nach Zeitüberschreitung, legt eine zweite Rechnung an) und keinen PDF-Abruf. Bis zu drei Positionen, Steuerart netto, Leistungszeitraum Pflicht; Reverse Charge und steuerfreie EU-Fälle gehören nicht dazu. Vor einer Wiederholung prüft die KI mit `list_vouchers` (Typ `invoice`), ob die Rechnung existiert.
- **Dateien:** höchstens 5 MB, als PDF, Bild oder XML; Wiederholen kann eine zweite Kopie erzeugen. Der Belegeingang nimmt nur ungebuchte Belege, `attach_file_to_voucher` nur bestehende. Eine Zuordnung zu einer Banktransaktion bietet die Schnittstelle nicht.
- **Typ-spezifische Abrufe:** `get_voucher` kennt nur Einkaufsbelege, `get_invoice` nur Verkaufsrechnungen; für Gutschriften, Angebote und Lieferscheine gibt es keinen Detail-Abruf, nur den Eintrag im Index. Eine Suche nach „Beleg ohne Datei" gibt es nicht; die KI blättert und liest `files` je Beleg.
- **Personenbezug:** Kontakte, Belege und Rechnungen tragen Namen, Adressen, Beträge. Im Audit stehen Firmenname, USt-IdNr., Namen, Adresse, E-Mail, Texte, Positionsnamen, Suchfilter und Dateinamen geschwärzt; Beträge, Mengen, Steuersätze und Daten bleiben sichtbar. Die Pseudonymisierung ist nicht vorbelegt; der Betreiber entscheidet. Die Filter gelten nur auf dem Weg durch JanuaPort.
- **Der Schlüssel läuft nach höchstens 24 Monaten ab;** Lexware deaktiviert und löscht ihn dann. **Erneuern** heißt: in der Verwaltung der Public API des Accounts einen neuen Schlüssel mit denselben Bereichen anlegen, den alten löschen. Ein Mensch ersetzt dann das Credential `lexware` durch den neuen Wert, mit neuem Ablaufdatum im Kalender (Admin-GUI unter Credentials, REST oder `jnpt credential set --name lexware`), danach `admin_check_connector`.
- **Drosselung:** zwei Anfragen je Sekunde für alle Schnittstellen zusammen, darüber 429; JanuaPort hält 500 Millisekunden Abstand.

## Quellen

- https://developers.lexware.io/docs/
- https://help.lexware.de/de-form/articles/9263622-alles-rund-um-public-api
- https://www.lexware.de/partner/public-api/

Geprüft am: 2026-12-02
