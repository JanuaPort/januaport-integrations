# JTL-Wawi anbinden

Einrichtungsanleitung für die Vorlage `jtl-wawi`: Artikel mit Bestand und Einkaufsdaten, Bestandsänderungen, Aufträge mit Positionen, Kunden, Lager und Lieferanten einer JTL-Wawi im eigenen Netz über die REST-API (On-Premise, Version 2.0) lesen, mit einer App-Registrierung, die nur Lese-Bereiche anfordert.

## Voraussetzungen auf der Gegenseite

- **Eine JTL-Wawi im eigenen Netz.** Die Referenz ist gegen Wawi 2.1 geschrieben; ältere Fassungen sind nicht geprüft. Die Schnittstelle ist nur im lokalen Netz erreichbar, JanuaPort läuft deshalb im Netz des Betreibers und nicht in der Cloud. Der Weg über die JTL-Cloud ist nicht Teil der Vorlage.
- **Ein Wawi-Benutzer mit Zugriff auf die Administration**, der eine API-Instanz einrichten und eine App-Registrierung freigeben darf, und ein Rechner, von dem aus die Registrierung einmal abgeschickt wird (am einfachsten der JanuaPort-Rechner).
- **Die API-Lizenz.** Nach dem Betreiber-Runbook ist die REST-API ein eigenes Modul bei JTL, das nach dem Buchen in der Wawi synchronisiert wird; ohne Lizenz antwortet die Schnittstelle mit 402. Eine Aussage der Hersteller-Seite dazu ist nicht abgerufen worden: **offen**, mit dem Kundencenter klären.
- **Der Datenschutz ist geklärt.** Kundennummer und Firmenname kommen an; bei Einzelunternehmern kann der Firmenname eine Person nennen. Der Betreiber ist Verantwortlicher, JanuaPort bewertet das nicht für ihn.
- **Eine laufende JanuaPort-Anlage** mit Admin-MCP, in der die Vorlage im Katalog steht (`admin_list_catalog`).

## Was angelegt wird

1. **Eine API-Instanz der Wawi** auf der LAN-Adresse des Wawi-Servers (nicht Loopback, nicht „alle Adressen"), mit Port, Mandant und als Dienst. Ohne Zertifikat spricht sie HTTP; der Schlüssel steht dann in jedem Aufruf im Klartext im Netz. Deshalb **eine Firewall-Regel, die nur die Adresse des JanuaPort-Rechners durchlässt**, und keine Portfreigabe im Router.
2. **Eine App-Registrierung „JanuaPort"**, zweistufig und einmalig: In der Wawi wird die Registrierung gestartet, dann schickt der Betreiber die Registrierung ab (der Körper nennt die App, eine Beschreibung und die Bereiche), und ein Wawi-Benutzer gibt die App frei. Danach holt er mit der Registrierungs-ID den dauerhaften API-Schlüssel ab; die Wawi zeigt ihn nur einmal.
3. **Genau diese Lese-Bereiche,** jeder für die Werkzeuge, die ihn brauchen:

   | Bereich | Werkzeuge |
   |---|---|
   | `items.read` | `search_items`, `list_item_suppliers` |
   | `inventories.read` | `get_item_stock`, `list_stock_changes` |
   | `salesorders.read` | `list_sales_orders`, `get_sales_order_lines` |
   | `customers.read` | `search_customers` |
   | `suppliers.read` | `list_suppliers` |
   | `warehouse.read` | `list_warehouses` |

   Sicher belegt ist die Zuordnung nur für Bestand und Auftragspositionen; für die übrigen ist sie live zu klären. `get_status` (Version, Serverzeit, Mandant) ist die Probe.
4. **Ein Challenge-Code,** den der Betreiber wählt (höchstens 30 Zeichen, in allen Registrierungsaufrufen gleich). Er ist kein Geheimnis und steht später als konstante Kopfzeile in der Spec.
5. **Eine JanuaPort-Integration aus der Vorlage** mit den zehn Lesewerkzeugen. Kein Werkzeug schreibt. Listen liefern höchstens 50 Einträge je Seite.

**Nicht vergeben werden:** Schreibrechte, der Bereich für Lieferantenbestellungen (erst mit einer späteren Fassung der Schnittstelle) und das Handeln im Namen eines Wawi-Benutzers.

## Welche Werte JanuaPort braucht

Vorlagen: `jtl-wawi` (1.x)

| Wert | Geheim? | Woher | Wohin |
|---|---|---|---|
| Adresse der API-Instanz (LAN-Adresse, Port, `/api/eazybusiness`) | nein | API-Instanz der Wawi | Basisadresse der Integration |
| Challenge-Code | nein | der Betreiber, bei der Registrierung gewählt | Kopfzeile `x-challengecode` in der Spec |
| **API-Schlüssel** | **ja** | Antwort auf die Abholung der Registrierung, einmal sichtbar | **nur** in den Vault, Name `jtl-wawi` |

Für die Basisadresse bietet die Vorlage kein Instanzfeld, und der Challenge-Code ist keine Anlagen-Eingabe der KI: **Ein Mensch trägt beide in die Spec-Datei ein und lädt sie über die Kommandozeile.** Die Platzhalter (`wawi-server.example.lan`, `CHANGE-ME`) sind sonst noch gesetzt, und jeder Aufruf scheitert. Die Kopfzeilen `api-version`, `x-appid` und `x-appversion` bleiben, wie sie sind; sie müssen zur Registrierung passen. **Nach jeder Anhebung der Vorlage fällt der Challenge-Code auf `CHANGE-ME` zurück:** danach prüfen und neu setzen. Im Container ist `localhost` der JanuaPort-Container selbst, in die Basisadresse gehört die LAN-Adresse der Wawi.

**Den API-Schlüssel gibt ausschließlich ein Mensch ein,** und zwar direkt aus der Antwort der Wawi in den Vault, ohne Bildschirm oder Datei (`jnpt credential set --name jtl-wawi`, Wert über die Standardeingabe; auch Admin-GUI oder REST). Die KI fragt nie danach und schreibt ihn nirgends hin. Sie kann mit `admin_prepare_credential` nur die leere Stelle im Vault anlegen.

## Prüfen

1. `admin_check_connector` für die Integration. Die vierte Stufe ruft `get_status` auf; sie belegt, dass die Instanz erreichbar ist und der Schlüssel gilt.
2. **Gegenprobe:** `list_sales_orders` und `list_stock_changes` liefern keine Adress- und Bearbeiterfelder; `search_customers` erscheint im Audit mit geschwärztem Suchtext.
3. Jedes Werkzeug einmal, `search_items` und `list_sales_orders` auch mit Datumsfilter und mit Seite 2.
4. Erst danach vergibt der Mensch die Lese-Berechtigung (`admin_set_team_scopes`).

| Meldung | Meist die Ursache |
|---|---|
| HTTP 401 | Schlüssel falsch, oder die App wurde in der Wawi entfernt. |
| HTTP 402 | Keine API-Lizenz, Lizenz nicht synchronisiert, oder die App ist nicht freigegeben (laut Referenz, hier nicht gegen die Hersteller-Seite geprüft). |
| HTTP 403 | Ein Bereich fehlt; wird erst ab Wawi 2.2 durchgesetzt. |
| HTTP 404 | Artikel- oder Auftrags-ID unbekannt. |
| Zeitüberschreitung | Dienst läuft nicht, Adresse oder Port falsch, oder die Firewall-Regel lässt den JanuaPort-Rechner nicht durch. |

Ein falscher Challenge-Code oder eine fehlende Kopfzeile `api-version` zeigt sich vermutlich als 401 oder als Aufruf gegen die älteste Version; nicht belegt.

## Grenzen und Datenschutz

- **Nur lesen,** Stand: gebaut, **live gegen eine echte Wawi nicht belegt.** Mehrere Pfade führt die Referenz als „beta" (Artikel, Aufträge, Kunden, Lager, Lieferanten).
- **Vor Wawi 2.2 wirken die Bereiche nicht.** Die Hersteller-Doku sagt wörtlich, die Durchsetzung verlange Wawi 2.2.0 oder neuer; auf früheren Versionen werden Bereiche bei der Registrierung geprüft, schränken die Aufrufe aber nicht ein. Auf einer Wawi 2.1 kann ein gestohlener Schlüssel also mehr als nur lesen. Der Schlüssel gehört nur in den Vault, und die Firewall-Regel ist Pflicht.
- **Personenbezug:** Nicht ankommen Rechnungs- und Lieferadressen, Namen, Straße, E-Mail, Telefon und Geburtstag der Kunden, der Bearbeiter an Aufträgen und Bestandsänderungen und alle Freitexte. Kundennummer und Firmenname kommen an. Der Suchtext von `search_customers` steht in `redact_params` und erscheint im Audit nur redigiert. Die Pseudonymisierung ist nicht vorbelegt; der Betreiber entscheidet. Die Filter gelten nur auf dem Weg durch JanuaPort.
- **Fehlertexte** der Wawi tragen interne Angaben (ein Feld `stacktrace`); die KI sieht nur Status und eine feste Erklärung.
- **Aufträge** lassen sich nur nach Datum filtern, nicht nach Kunde. Die Datumsformen, die die Wawi annimmt, sind live noch zu belegen.
- **Der API-Schlüssel hat keine Höchstlaufzeit,** die die Hersteller-Doku nennt. **Erneuern** heißt: eine neue App-Registrierung durchlaufen (die alte App vorher in der Wawi entfernen), denn die Bereiche lassen sich laut Betreiber-Runbook nach der Registrierung nicht ändern; das ist in der Hersteller-Doku nicht belegt. Ein Mensch ersetzt dann das Credential `jtl-wawi` durch den neuen Schlüssel (Admin-GUI unter Credentials, REST oder `jnpt credential set --name jtl-wawi`), danach `admin_check_connector`.
- **Drosselung:** Für die On-Premise-Schnittstelle sind keine Grenzen dokumentiert; JanuaPort bremst sich selbst auf etwa vier Aufrufe je Sekunde.

## Quellen

- https://developer.jtl-software.com/cloud/guides/essentials/authentication/oauth2-flow
- https://developer.jtl-software.com/cloud/guides/essentials/authentication/scopes-permissions
- https://developer.jtl-software.com/cloud/guides/essentials/common-patterns/versioning

Geprüft am: 2026-12-02
