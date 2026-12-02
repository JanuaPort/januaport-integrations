# Business Central anbinden

Einrichtungsanleitung für die Vorlage `business-central`: Stammdaten und Verkaufsrechnungen einer einzigen Firma in einer Umgebung von Dynamics 365 Business Central (online) lesen, mit einem Berechtigungssatz, der nur lesen darf.

## Voraussetzungen auf der Gegenseite

- **Business Central online.** Eine Anlage vor Ort (on-premises) bedient diese Vorlage nicht.
- **Zwei Rollen, die dieselbe Person haben kann:** ein Entra-Administrator (App-Registrierung und Administratorzustimmung) und ein Administrator in Business Central (die App dort eintragen, freischalten und ihr Berechtigungen zuweisen). Das Recht, auf das es ankommt, entsteht in Business Central.
- **Umgebung und Firma stehen fest.** Gemeint ist der Name der Umgebung (etwa `production`) und die eine Firma darin.
- **Ein nur lesender Berechtigungssatz** in Business Central, der die Tabellen der Vorlage lesen darf und sonst nichts (ein Standardsatz für Lesen oder ein eigener Satz).
- **Der Datenschutz ist geklärt.** Kunden und Lieferanten tragen Namen und Adressen; bei Privatkunden sind sie personenbezogen. Der Betreiber ist Verantwortlicher, JanuaPort bewertet das nicht für ihn.
- **Eine laufende JanuaPort-Anlage** mit Admin-MCP, in der die Vorlage im Katalog steht (`admin_list_catalog`).

## Was angelegt wird

Es entstehen fünf Dinge, alle auf eine Firma in einer Umgebung begrenzt.

1. **Eine eigene App-Registrierung in Entra, nur für Business Central.** Kontotyp: nur dieses Verzeichnis; keine Weiterleitungs-URI, denn es meldet sich kein Mensch an. Eigene App, damit ein Geheimnis nie Postfach oder Dokumente und Geschäftsdaten zugleich öffnet; keine bestehende Graph-App wird erweitert.
2. **Die Berechtigung `API.ReadWrite.All` der Anwendung „Dynamics 365 Business Central", mit Administratorzustimmung.** Genau diese eine. Nicht `Automation.ReadWrite.All`: Die Automation-Schnittstelle (Firmen anlegen, Erweiterungen installieren) braucht die Vorlage nicht. **Ehrlich:** Eine Nur-Lese-Berechtigung gibt es in Entra nicht. Das Recht ist breiter, als die Vorlage nutzt; lesend wird der Zugriff erst durch den Eintrag in Business Central (Punkt 4).
3. **Ein Client Secret** mit notiertem Ablaufdatum. JanuaPort holt damit ein Token ohne angemeldeten Menschen.
4. **Der Eintrag der App in Business Central, in genau der Umgebung, die angebunden wird.** Er trägt die Anwendungs-ID, den Zustand „Enabled", eine Beschreibung und **nur einen lesenden Berechtigungssatz**, eingeschränkt auf die **eine Firma**. Microsoft verbietet für Apps den Satz `SUPER` und verlangt das Prinzip der geringsten Rechte. Ohne diesen Eintrag ist die App auch bei erteilter Zustimmung nicht freigeschaltet. Er ist zugleich die **Notbremse**: Der Zustand „Disabled" sperrt die Integration sofort, ohne dass jemand ein Secret anfasst.
5. **Eine JanuaPort-Integration aus der Vorlage** mit den elf Lesewerkzeugen: `get_company`, `list_customers`, `get_customer`, `list_vendors`, `get_vendor`, `list_items`, `get_item`, `list_sales_invoices`, `list_open_sales_invoices`, `get_sales_invoice` und `list_aged_receivables`. Die Firma steht fest in jedem Pfad und ist kein Parameter. Für eine zweite Firma oder Umgebung entsteht eine zweite Integration.

**Drei Linien für „nur lesen":** Jedes Werkzeug ist ein reiner Lese-Aufruf. Jeder Aufruf trägt den Kopf `Data-Access-Intent: ReadOnly`, laut Microsoft liest Business Central dann vom Replikat und weist Änderungen ab. Und der Berechtigungssatz im Eintrag der App: Das ist die Linie, die zählt, denn nur sie gilt auch, wenn jemand die Vorlage ändert.

## Welche Werte JanuaPort braucht

Vorlagen: `business-central` (2.x)

| Wert | Geheim? | Woher | Wohin |
|---|---|---|---|
| Mandanten-ID (Verzeichnis-ID) | nein | Übersicht der App-Registrierung | Zielwert der Integration (Token-Adresse und Basisadresse) |
| Anwendungs-ID (Client-ID) | nein | Übersicht der App-Registrierung | Zielwert der Integration (Client-ID) und Eintrag in Business Central |
| Firmen-ID (GUID der Firma) | nein | einmaliger Abruf der Firmenliste der Umgebung | Instanzwert `company_id` der Integration |
| Umgebungsname | nein | Business Central | in der Vorlage fest `production` |
| **Client Secret** | **ja** | App-Registrierung, einmal sichtbar | **nur** in den Vault, Name `business-central` |

Die IDs sind Kennungen, keine Geheimnisse; die Vorlage trägt dafür nur die Null-GUID `00000000-0000-0000-0000-000000000000` als Platzhalter, den die Aktivierung ablehnt. Die Firmen-ID liefert einmal ein Mensch: Er holt ein Token mit dem Secret und ruft die Firmenliste der Umgebung ab; das Secret gehört dabei in keine Datei und nicht in den Shell-Verlauf. Eine KI legt die Integration mit `admin_create_integration` an (Vorlage `business-central`, die elf Lese-Werkzeuge, Mandanten-ID, Anwendungs-ID und `instance` mit `company_id`); verlangt die Anlage dafür eine Freigabe für Zieladressen, bittet sie den Menschen darum. Der Admin-MCP setzt in der Basisadresse nur die Mandanten-ID. Für eine andere Umgebung als `production` (etwa eine Testumgebung) passt ein Mensch die Spec-Datei an. Eine ältere Integration ohne `company_id` bekommt den Wert bei der Anhebung (`admin_upgrade_connector`) ausdrücklich genannt; er wird nie geraten.

**Das Client Secret gibt ausschließlich ein Mensch ein**, über die Admin-GUI, die REST-Schnittstelle oder die Kommandozeile (`jnpt credential set --name business-central`, Wert über die Standardeingabe). Die KI fragt nie danach und schreibt es nirgends hin. Sie kann mit `admin_prepare_credential` nur die leere Stelle im Vault anlegen.

## Prüfen

**Stand: gebaut, live nicht belegt.** Die Vorlage ist gegen die Microsoft-Dokumentation geschrieben und durch Vertragstests abgesichert, aber noch nie gegen eine echte Umgebung gelaufen.

1. `admin_check_connector` für die neue Integration. Die vierte Stufe ruft `get_company` wirklich auf; sie belegt, dass der Eintrag in Business Central greift.
2. **Gegenproben:** eine Kopie mit einer fremden Firmen-ID muss 403 oder 404 liefern; der Eintrag auf „Disabled" gesetzt muss 401 oder 403 liefern.
3. `list_customers` liefert höchstens 50 Einträge, bei mehr trägt die Antwort `next_link`; `list_open_sales_invoices` liefert nur Rechnungen mit Status „Open".
4. Erst danach vergibt der Mensch die Lese-Berechtigung (`admin_set_team_scopes`).

Nach dem Erteilen oder Nachtragen der Zustimmung neu starten oder bis zu einer Stunde warten: Anwendungsrechte stecken im Token.

| Meldung | Meist die Ursache |
|---|---|
| HTTP 401 | Mandanten-ID oder Anwendungs-ID falsch, das Secret ist abgelaufen, oder die App ist in Business Central nicht eingetragen oder „Disabled". |
| HTTP 403 | Der Berechtigungssatz im Eintrag deckt die Tabelle oder die Firma nicht ab. |
| HTTP 404 | Umgebungsname oder Firmen-ID stimmt nicht. |
| HTTP 400 bei `get_…` | Die übergebene Kennung ist keine GUID (etwa eine Kundennummer statt der `id`). |
| HTTP 429 | Business Central drosselt; JanuaPort wiederholt bewusst nicht. |

**Nicht verifiziert** (laut Spec offen, im Live-Lauf zu klären): ob ein Standard-Lesesatz genügt und ob die Einschränkung auf die Firma im Eintrag die Firma wirklich begrenzt; ob die Mandanten-ID in der Basisadresse angenommen wird; ob Folgeseiten über `skiptoken` wie dokumentiert laufen; ob bei 429 ein `Retry-After` kommt.

## Grenzen und Datenschutz

- **Nur lesen.** Kein Schreiben, keine eigenen Schnittstellen, keine Aufträge, keine PDFs, kein Business Central vor Ort, kein automatisches Blättern.
- **Keine Textsuche, mit Absicht.** Ein Suchtext käme roh in den Filter der Schnittstelle, und Business Central dekodiert ein kodiertes Hochkomma wieder: Aus einem Namen ließe sich ein fremder Filterausdruck einschleusen. Deshalb gibt es nur feste Filter. Die KI blättert oder fragt nach; Einzelabrufe gehen über die GUID aus einer Liste.
- **Blättern** läuft über Seiten zu 50 Einträgen; die Antwort nennt die Folgeadresse, aus der der Wert von `$skiptoken` als `skiptoken` in den nächsten Aufruf geht.
- **Drosselung:** 6.000 Anfragen im gleitenden Fünf-Minuten-Fenster je App, fünf gleichzeitig, darüber 429. JanuaPort bremst sich selbst auf etwa zehn Aufrufe je Sekunde.
- **Personenbezug:** Kunden, Lieferanten und Rechnungen tragen Namen, Adressen und Beträge. Die Pseudonymisierung ist nicht vorbelegt; der Betreiber entscheidet, welche Felder er pseudonymisiert. Die Filter gelten nur auf dem Weg durch JanuaPort.
- **Bedingter Zugriff greift nicht.** Das Token entsteht mit dem Secret der App ohne angemeldeten Menschen. Sinnvoll ist ein Blick in die Anmeldeprotokolle der App.
- **Das Secret läuft ab** (in Entra höchstens 24 Monate), danach liefert jeder Aufruf 401. Erneuert wird es an derselben App-Registrierung: ein neues Secret anlegen, ein Mensch ersetzt den Wert im Credential `business-central` samt neuem Ablaufdatum, dann `admin_check_connector`, erst danach das alte Secret löschen.

## Quellen

- https://learn.microsoft.com/en-us/dynamics365/business-central/dev-itpro/administration/automation-apis-using-s2s-authentication
- https://learn.microsoft.com/en-us/dynamics365/business-central/dev-itpro/api-reference/v2.0/endpoints-apis-for-dynamics
- https://learn.microsoft.com/en-us/dynamics365/business-central/dev-itpro/developer/devenv-connect-apps-tips
- https://learn.microsoft.com/en-us/dynamics365/business-central/dev-itpro/administration/operational-limits-online
- https://learn.microsoft.com/en-us/dynamics365/business-central/dev-itpro/webservices/server-driven-paging-in-odata-web-services
- https://learn.microsoft.com/en-us/dynamics365/business-central/dev-itpro/webservices/odata-client-performance

Geprüft am: 2026-12-01
