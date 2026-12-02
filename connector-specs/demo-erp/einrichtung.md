# Demo-ERP anbinden

Einrichtungsanleitung für die Vorlage `demo-erp`: ein erfundenes Mini-ERP mit festen Rechnungen und Kontoumsätzen, um den ganzen JanuaPort-Weg ohne echtes System durchzuspielen (Zugangsdaten im Vault, Prüfung, Rechte, Aufruf, Audit). Gegenseite ist die mitgelieferte Demo-Anlage, kein Fremdanbieter.

## Voraussetzungen auf der Gegenseite

- **Ein laufendes Demo-ERP.** Es ist ein kleines eigenständiges Programm aus dem JanuaPort-Quellcode und läuft nicht von selbst mit der Anlage: Ein Mensch startet es mit Go (`go run` auf das Demo-ERP-Paket). Es hört standardmäßig auf Port 9494 und hat keine Datenbank; jeder Start liefert dieselben Daten.
- **Erreichbarkeit.** Die Vorlage zeigt fest auf `http://localhost:9494`. Läuft JanuaPort selbst im Container und das Demo-ERP auf dem Rechner daneben, ist `localhost` aus Sicht des Containers falsch (unter Docker Desktop etwa `host.docker.internal`).
- **Eine laufende JanuaPort-Anlage** mit Admin-MCP, in der die Vorlage im Katalog steht (`admin_list_catalog`).

## Was angelegt wird

Es entsteht nur eine JanuaPort-Integration aus der Vorlage; auf der Gegenseite wird nichts angelegt, denn das Demo-ERP kennt keine Benutzer und Rechte, nur einen festen Schlüssel.

Die Integration hat zwei Werkzeuge, beide lesend (es gibt kein schreibendes):

| Werkzeug | Zweck | Recht auf der Gegenseite |
|---|---|---|
| `list_invoices` | Rechnungen mit Nummer, Kunde, Betrag, Datum und Status; optional `status` (`open` oder `paid`). Prüfaufruf | der Demo-Schlüssel |
| `list_transactions` | Kontoumsätze mit Datum, Betrag, Verwendungszweck und Gegenkonto; optional `from` (`JJJJ-MM-TT`, einschließlich) | der Demo-Schlüssel |

Die Daten erzählen eine Abgleich-Geschichte: Manche Rechnungen stehen im ERP noch als offen, obwohl das Geld auf dem Konto ist; eine Zahlung deckt nur einen Teil; eine Buchung hat keinen Rechnungsbezug. Die Rechnungsnummer steht im Verwendungszweck in verschiedenen Schreibweisen, die KI muss sie im Text finden. Ein Beispiel für einen Auftrag: „Welche offenen Rechnungen sind laut Kontoumsätzen schon bezahlt?“

## Welche Werte JanuaPort braucht

Vorlagen: `demo-erp` (1.x)

| Wert | Geheim? | Woher | Wohin |
|---|---|---|---|
| Demo-Schlüssel | **bewusst nein** | Standardwert des Demo-ERP (Startoption `--api-key`, Umgebungsvariable `DEMO_ERP_API_KEY`) | Vault, Name `demo-erp` |

Die Adresse ist in der Vorlage fest; für eine andere (siehe Voraussetzungen) passt ein Mensch die Spec-Datei an und lädt sie über die Kommandozeile. Eine KI legt die Integration mit `admin_create_integration` an (Vorlage `demo-erp`, die beiden Lese-Werkzeuge, `credential` `demo-erp`).

Der Demo-Schlüssel ist kein Geheimnis, weil das Demo-ERP nur erfundene Daten liefert; er zeigt nur den Weg über den Vault. Trotzdem geht der Weg dorthin wie bei jedem Schlüssel: Ein Mensch gibt ihn ein, über die Admin-GUI, die REST-Schnittstelle oder die Kommandozeile (`jnpt credential set --name demo-erp`, Wert über die Standardeingabe). Die KI fragt nie danach; sie kann mit `admin_prepare_credential` nur die leere Stelle anlegen.

## Prüfen

1. `admin_check_connector` für die neue Integration. Die vierte Stufe ruft `list_invoices` wirklich auf; sie belegt Erreichbarkeit und Schlüssel.
2. **Gegenprobe:** `list_invoices` mit `status` `paid` liefert nur bezahlte, mit `open` nur offene Rechnungen.
3. Erst danach vergibt der Mensch die Rechte (`admin_set_team_scopes`).

| Meldung | Meist die Ursache |
|---|---|
| Verbindung abgelehnt oder Zeitüberschreitung (Frist 10 Sekunden) | Das Demo-ERP läuft nicht, oder `localhost` zeigt aus dem Container ins Leere. |
| HTTP 401 | Der Schlüssel im Vault ist falsch oder fehlt; das Demo-ERP erwartet ihn nackt im Kopf `X-Api-Key`, ohne Vorsatz. |
| HTTP 400 | `status` ist nicht `open`/`paid`, oder `from` ist kein Datum im Format `JJJJ-MM-TT`. |

## Grenzen und Datenschutz

- **Nur Demonstration.** Nur lesend, feste Daten (acht Rechnungen, sechs Kontoumsätze), kein Blättern, kein Schreiben, keine weiteren Filter. Für den Betrieb mit echten Daten dient es nicht.
- **Kein Personenbezug:** Kunden, Beträge und Gegenkonten sind erfunden. Die Vorlage schwärzt deshalb keine Parameter und hat keine Pseudonymisierung.
- **Erneuerung des Schlüssels:** Er läuft nicht ab und wird nicht erneuert. Wechselt ein Mensch ihn beim Start des Demo-ERP, ersetzt der neue Wert das Credential `demo-erp` (Admin-GUI unter Zugangsdaten, REST oder `jnpt credential set --name demo-erp`), danach `admin_check_connector`.

## Quellen

- https://modelcontextprotocol.io/specification/latest
- https://januaport.ai/docs

Geprüft am: 2026-12-02
