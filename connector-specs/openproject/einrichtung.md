# OpenProject anbinden

Einrichtungsanleitung für die Vorlage `openproject`: Projekte, Arbeitspakete, Versionen und Status einer OpenProject-Instanz ab Version 17 lesen, mit einem eigenen Bot-Benutzer, dessen Rolle nur Arbeitspakete ansehen darf.

## Voraussetzungen auf der Gegenseite

- **OpenProject 17 oder neuer**, Community oder Enterprise, selbst gehostet oder in der Cloud. Die Vorlage nutzt die Pfade unter `/api/v3/workspaces/…`; die älteren Pfade unter `/projects/…` sind ab 17 veraltet.
- **Die REST-Schnittstelle ist eingeschaltet.** Der Hersteller verlangt, dass ein Administrator sie freigibt, bevor API-Token entstehen.
- **Ein Administrator in OpenProject**, der Rollen und Benutzer anlegt und Mitgliedschaften setzt.
- **Der Datenschutz ist geklärt.** Arbeitspakete tragen Titel, Beschreibungen und Namen von Bearbeitern. Der Betreiber ist Verantwortlicher, JanuaPort bewertet das nicht für ihn.
- **Eine laufende JanuaPort-Anlage** mit Admin-MCP, in der die Vorlage im Katalog steht (`admin_list_catalog`). Läuft OpenProject im selben Docker-Netz, genügt der Dienstname als Adresse; OpenProject weist einen Hostnamen ab, den es nicht in seiner Konfiguration der erlaubten Namen führt, mit 400. Klartext-HTTP nur innerhalb eines Docker-Netzes, über jede andere Strecke `https`, denn das Token steht in jedem Aufruf.

## Was angelegt wird

Es entstehen vier Dinge in OpenProject und eine Integration.

1. **Eine eigene Rolle für den Bot** mit **genau einem Recht: Arbeitspakete ansehen** (`view_work_packages`). Ausdrücklich nicht: Zeiten ansehen, Mitglieder ansehen, E-Mail-Adressen ansehen, interne Kommentare ansehen und alles, was bearbeitet, anlegt oder Zeit bucht. Die Rolle ist die Grenze der Vorlage: Was sie nicht darf, antwortet OpenProject mit 403 oder leer.
2. **Ein eigener Bot-Benutzer, kein Administrator**, der nur diese Rolle trägt. Eigener Benutzer, damit selbst ein gestohlenes Token nur kann, was der Bot darf.
3. **Die Mitgliedschaft des Bots** mit dieser Rolle **in jedem Projekt, das die KI sehen soll**. Rechte gelten je Projekt über die Mitgliedschaft.
4. **Ein API-Token des Bots**, vom Bot selbst angelegt, einmal sichtbar. Der Hersteller bietet als Laufzeit 7, 30, 60 oder 90 Tage, ein festes Datum oder keinen Ablauf; ein abgelaufenes Token wird abgewiesen und lässt sich nicht verlängern. Ein Ablaufdatum ist die engere Wahl.
5. **Eine JanuaPort-Integration aus der Vorlage** mit sieben Lesewerkzeugen:

| Werkzeug | Zweck | Recht |
|---|---|---|
| `check` | Probe: Kennung, Name und Administrator-Merkmal des Bots | angemeldeter Benutzer |
| `list_projects` | Projekte (auch Programme und Portfolios), die der Bot sehen darf | Mitgliedschaft |
| `list_work_packages` | Arbeitspakete über alle sichtbaren Projekte, wahlweise offen, geschlossen oder alle | `view_work_packages` |
| `list_project_work_packages` | dasselbe für ein Projekt | `view_work_packages` |
| `get_work_package` | ein Arbeitspaket mit Beschreibung als Text | `view_work_packages` |
| `list_versions` | Versionen eines Projekts, auch geteilte | Mitgliedschaft |
| `list_statuses` | die Status der Instanz mit Merkmal „geschlossen“ | angemeldeter Benutzer |

**Die Vorlage hat keinen Schreibweg.** Kein Anlegen und kein Ändern von Arbeitspaketen.

**Der Fallstrick „Non member“:** In einem **öffentlichen** Projekt erbt jeder angemeldete Benutzer, auch der Bot, die Rechte der eingebauten Rolle „Non member“, ohne Mitgliedschaft. In der Standardinstallation trägt sie `view_work_packages`. Der Bot sähe dann Projekte, in die ihn niemand eingetragen hat. Abhilfe, eins von beiden: die Projekte nicht-öffentlich stellen, oder der Rolle „Non member“ die Rechte nehmen (das gilt dann für alle Benutzer).

## Welche Werte JanuaPort braucht

Vorlagen: `openproject` (1.x)

| Wert | Geheim? | Woher | Wohin |
|---|---|---|---|
| Adresse der OpenProject-Instanz | nein | der Betreiber | Zielwert `base_url` der Integration |
| **API-Token des Bots** | **ja** | OpenProject, einmal sichtbar | **nur** in den Vault, Name `openproject` |

Eine KI legt die Integration mit `admin_create_integration` an (Vorlage `openproject`, die sieben Lese-Werkzeuge, `base_url`); verlangt die Anlage dafür eine Freigabe für Zieladressen, bittet sie den Menschen darum. Die Vorlage trägt nur eine Beispieladresse, die die Aktivierung ablehnt.

**Das Token gibt ausschließlich ein Mensch ein**, über die Admin-GUI, die REST-Schnittstelle oder die Kommandozeile (`jnpt credential set --name openproject`, Wert über die Standardeingabe). Die KI fragt nie danach und schreibt es nirgends hin. Sie kann mit `admin_prepare_credential` nur die leere Stelle im Vault anlegen. JanuaPort sendet das Token als `Authorization: Bearer`. Wo ein vorgeschalteter Server das nicht durchlässt, nimmt OpenProject dasselbe Token auch als Basic-Anmeldung mit dem festen Benutzernamen `apikey`; das verlangt eine angepasste Spec-Datei und einen anderen Wert im Vault, beides durch einen Menschen.

## Prüfen

1. `admin_check_connector` für die neue Integration. Die vierte Stufe ruft `check` wirklich auf; sie belegt, dass das Token gilt.
2. **Gegenprobe:** `check` muss `admin: false` liefern. Steht dort `true`, liegt das Token eines Administrators im Vault: sofort austauschen. Ein öffentliches Projekt ohne Mitgliedschaft des Bots darf in `list_projects` nicht erscheinen.
3. `list_statuses`, dann `list_projects`, dann `list_work_packages` und `get_work_package` mit einer Kennung aus der Liste liefern 200. `state` offen, geschlossen und alle liefern die erwarteten Mengen; ohne `state` gilt der Standard von OpenProject (offene Arbeitspakete).
4. Erst danach vergibt der Mensch die Lese-Berechtigung (`admin_set_team_scopes`).

| Meldung | Meist die Ursache |
|---|---|
| HTTP 400 | „Invalid host_name configuration“: Der Hostname aus der Adresse fehlt in der Konfiguration der erlaubten Namen von OpenProject. |
| HTTP 401 | Das Token ist falsch, widerrufen oder abgelaufen. |
| HTTP 403 | Dem Bot fehlt ein Recht, oder es war ein Schreibversuch. |
| HTTP 404 | Das Projekt oder Arbeitspaket gibt es nicht, **oder der Bot sieht es nicht**; OpenProject antwortet in beiden Fällen gleich. |

## Grenzen und Datenschutz

- **Nur lesen.** Keine Zeitbuchungen, kein Änderungsjournal, keine Benutzer-, Mitglieder- oder Benachrichtigungslisten: Sie beantworten die Frage, wer wann woran gearbeitet hat. Die Vorlage ruft diese Pfade nie auf. Die Rolle ohne `view_time_entries` macht Zeitbuchungen zusätzlich unerreichbar. Journal und Benutzerliste antworten dem Bot dagegen mit Daten; sie sind nur durch die Vorlage gesperrt, nicht durch die Rolle.
- **Keine Freitextsuche, kein Filter nach Kennung, keine gespeicherten Abfragen.** Gefiltert wird nur nach `state` mit drei festen Werten. Die KI blättert oder holt ein Arbeitspaket über seine Kennung aus einer Liste.
- **Blättern:** 50 Einträge je Seite, fest. `page` ist die Seitennummer ab 1 (OpenProject nennt den Parameter `offset`, meint die Seite). Die Antwort trägt `total`; ist es größer als Seite mal 50, ruft die KI mit der nächsten Seite wieder auf. Arbeitspakete kommen nach Kennung absteigend, Projekte aufsteigend.
- **Personenbezug:** Personen erscheinen nur als Anzeigename am Arbeitspaket: `assignee` in Listen, `author` und `responsible` nur im Einzelabruf. Die Beschreibung (`description`, nur als Text) kommt nur in `get_work_package` und ist interner Arbeitstext, der Namen und Nummern enthalten kann. Kein Parameter trägt Personendaten, deshalb ist die Schwärzung im Audit leer. Die Pseudonymisierung ist nicht vorbelegt; der Betreiber entscheidet, ob er die Beschreibung auf IBAN, E-Mail und Telefon prüfen lässt; Namen im Freitext erfasst kein Muster. Die Filter gelten nur auf dem Weg durch JanuaPort.
- **Antwortgröße:** Die Instanz schickt die Beschreibung auch in den Listen mit, die Vorlage wirft sie weg. Gemessen blieben 50 Arbeitspakete zu je 2.000 Zeichen Beschreibung weit unter dem Deckel von 1 MiB; ab rund 8.000 Zeichen Beschreibung je Paket stieße eine volle Seite an den Deckel, und das Werkzeug meldet „Antwort zu groß“.
- **Meilensteine** haben ein Datum statt Beginn und Ende. Die Version eines Arbeitspakets kommt als Liste, weil OpenProject mehrere Versionen zulässt.
- **Erneuerung:** Das Token gehört dem Bot-Benutzer; erneuert wird in dessen Konto, wo es entstanden ist. Die Laufzeit wählt, wer es anlegt: 7, 30, 60 oder 90 Tage, ein festes Datum oder keinen Ablauf (empfohlen: ein Ablaufdatum, höchstens 90 Tage); ein abgelaufenes Token wird abgewiesen und lässt sich nicht verlängern, jeder Aufruf liefert dann 401. Das Datum gehört in einen Kalender. Den neuen Wert gibt ein Mensch ein; er ersetzt das bestehende Credential `openproject` mit dem neuen Ablaufdatum (Admin-GUI unter Zugangsdaten, REST oder `jnpt credential set --name openproject`). Danach `admin_check_connector`.
- **Drosselung:** Die Doku des Herstellers nennt keine Grenzen. JanuaPort bremst sich selbst auf etwa fünf Aufrufe je Sekunde.

## Quellen

- https://www.openproject.org/docs/api/introduction/
- https://www.openproject.org/docs/api/collections/
- https://www.openproject.org/docs/user-guide/account-settings/access-tokens/
- https://www.openproject.org/docs/system-admin-guide/users-permissions/roles-permissions/

Geprüft am: 2026-12-02
