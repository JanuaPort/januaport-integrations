# NetSuite anbinden

Einrichtungsanleitung für die Vorlage `netsuite`: SuiteQL-Abfragen sowie einzelne Kunden, Verkaufsaufträge und Rechnungen in Oracle NetSuite lesen, über SuiteTalk REST, mit einer eigenen Rolle und einem Zertifikat, dessen privater Schlüssel nur im Vault liegt.

## Voraussetzungen auf der Gegenseite

- **Ein NetSuite-Konto** (Produktion oder Sandbox) mit den Funktionen „REST Web Services“ und „OAuth 2.0“. Die Adresse des Kontos hat die Form `<konto>.suitetalk.api.netsuite.com`; die Sandbox hat ein eigenes Kürzel.
- **Ein NetSuite-Administrator**, oder ein Benutzer mit dem Recht „OAuth 2.0 Authorized Applications Management“: Er legt Rolle, Integrationsdatensatz und die Zuordnung des Zertifikats an. Die Zuordnung gilt je Konto und wird beim Auffrischen einer Sandbox gelöscht.
- **Ein Mensch, der das Schlüsselpaar erzeugt.** Der private Schlüssel geht nur über den menschlichen Geheimnisweg in den Vault; eine KI sieht ihn nie.
- **Der Datenschutz ist geklärt.** Kunden tragen Namen, E-Mail-Adressen und Telefonnummern; was eine SuiteQL-Abfrage liefert, bestimmt die Abfrage selbst. Der Betreiber ist Verantwortlicher, JanuaPort bewertet das nicht für ihn.
- **Eine laufende JanuaPort-Anlage** mit Admin-MCP, in der die Vorlage im Katalog steht (`admin_list_catalog`).

## Was angelegt wird

Es entstehen fünf Dinge in NetSuite und eine Integration in JanuaPort.

1. **Eine eigene Rolle nur für die Integration. Sie ist die Rechtegrenze:** Was die Rolle nicht lesen darf, liefert auch SuiteQL nicht. Sie trägt „Log in using OAuth 2.0 Access Tokens“ (laut Hersteller das Recht für den Zugriff mit OAuth-Token), laut Runbook auch „REST Web Services“ (in den abgerufenen Herstellerseiten nicht belegt: nicht verifiziert), und **nur Ansehen** für Kunden, Verkaufsaufträge, Rechnungen und jede weitere Tabelle, die SuiteQL abfragen soll. **Keine Bearbeiten-Rechte.**
2. **Ein technischer Mitarbeiter (Entity)**, dem diese Rolle zugewiesen ist. Eigener Mitarbeiter, damit die Integration an keinem Menschen hängt.
3. **Ein Integrationsdatensatz** mit dem Machine-to-Machine-Grant (Client Credentials), dem Geltungsbereich „REST Web Services“, ohne Token-Based Authentication und nicht als öffentlicher Client. Die Client-ID zeigt NetSuite beim ersten Speichern **genau einmal**; sie wird die Client-ID der Integration. Das Client Secret braucht die Vorlage nicht.
4. **Ein Zertifikat samt privatem Schlüssel.** Der Hersteller verlangt ein X.509-Zertifikat mit RSA 3072 oder 4096 Bit (oder EC) und höchstens zwei Jahren Gültigkeit; die Vorlage signiert mit PS256, also mit einem RSA-Schlüssel und PSS-Verfahren. Der private Schlüssel muss unverschlüsselt sein (PKCS#8). Der öffentliche Teil geht an NetSuite, **der private nur in den Vault**.
5. **Die Zuordnung (Mapping)** von Zertifikat, Entity, Rolle und Integrationsdatensatz. Ohne sie funktioniert der Ablauf nicht; sie erzeugt die **Zertifikat-ID**, die als `kid` in jede Anmeldung eingeht.
6. **Eine JanuaPort-Integration aus der Vorlage** mit vier Lesewerkzeugen:

| Werkzeug | Zweck | Recht auf der Gegenseite |
|---|---|---|
| `suiteql_query` | eine SuiteQL-Abfrage; die KI gibt sie ohne das führende `SELECT` an, JanuaPort setzt es davor | Ansehen der abgefragten Tabellen |
| `get_customer` | ein Kunde per interner Kennung, feste Feldauswahl | Ansehen Kunde |
| `get_sales_order` | ein Verkaufsauftrag, mit `expand_sub_resources` samt Positionen | Ansehen Verkaufsauftrag |
| `get_invoice` | eine Rechnung samt offenem Betrag und Fälligkeit, mit `expand_sub_resources` samt Positionen | Ansehen Rechnung |

**Die Vorlage hat keinen Schreibweg.** NetSuite antwortet beim Anlegen mit 204 ohne Inhalt, die Kennung steht nur in einer Kopfzeile.

## Welche Werte JanuaPort braucht

Vorlagen: `netsuite` (1.x)

| Wert | Geheim? | Woher | Wohin |
|---|---|---|---|
| Adresse des Kontos (Host) | nein | der Betreiber | Aktivierungsfelder `base_url` und `token_url` der Integration, beide mit demselben Host |
| Client-ID (Consumer Key) des Integrationsdatensatzes | nein | beim ersten Speichern einmal sichtbar | Aktivierungsfeld `client_id` der Integration |
| Zertifikat-ID | nein | Zuordnung in NetSuite | **kein Aktivierungsfeld:** Eintrag `auth.jwt.key_id` in der Spec-Datei |
| **Privater Schlüssel** | **ja** | beim Menschen erzeugt | **nur** in den Vault, Name `netsuite` |

Host, Token-Adresse und Client-ID sind Aktivierungsfelder, die eine KI mit `admin_create_integration` setzen kann; verlangt die Anlage dafür eine Freigabe für Zieladressen, bittet sie den Menschen darum. Die **Zertifikat-ID ist kein Aktivierungsfeld.** Die Vorlage trägt dafür nur die Null-GUID `00000000-0000-0000-0000-000000000000`, und der Wächter für Platzhalter weist die unveränderte Vorlage ab. Ein Mensch kopiert deshalb die Spec, trägt dort die Zertifikat-ID (und, wer will, Host und Client-ID) ein und lädt sie über die Kommandozeile (`jnpt connector add --file`). Danach legt die KI die Integration an und prüft sie. Wie die Anlage den Wert aus einer so geladenen Datei übernimmt, ist **nicht verifiziert**; belegt ist nur der Weg über die angepasste Datei.

**Der private Schlüssel gibt ausschließlich ein Mensch ein**, über die Admin-GUI (Rolle „Privater Schlüssel (JWT)“), die REST-Schnittstelle oder die Kommandozeile (`jnpt credential set --name netsuite`, Schlüsseldatei über die Standardeingabe). Die KI fragt nie danach und schreibt ihn nirgends hin. Sie kann mit `admin_prepare_credential` nur die leere Stelle im Vault anlegen.

## Prüfen

**Stand: gebaut, live nicht belegt.** Es gibt keine kostenlose Sandbox; der Lauf gegen ein echtes Konto steht aus.

1. `admin_check_connector` für die neue Integration. Die Vorlage hat **kein Probe-Werkzeug**: Die Probe läuft ohne Parameter, und jedes Werkzeug braucht einen. Die Prüfung belegt also Spec und Credential, **ruft aber NetSuite nicht auf**.
2. **Die eigentliche Probe:** `suiteql_query` mit der Abfrage `id, companyname FROM customer` und `limit` 1. Sie holt ein Token mit dem Schlüssel und belegt Zertifikat, Zuordnung und Rolle. Ein Fehler der Anmeldung nennt Status und Fehlercode von NetSuite.
3. **Gegenprobe:** `get_customer` mit einer Kennung, die es nicht gibt, liefert 404.
4. Erst danach vergibt der Mensch die Lese-Berechtigung (`admin_set_team_scopes`).

| Meldung | Meist die Ursache |
|---|---|
| `invalid_client` bei der Anmeldung | Client-ID, Zertifikat-ID oder Zuordnung stimmen nicht, oder das Zertifikat ist abgelaufen oder widerrufen. |
| HTTP 401 | Die Anmeldung hat nicht geklappt: etwa ein Schlüssel, der nicht zum zugeordneten Zertifikat passt, oder ein falscher Host. |
| HTTP 403 | Die Rolle darf die Tabelle oder den Datensatz nicht ansehen, oder ihr fehlt ein Recht. |
| HTTP 404 | Die Kennung gibt es nicht, oder der Host stimmt nicht. |
| HTTP 429 | NetSuite begrenzt die gleichzeitigen Anfragen des Kontos; JanuaPort wiederholt bewusst nicht. |

## Grenzen und Datenschutz

- **SuiteQL ist die weiteste Stelle.** Was `suiteql_query` liefert, bestimmt die Abfrage; die Rolle in NetSuite ist die einzige Grenze. Alle Zeilen einer erlaubten Tabelle sind lesbar, auch mit Namen und Adressen. Eine SuiteQL-Abfrage liefert laut Hersteller höchstens 100.000 Ergebnisse; JanuaPort blättert nicht selbst: `limit` (1 bis 1000) und `offset` (null oder ein Vielfaches von `limit`), solange `hasMore` wahr ist.
- **Die Datensätze sind schmal.** Kunde, Auftrag und Rechnung kommen als feste Positivliste, ohne Adressen, Notizen, Kreditlimit, Vertriebsmitarbeiter und Kostenschätzungen.
- **Personenbezug:** Firmenname, E-Mail und Telefon eines Kunden sind personenbezogen. Die Abfrage `query` kann Namen als Filterwert tragen und steht im Audit nur als `[REDACTED]`. Die Pseudonymisierung ist nicht vorbelegt; der Betreiber entscheidet, welche Felder er pseudonymisiert. Die Filter gelten nur auf dem Weg durch JanuaPort.
- **Erneuerung des Schlüssels:** Der Schlüssel läuft mit dem Zertifikat ab, **höchstens nach zwei Jahren**; NetSuite mahnt Administratoren zwei Monate, einen Monat und 14 Tage vorher. Erneuert wird an der Zuordnung in NetSuite: neues Zertifikat erzeugen, öffentlichen Teil zuordnen, die neue Zertifikat-ID in die Spec-Datei eintragen und laden. Ein widerrufenes oder abgelaufenes Zertifikat lässt sich nicht weiterverwenden; es braucht eine neue Zuordnung. Den neuen privaten Schlüssel gibt ein Mensch ein; er ersetzt das bestehende Credential `netsuite` mit dem neuen Ablaufdatum (Admin-GUI unter Zugangsdaten, REST oder `jnpt credential set --name netsuite`). Danach `admin_check_connector` und die Probe mit `suiteql_query`. Das Ablaufdatum gehört in einen Kalender; JanuaPort zeigt Ablauf und Fingerabdruck des Schlüssels noch nicht an.
- **Drosselung:** NetSuite begrenzt die gleichzeitigen Anfragen je Konto (laut Runbook fünf bis zwanzig, in der Herstellerdoku nicht bestätigt) und antwortet darüber mit 429. JanuaPort bremst sich selbst auf etwa fünf Aufrufe je Sekunde und wiederholt nicht.

## Quellen

- https://docs.oracle.com/en/cloud/saas/netsuite/ns-online-help/section_162790605110.html
- https://docs.oracle.com/en/cloud/saas/netsuite/ns-online-help/section_162686838198.html
- https://docs.oracle.com/en/cloud/saas/netsuite/ns-online-help/section_157771733782.html
- https://docs.oracle.com/en/cloud/saas/netsuite/ns-online-help/subsect_162755332391.html
- https://docs.oracle.com/en/cloud/saas/netsuite/ns-online-help/section_157771510070.html
- https://docs.oracle.com/en/cloud/saas/netsuite/ns-online-help/section_157909186990.html
- https://docs.oracle.com/en/cloud/saas/netsuite/ns-online-help/section_1545141500.html
- https://docs.oracle.com/en/cloud/saas/netsuite/ns-online-help/section_1545141947.html
- https://docs.oracle.com/en/cloud/saas/netsuite/ns-online-help/section_156570709583.html

Geprüft am: 2026-12-02
