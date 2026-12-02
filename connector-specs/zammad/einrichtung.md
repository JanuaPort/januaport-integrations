# Zammad anbinden

Einrichtungsanleitung für die Vorlage `zammad`: Tickets, Kunden und Organisationen eines Zammad-Helpdesks suchen und lesen, nur als Metadaten, mit einem eigenen Bot-Benutzer, der in den Ticketgruppen nur lesen darf.

## Voraussetzungen auf der Gegenseite

- **Ein Zammad mit aktivem Token-Zugang.** Selbst gehostet oder im Hosting; die Vorlage braucht die Adresse der Instanz. Der Hersteller schreibt, die Anmeldung per Token „can be disabled“ und sei nicht in jedem System verfügbar.
- **Ein Administrator in Zammad**, der Rollen und Benutzer anlegt und Gruppenrechte vergibt. Das Recht, auf das es ankommt, entsteht dort.
- **Der Datenschutz ist geklärt.** Kunden tragen Namen, E-Mail-Adressen und Telefonnummern, Ticket-Titel sind bei Mail-Tickets der Betreff. Der Betreiber ist Verantwortlicher, JanuaPort bewertet das nicht für ihn.
- **Eine laufende JanuaPort-Anlage** mit Admin-MCP, in der die Vorlage im Katalog steht (`admin_list_catalog`). Läuft Zammad im selben Docker-Netz wie JanuaPort, genügt der Dienstname als Adresse; Klartext-HTTP nur innerhalb eines Docker-Netzes, über jede andere Strecke `https`, denn das Token steht in jedem Aufruf.

## Was angelegt wird

Es entstehen vier Dinge in Zammad und eine Integration.

1. **Eine eigene Rolle nur für den Bot** mit genau einer Berechtigung: `ticket.agent`. Nicht als Standardrolle bei der Registrierung. Ohne diese Berechtigung liest Zammad keine fremden Tickets.
2. **Ein eigener Bot-Benutzer** mit nur dieser Rolle und **ohne Passwort**: Ohne Passwort ist keine Anmeldung an der Oberfläche möglich.
3. **Das Gruppenrecht „Lesen“**, für jede Gruppe, deren Tickets die KI sehen soll, **direkt am Bot-Benutzer** und nicht an der Rolle. Zammad zeigt in der Antwort auf `users/me` nur Gruppenrechte am Benutzer selbst; so zeigt die Probe jederzeit, dass der Bot nur liest.
4. **Ein Zugriffstoken des Bots** mit ausdrücklich nur der Berechtigung `ticket.agent` und einem **Ablaufdatum**. Zammad-Tokens gehören dem Benutzer, der sie anlegt; der Bot legt es also selbst an (vorübergehend braucht dafür die Rolle das Recht `user_preferences.access_token` und der Bot ein Passwort, beides danach wieder entfernen; selbst gehostet geht es auch über die Rails-Konsole). Die Rechte eines Tokens sind die Schnittmenge mit denen des Benutzers; ein Token ohne ausdrückliche Rechte scheitert an Schreib-Endpunkten.
5. **Eine JanuaPort-Integration aus der Vorlage** mit sieben Lesewerkzeugen:

| Werkzeug | Zweck | Recht |
|---|---|---|
| `check` | Probe: Benutzer, Rollen und Gruppenrechte des Bots | beliebiger angemeldeter Benutzer |
| `search_tickets` | Tickets mit Zammads Suchsyntax suchen | `ticket.agent` und Gruppenrecht |
| `get_ticket` | die Metadaten eines Tickets | `ticket.agent` und Gruppenrecht |
| `search_customers` | Kunden suchen (nur Benutzer mit Kundenrolle) | `ticket.agent` |
| `get_customer` | einen Benutzer per Kennung lesen | `ticket.agent` |
| `search_organizations` | Organisationen suchen | `ticket.agent` |
| `list_ticket_states` | die Ticket-Status der Instanz | `ticket.agent` |

**Die Vorlage hat keinen Schreibweg.** Das Schreiben ist trotzdem nicht in Zammad gesperrt, siehe „Grenzen“.

## Welche Werte JanuaPort braucht

Vorlagen: `zammad` (1.x)

| Wert | Geheim? | Woher | Wohin |
|---|---|---|---|
| Adresse der Zammad-Instanz | nein | der Betreiber | Zielwert `base_url` der Integration |
| **Zugriffstoken des Bots** | **ja** | Zammad, einmal beim Anlegen sichtbar | **nur** in den Vault, Name `zammad` |

Eine KI legt die Integration mit `admin_create_integration` an (Vorlage `zammad`, die sieben Lese-Werkzeuge, `base_url`); verlangt die Anlage dafür eine Freigabe für Zieladressen, bittet sie den Menschen darum. Die Vorlage trägt nur eine Beispieladresse, die die Aktivierung ablehnt.

**Das Token gibt ausschließlich ein Mensch ein**, über die Admin-GUI, die REST-Schnittstelle oder die Kommandozeile (`jnpt credential set --name zammad`, Wert über die Standardeingabe). Die KI fragt nie danach und schreibt es nirgends hin. Sie kann mit `admin_prepare_credential` nur die leere Stelle im Vault anlegen.

## Prüfen

1. `admin_check_connector` für die neue Integration. Die vierte Stufe ruft `check` wirklich auf; sie belegt, dass das Token gilt.
2. **Gegenprobe:** Ein Aufruf von `check` über die Integration muss Rolle und Gruppenrechte des Bots zeigen. Bei jeder Gruppe muss `["read"]` stehen, sonst hat der Bot mehr Rechte als gewollt.
3. `list_ticket_states`, dann `search_tickets` mit `state.name:new` und `get_ticket` mit einer Kennung aus dem Treffer liefern 200. Die Antworten tragen weder Artikeltexte noch Notizen noch einen Bearbeiter.
4. Erst danach vergibt der Mensch die Lese-Berechtigung (`admin_set_team_scopes`).

| Meldung | Meist die Ursache |
|---|---|
| HTTP 401 | Das Token ist falsch, gelöscht oder abgelaufen. |
| HTTP 403 | Dem Token fehlt `ticket.agent`, oder der Bot hat auf die Gruppe des Tickets kein Recht. |
| HTTP 404 | Die Kennung gibt es nicht, oder der Bot sieht sie nicht. |
| leere Liste bei 200 | Zammad beantwortet eine fehlerhafte Suchsyntax nicht mit einem Fehler. „Keine Treffer“ kann „Anfrage nicht verstanden“ heißen: die Anfrage vereinfachen. |

**Nicht verifiziert:** Ob ein Bot mit `ticket.agent` im Zammad-Hosting als bezahlter Agent zählt, muss der Betreiber beim Anbieter klären. Die Schritte für das Anlegen des Tokens über die Oberfläche sind nicht vollständig durchlaufen; geprüft ist der Aufruf, den die Oberfläche nutzt.

## Grenzen und Datenschutz

- **Nur lesen erzwingt JanuaPort, nicht Zammad.** Zammad kennt kein reines Leserecht. Mit dem Gruppenrecht „Lesen“ und `ticket.agent` weist Zammad Ticket ändern, anlegen und löschen, Artikel und Tags ab. Aber `ticket.agent` darf Kunden und Organisationen anlegen und ändern, unabhängig vom Gruppenrecht; die Herstellerdoku nennt dasselbe für Benutzer. Wer das Token abgreift, kann also an JanuaPort vorbei Kunden- und Organisationsdaten ändern. Dagegen helfen ein Ablaufdatum, regelmäßige Rotation und dass das Token nur im Vault liegt.
- **Nur Metadaten.** Keine Artikel (rohe Kunden-Mails), keine internen Notizen, keine Historie. Nie ausgeliefert: Bearbeiter, Ersteller, letzte Anmeldung, Abwesenheit, Einstellungen, Mitglieder einer Organisation, Zeitaufwand. Eine Ausnahme: `get_customer` liest jeden Benutzer per Kennung, auch Agenten; er liefert dann nur Name, E-Mail und Telefon.
- **Die Suche ist weiter als die Antwort.** Zammads Suchsyntax durchsucht auch Artikel-Inhalte, interne Notizen und den Bearbeiter. Die feste Antwort schützt, was zurückkommt, nicht, was gefragt wird: Ja-Nein-Fragen an Inhalte und Filter nach Bearbeiter bleiben möglich. Die Integration ist nicht für Auswertungen je Person gedacht.
- **Blättern:** höchstens 50 Einträge je Aufruf; kommen genau 50 zurück, holt `page` 2, 3, … den Rest. Sortiert wird nur nach `created_at`, `updated_at`, `close_at` oder `number`. Statusnamen sind je Instanz verschieden; `list_ticket_states` liefert sie, Namen mit Leerzeichen gehören in Anführungszeichen.
- **Dokumentation:** Die Suchendpunkte stehen nicht in den abgerufenen API-Seiten des Herstellers; ihr Verhalten stammt aus dem Quelltext und einem Lauf gegen Zammad 7.2.
- **Personenbezug:** Kundenname, E-Mail, Telefon und der Login am Ticket (oft die E-Mail-Adresse) sind personenbezogen, der Ticket-Titel kann Namen tragen. Der Suchbegriff `query` steht im Audit nur als `[REDACTED]`. Die Pseudonymisierung ist nicht vorbelegt; der Betreiber entscheidet, welche Felder er pseudonymisiert. Die Filter gelten nur auf dem Weg durch JanuaPort.
- **Erneuerung:** Das Token gehört dem Bot-Benutzer; erneuert wird dort, wo es entstanden ist: ein neues Token im Profil des Bots (oder per Konsole), das alte danach in Zammad löschen. Es gilt höchstens bis zum Ablaufdatum, das beim Anlegen gewählt wurde (empfohlen: 90 Tage); danach liefert jeder Aufruf 401. Das Datum gehört in einen Kalender, spätestens zwei Wochen vorher. Den neuen Wert gibt ein Mensch ein; er ersetzt das bestehende Credential `zammad` mit dem neuen Ablaufdatum (Admin-GUI unter Zugangsdaten, REST oder `jnpt credential set --name zammad`). Danach `admin_check_connector`, dann das alte Token in Zammad löschen.
- **Drosselung:** Der Hersteller nennt für selbst gehostete Instanzen keine festen Grenzen. JanuaPort bremst sich selbst auf etwa fünf Aufrufe je Sekunde.

## Quellen

- https://docs.zammad.org/en/latest/api/intro.html
- https://docs.zammad.org/en/latest/api/ticket/index.html
- https://docs.zammad.org/en/latest/api/user.html
- https://docs.zammad.org/en/latest/api/organization.html
- https://docs.zammad.org/en/latest/api/ticket/states.html

Geprüft am: 2026-12-02
