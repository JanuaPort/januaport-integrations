# Odoo anbinden

Einrichtungsanleitung für die Vorlage `odoo`: Kontakte, CRM-Leads, Projekte, Aufgaben, Stundenzettel und interne Notizen einer Odoo-19-Instanz über die JSON-2-Schnittstelle lesen und eng umrissen schreiben, mit einem eigenen Bot-Benutzer, der nur die Rechte der Werkzeuge hat.

## Voraussetzungen auf der Gegenseite

- **Odoo 19 (Community oder Enterprise).** Die JSON-2-Schnittstelle gibt es dort; frühere Fassungen kennen sie nicht.
- **Auf Odoo Online nur im Tarif „Custom".** Die Odoo-Doku sagt wörtlich, der Datenzugriff über die externe API sei nur in Custom-Tarifen möglich; die Preisseite führt „External API" nur beim Tarif Custom auf, nicht bei „One App Free" und „Standard". Das ist vor jeder Zusage zu klären. Für selbst gehostete Instanzen nennt die Doku diese Einschränkung nicht.
- **Die Vorlage deckt CRM, Projekte und Stammdaten ab, nicht den Verkauf.** Sie arbeitet auf diesen Modellen: Kontakte (`res.partner`), Leads (`crm.lead`) samt Stufen, Teams und Herkunft (`crm.stage`, `crm.team`, `utm.*`), Projekte und Aufgaben (`project.project`, `project.task`), Stundenzettel (`account.analytic.line`), Mitarbeitende (`hr.employee.public`) und Chatter-Notizen (`mail.message`). **Angebote und Aufträge (`sale.order`), Rechnungen, Lager und Einkauf kann sie weder lesen noch schreiben.** `search_contracts` liest `jnpt.contract`, ein eigenes Modell, das Standard-Odoo nicht hat; ohne dieses Modul antwortet das Werkzeug mit einem Fehler und gehört bei der Anlage weggelassen.
- **Ein Administrator der Instanz,** der Benutzer, Rechtegruppen und API-Schlüssel anlegen darf.
- **Der Datenschutz ist geklärt.** Kontakte, Mitarbeiternamen und Stundentexte sind personenbezogen. Der Betreiber ist Verantwortlicher, JanuaPort bewertet das nicht für ihn.
- **Eine laufende JanuaPort-Anlage** mit Admin-MCP, in der die Vorlage im Katalog steht (`admin_list_catalog`).

## Was angelegt wird

1. **Eine eigene Rechtegruppe und ein Bot-Benutzer ohne Passwort** (keine Anmeldung über die Oberfläche; die Odoo-Doku empfiehlt einen eigenen Benutzer für Integrationen). Die Gruppe erlaubt nur:
   - **Lesen:** Kontakte, `crm.lead`, `crm.stage`, `crm.team`, `utm.source`, `utm.medium`, `utm.campaign`, Projekte, Aufgaben, Stundenzettel, `hr.employee.public`, `jnpt.contract` (falls vorhanden) und die Hilfsmodelle, die Odoo beim Lesen dieser Felder mitliest.
   - **Anlegen:** Stundenzettel (`log_hours`) und Aufgaben (`create_task`).
   - **Schreiben:** `crm.lead`, **nur das Feld `stage_id`** (`set_lead_stage`).
   - **Löschen: nirgends.** Der Bot hat keinen Mitarbeiter-Datensatz; deshalb verlangt `log_hours` die `employee_id` der Person, die gearbeitet hat.
2. **Ein zweiter, interner Benutzer nur für den Chatter,** wenn die vier Chatter-Werkzeuge gebraucht werden. Odoo zeigt interne Notizen nur internen Benutzern; dem Bot aus Punkt 1 verweigert es `mail.message` mit 403. Der Chatter-Bot ist ein interner Benutzer mit Projekt-Benutzerrecht und gehört in eine **zweite Integration** aus derselben Vorlage (Name `odoo-chatter`, eigenes Credential `odoo-chatter`), deren Token nur die vier Chatter-Werkzeuge bekommt. Bei Enterprise und Online ist ein interner Benutzer ein lizenzpflichtiger Platz. Für `add_lead_note` braucht er zusätzlich Lesen auf `crm.lead` und die Erlaubnis, an Leads interne Notizen zu posten, ohne Schreibrecht; dafür ist auf Standard-Odoo kein Weg nachgewiesen: **offen**.
3. **Je ein API-Schlüssel** für jeden der beiden Benutzer. Odoo zeigt ihn nur einmal.
4. **Eine JanuaPort-Integration aus der Vorlage** mit diesen Werkzeugen:

   | Werkzeug | Art | Modell |
   |---|---|---|
   | `check` | lesend | Probe (Sprache, Zeitzone, Benutzer) |
   | `search_partners`, `search_leads`, `count_leads`, `list_stages`, `search_projects`, `search_tasks`, `search_timesheets`, `search_contracts`, `search_employees` | lesend | wie oben |
   | `log_hours`, `create_task`, `set_lead_stage` | schreibend | Stundenzettel, Aufgabe, Stufe eines Leads |
   | `list_task_notes`, `list_partner_notes` | lesend | nur Chatter-Integration |
   | `add_task_note`, `add_lead_note` | schreibend | nur Chatter-Integration |

   Jede Suche liefert höchstens 50 Datensätze (Notizen 20) und blättert mit `offset`; Filter laufen über IDs, nie über Namen von Stufen. Jedes Schreibwerkzeug braucht sein **eigenes Recht** (`admin_set_team_scopes`).

## Welche Werte JanuaPort braucht

Vorlagen: `odoo` (4.x)

| Wert | Geheim? | Woher | Wohin |
|---|---|---|---|
| Adresse der Instanz (`https://…`) | nein | der Betreiber | Basisadresse der Integration |
| Datenbankname | nein | Odoo | Instanzwert `database` der Integration (Kopfzeile `X-Odoo-Database`) |
| **API-Schlüssel des Bot-Benutzers** | **ja** | Benutzerprofil des Bots, einmal sichtbar | **nur** in den Vault, Name `odoo` |
| **API-Schlüssel des Chatter-Benutzers** | **ja** | Benutzerprofil des Chatter-Bots | **nur** in den Vault, Name `odoo-chatter` |

Eine KI legt die Integration mit `admin_create_integration` an (Vorlage `odoo`, Lese- und Schreibwerkzeuge getrennt, Basisadresse, `instance` mit `database`); verlangt die Anlage dafür eine Freigabe für Zieladressen, bittet sie den Menschen darum. Die Vorlage trägt die Platzhalter `mycompany.example.com` und `mycompany`. Läuft Odoo im selben Docker-Netz, steht in der Basisadresse der Dienstname mit Port; Klartext-HTTP nur innerhalb eines solchen Netzes, sonst `https`.

**Die API-Schlüssel gibt ausschließlich ein Mensch ein**, über die Admin-GUI, die REST-Schnittstelle oder die Kommandozeile (`jnpt credential set --name odoo`, Wert über die Standardeingabe). Die KI fragt nie danach und schreibt sie nirgends hin. Sie kann mit `admin_prepare_credential` nur die leere Stelle im Vault anlegen.

## Prüfen

1. `admin_check_connector` für die neue Integration. Die vierte Stufe ruft `check` auf; sie belegt, dass Adresse, Datenbank und Schlüssel stimmen.
2. **Gegenproben direkt gegen Odoo mit dem Bot-Schlüssel:** Löschen eines Datensatzes muss 403 liefern; `crm.lead/write` mit einem anderen Feld als `stage_id` ebenfalls.
3. `search_leads` und `search_timesheets` einmal mit Filter; bei der Chatter-Integration eine Notiz an einer Testaufgabe lesen und schreiben.
4. Erst danach vergibt der Mensch die Lese-Berechtigung und, getrennt, jede Schreibberechtigung (`admin_set_team_scopes`).

| Meldung | Meist die Ursache |
|---|---|
| HTTP 401 | Schlüssel falsch, widerrufen oder **abgelaufen**. |
| HTTP 403 | Dem Bot fehlt ein Recht, oder die Chatter-Werkzeuge laufen mit dem Bot ohne internen Status. |
| HTTP 422 | Odoo lehnt die Werte ab. |
| HTTP 500 | Eine kaputte Abfrage, etwa eine Domäne mit fehlendem Zweig. |

Stand: Live belegt sind die Lese- und Schreibwerkzeuge bis zur Chatter-Fassung gegen eine Odoo-19-Community-Instanz. `count_leads` und `add_lead_note` sind gebaut und im Vertragstest belegt, **live nicht verifiziert**.

## Grenzen und Datenschutz

- **Kein Verkauf, kein Löschen, kein Versand.** Keine Aktionen, keine Mails, keine Kontakte oder Leads anlegen oder ändern, an Leads nur die Stufe und die feste Status-Notiz.
- **`add_lead_note` hat keinen Freitext:** Der Text ist „Status-Notiz (JanuaPort): <Grund>", der Grund ein `enum` (`antwort_extern`, `kein_bedarf`). **`set_lead_stage` und `add_lead_note` haben einen Tagesdeckel von 50 Versuchen** je Integration und Werkzeug (UTC-Tag, im Serverprozess, nach Neustart bei null). Ein Stufenwechsel verschickt auf der geprüften Instanz keine Mail; bei einer anderen Instanz vorher prüfen, ob Automatisierungen am Stufenwechsel hängen.
- **`count_leads`** liefert Zahlen nach Team, Stufe, Herkunft, Kampagne und Zeitraum, einschließlich archivierter Leads, ohne Name, Kontakt, Verantwortlichen.
- **Chatter:** nur interne Notizen, nur `id`, `date`, `body` (Text auf 2000 Zeichen gekürzt, als Odoo-HTML), kein Autor, keine eingehenden Mails. Notizen können hineinkopierten Kundentext enthalten. Geschrieben wird nur eine interne Notiz ohne Empfänger.
- **Personenbezug:** Kontakte (E-Mail, Telefon), Mitarbeiternamen, Stundentexte und Notizen. Aufgabenbeschreibung, Notiztext, Suchtext und Namen von Aufgaben und Stundenzetteln stehen in `redact_params` und erscheinen im Audit nur redigiert. Die Pseudonymisierung ist nicht vorbelegt, ein Notiz-Scan findet keine Namen. Die Filter gelten nur auf dem Weg durch JanuaPort: Wer den Schlüssel direkt gegen Odoo nutzt, kann als interner Benutzer den ganzen sichtbaren Chatter lesen und Nachrichten an Kunden senden.
- **Fehlertexte** von Odoo (mit Python-Spur) erreichen die KI nicht.
- **Der Schlüssel läuft nach höchstens drei Monaten ab;** die Odoo-Doku sagt, länger gültige Schlüssel gebe es nicht. **Erneuern** heißt: im Profil des jeweiligen Benutzers einen neuen Schlüssel erzeugen und den alten widerrufen. Ein Mensch ersetzt dann das Credential `odoo` (bei der Chatter-Integration `odoo-chatter`) durch den neuen Wert, mit dem neuen Ablaufdatum im Kalender (Admin-GUI unter Credentials, REST oder `jnpt credential set --name odoo`), danach `admin_check_connector`.
- **Drosselung:** keine dokumentierten Grenzen; JanuaPort bremst sich selbst auf etwa zwei Aufrufe je Sekunde.

## Quellen

- https://www.odoo.com/documentation/19.0/developer/reference/external_api.html
- https://www.odoo.com/pricing

Geprüft am: 2026-12-02
