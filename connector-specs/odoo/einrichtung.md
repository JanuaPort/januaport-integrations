# Odoo anbinden

Einrichtungsanleitung für die Vorlage `odoo`: Kontakte, CRM-Leads, Projekte, Aufgaben, Stundenzettel und interne Notizen einer Odoo-19-Instanz über die JSON-2-Schnittstelle lesen und eng umrissen schreiben (auch Kontakte und Leads anlegen und ändern, Projekte mit Sprints anlegen und Dateien anhängen), mit eigenen Bot-Benutzern, die nur die Rechte der Werkzeuge haben.

## Voraussetzungen auf der Gegenseite

- **Odoo 19 (Community oder Enterprise);** frühere Fassungen kennen JSON-2 nicht.
- **Auf Odoo Online nur im Tarif „Custom".** Laut Odoo-Doku ist der Datenzugriff über die externe API nur in Custom-Tarifen möglich, nicht bei „One App Free" und „Standard"; vor jeder Zusage klären. Für selbst gehostete Instanzen nennt die Doku keine Einschränkung.
- **Die Vorlage deckt CRM, Projekte und Stammdaten ab, nicht den Verkauf.** Sie arbeitet auf Kontakten (`res.partner`), Leads (`crm.lead`) samt Stufen, Teams und Herkunft, Projekten und Aufgaben, Stundenzetteln, Mitarbeitenden (`hr.employee.public`), internen Benutzern (`res.users`, nur `id` und `name`), Projekt-Meilensteinen (`project.milestone`, ein Sprint), Anhängen (`ir.attachment` an Lead, Kontakt und Aufgabe) und Chatter-Notizen (`mail.message`). **Angebote und Aufträge (`sale.order`), Rechnungen, Lager und Einkauf kann sie weder lesen noch schreiben.** `search_contracts` liest `jnpt.contract`, ein eigenes Modell aus `jnpt_backoffice`; ohne dieses Modul gehört das Werkzeug bei der Anlage weggelassen.
- **Ein Administrator der Instanz,** der Benutzer, Rechtegruppen und API-Schlüssel anlegen darf.
- **Der Datenschutz ist geklärt.** Kontakte, Mitarbeiternamen und Stundentexte sind personenbezogen. Der Betreiber ist Verantwortlicher, JanuaPort bewertet das nicht für ihn.
- **Eine laufende JanuaPort-Anlage** mit Admin-MCP, in der die Vorlage im Katalog steht (`admin_list_catalog`).

## Was angelegt wird

1. **Eine eigene Rechtegruppe und ein Bot-Benutzer ohne Passwort** (keine Anmeldung über die Oberfläche; die Odoo-Doku empfiehlt einen eigenen Benutzer für Integrationen). Die Gruppe erlaubt nur:
   - **Lesen:** Kontakte, Leads samt Stufen, Teams und Herkunft (`crm.*`, `utm.*`), Projekte, Aufgaben, Stundenzettel, `hr.employee.public`, `jnpt.contract` (falls vorhanden) und die Hilfsmodelle, die Odoo mitliest.
   - **Anlegen:** Stundenzettel (`log_hours`) und Aufgaben (`create_task`).
   - **Ab 7.0.0:** Projekte und Meilensteine anlegen, Meilensteine ändern (Rechtegruppe Projekt/Nutzer), `res.users` lesen sowie Anhänge an Lead, Kontakt und Aufgabe anlegen und lesen. **Live gemessen (07.12.2026):** Meilensteine und Anhänge gehören an die Integration mit dem internen Chatter-Benutzer; der Share-Benutzer bekommt dort 403. `search_users` geht mit beiden. `create_project` braucht mehr als die Rolle Projekt/Nutzer: Der Chatter-Benutzer muss `project.project` und `account.analytic.account` **anlegen** dürfen (Odoo legt bei eingeschalteter Zeiterfassung zu jedem Projekt ein Analysekonto an), Ändern und Löschen braucht er nicht. Ohne dieses Recht legt ein Mensch das Projekt in Odoo an und schaltet die Meilensteine ein. **Achtung:** Die Rolle Projekt/Nutzer erlaubt von sich aus, Anhänge und Meilensteine zu löschen (live gemessen 07.12.2026). JanuaPort bietet dafür kein Werkzeug, mit dem Schlüssel direkt gegen Odoo geht es aber. Wer das ausschließen will, sperrt das Löschen für die Gruppe des Bots in Odoo selbst (eigenes Modul). **Portal:** JanuaPort setzt beim Anlegen eines Projekts weder Sichtbarkeit noch Follower; diese Felder lassen die Werkzeuge nicht zu. Die Rolle Projekt/Nutzer erlaubt dem Bot in Odoo aber, weitere Follower einzutragen (etwa den Kunden), womit das Projekt im Kundenportal sichtbar würde. Wer das ausschließen will, sperrt in Odoo für die Gruppe des Bots das Eintragen fremder Follower; dann gibt ein Mensch das Projekt für das Portal frei.
   - **Schreiben:** `crm.lead`, **nur das Feld `stage_id`** (`set_lead_stage`).
   - **Löschen: nirgends.** Der Bot hat keinen Mitarbeiter-Datensatz; deshalb verlangt `log_hours` die `employee_id`.
2. **Ein zweiter, interner Benutzer** für die vier Chatter-Werkzeuge und die fünf Kontakt- und Lead-Werkzeuge (`create_partner`, `update_partner`, `create_lead`, `update_lead`, `add_lead_comment`). Odoo zeigt interne Notizen nur internen Benutzern; dem Bot aus Punkt 1 verweigert es `mail.message` mit 403. Dieser Bot gehört in eine **zweite Integration** aus derselben Vorlage (Name `odoo-chatter`, eigenes Credential `odoo-chatter`), deren Token nur diese Werkzeuge bekommt. Seine Gruppe `group_jnpt_connector_chatter` (Modul `jnpt_backoffice`) darf an `res.partner` und `crm.lead` lesen, anlegen und ändern, **nie löschen**, und nur die Felder der Werkzeuge schreiben; ohne `sales_team.group_sale_salesman`. Bei Enterprise und Online ist ein interner Benutzer ein lizenzpflichtiger Platz.
3. **Je ein API-Schlüssel** für jeden der beiden Benutzer. Odoo zeigt ihn nur einmal.
4. **Eine JanuaPort-Integration aus der Vorlage** mit diesen Werkzeugen:

   | Werkzeug | Art | Modell |
   |---|---|---|
   | `check` | lesend | Probe (Sprache, Zeitzone, Benutzer) |
   | `search_partners`, `search_leads`, `count_leads`, `list_stages`, `search_projects`, `search_tasks`, `search_timesheets`, `search_contracts`, `search_employees` | lesend | wie oben |
   | `log_hours`, `create_task`, `set_lead_stage` | schreibend | Stundenzettel, Aufgabe, Stufe eines Leads |
   | `list_task_notes`, `list_partner_notes` | lesend | nur Chatter-Integration |
   | `add_task_note`, `add_lead_note` | schreibend | nur Chatter-Integration |
   | `create_partner`, `update_partner`, `create_lead`, `update_lead`, `add_lead_comment` | schreibend | Kontakt, Lead, freie Lead-Notiz; nur Chatter-Integration |
   | `search_users`, `search_milestones` | lesend | interne Benutzer (Besitzer eines Leads), Sprints eines Projekts (ab 7.0.0) |
   | `create_project`, `create_milestone`, `update_milestone` | schreibend | Projekt je Kunde mit aktiven Meilensteinen, Sprint anlegen und als erreicht markieren (ab 7.0.0) |
   | `list_lead_attachments`, `list_partner_attachments`, `list_task_attachments` | lesend | Anhänge eines Datensatzes, ohne Inhalt (ab 7.0.0) |
   | `attach_to_lead`, `attach_to_partner`, `attach_to_task` | schreibend | eine Datei (base64 oder aus einer Ablage, höchstens 5 MiB) an einen Datensatz hängen (ab 7.0.0) |

   Jede Suche liefert höchstens 50 Datensätze (Notizen 20) und blättert mit `offset`; Filter laufen über IDs, nie über Namen. Jedes Schreibwerkzeug braucht sein **eigenes Recht** (`admin_set_team_scopes`).

## Welche Werte JanuaPort braucht

Vorlagen: `odoo` (7.x)

| Wert | Geheim? | Woher | Wohin |
|---|---|---|---|
| Adresse der Instanz (`https://…`) | nein | der Betreiber | Basisadresse der Integration |
| Datenbankname | nein | Odoo | Instanzwert `database` der Integration (Kopfzeile `X-Odoo-Database`) |
| **API-Schlüssel des Bot-Benutzers** | **ja** | Benutzerprofil des Bots, einmal sichtbar | **nur** in den Vault, Name `odoo` |
| **API-Schlüssel des Chatter-Benutzers** | **ja** | Benutzerprofil des Chatter-Bots | **nur** in den Vault, Name `odoo-chatter` |

Eine KI legt die Integration mit `admin_create_integration` an (Vorlage `odoo`, Lese- und Schreibwerkzeuge getrennt, Basisadresse, `instance` mit `database`); verlangt die Anlage eine Freigabe für Zieladressen, bittet sie den Menschen darum. Die Vorlage trägt die Platzhalter `mycompany.example.com` und `mycompany`. Im selben Docker-Netz steht in der Basisadresse der Dienstname mit Port (Klartext-HTTP nur dort, sonst `https`).

**Die API-Schlüssel gibt ausschließlich ein Mensch ein**, über die Admin-GUI, die REST-Schnittstelle oder die Kommandozeile (`jnpt credential set --name odoo`, Wert über die Standardeingabe). Die KI fragt nie danach; sie kann mit `admin_prepare_credential` nur die leere Stelle im Vault anlegen.

## Prüfen

1. `admin_check_connector` für die neue Integration. Die vierte Stufe ruft `check` auf; sie belegt, dass Adresse, Datenbank und Schlüssel stimmen.
2. **Gegenproben direkt gegen Odoo:** Mit dem Bot-Schlüssel muss Löschen 403 liefern, ebenso `crm.lead/write` mit einem anderen Feld als `stage_id`. Mit dem Chatter-Schlüssel muss `unlink` an `res.partner` und `crm.lead` scheitern, ebenso `active` am Lead.
3. `search_leads` und `search_timesheets` einmal mit Filter; bei der Chatter-Integration eine Notiz an einer Testaufgabe lesen und schreiben.
3a. **Ab 7.0.0, je Integration getrennt:** `search_users` mit und ohne Suchtext (nur interne Benutzer), ein Testprojekt mit `create_project`, einen Sprint mit `create_milestone` und eine kleine PDF-Datei mit `attach_to_lead` an einen Test-Lead; danach `list_lead_attachments`. Antwortet ein Werkzeug mit 403, fehlt dem Benutzer dieser Integration das Recht: Werkzeug dort nicht vergeben. Prüfen Sie mit dem Bot-Schlüssel `unlink` an `ir.attachment`, `project.project` und `project.milestone`: Ohne eigene Sperre in Odoo gelingt es bei Anhängen und Meilensteinen (siehe oben).
4. Erst danach vergibt der Mensch die Lese-Berechtigung und, getrennt, jede Schreibberechtigung (`admin_set_team_scopes`).

| Meldung | Meist die Ursache |
|---|---|
| HTTP 401 | Schlüssel falsch, widerrufen oder **abgelaufen**. |
| HTTP 403 | Dem Bot fehlt ein Recht, oder die Chatter-Werkzeuge laufen mit dem Bot ohne internen Status. |
| HTTP 422 | Odoo lehnt die Werte ab. |
| HTTP 500 | Eine kaputte Abfrage, etwa eine Domäne mit fehlendem Zweig. |

Stand: Live belegt sind die Werkzeuge bis zur Chatter-Fassung sowie die fünf Kontakt- und Lead-Werkzeuge (02.12.2026) gegen Odoo 19 Community. Aus 7.0.0 live belegt (07.12.2026, Chatter-Benutzer): `search_users`, `search_milestones`, die drei attach- und die drei Listen-Werkzeuge, der Weg über eine Ablage sowie die Absagen vor dem Request (Datum, base64, `mimetype`, Pflichtfelder). Am 08.12.2026 kamen `create_project`, `create_milestone`, `update_milestone` und `create_task` mit `milestone_id` dazu, mit dem zusätzlichen Anlege-Recht für Projekte und Analysekonten. `count_leads` und `add_lead_note` sind im Vertragstest belegt, **live nicht verifiziert**.

## Grenzen und Datenschutz

- **Kein Verkauf, kein Löschen, kein Archivieren, kein Versand.** Keine Aktionen, keine Mails; an Leads Stufe (`set_lead_stage`), Status-Notiz und freie Notiz (`add_lead_comment`, nur Text, ohne Empfänger).
- **Kontakte und Leads (ab 5.0.0):** Jedes der fünf Werkzeuge hat eine feste Feldliste. Erst `search_partners` bzw. `search_leads` aufrufen: Odoo prüft keine Dubletten. Ein nicht gesetztes Feld bleibt unverändert, Leeren geht nicht. `update_partner` kennt `parent_id` und `is_company` nicht (sonst hinge ein Portal-Kunde unter einer fremden Firma); `email` und `street` ändert die KI nur auf ausdrückliche Anweisung, denn dorthin gehen Rechnungen. Es gibt kein `bank_ids`, `vat`, keine Werbesperre, kein `active`. `legal_basis` (enum), `data_source`, `consent_date` (genau YYYY-MM-DD, sonst Absage vor dem Request), `consent_proof` wirken nur mit `jnpt_backoffice`; bei `consent` sind Datum und Nachweis Pflicht. JanuaPort prüft nicht, ob eine Rechtsgrundlage stimmt. `create_lead` immer mit `user_id` (aus `search_users`) und `team_id`, sonst wird der Bot Verantwortlicher. Ein geleakter Schlüssel des internen Bots kann außerhalb von JanuaPort anlegen und ändern, nicht löschen.
- **`add_lead_note` hat keinen Freitext:** Der Text ist „Status-Notiz (JanuaPort): <Grund>", der Grund ein `enum` (`antwort_extern`, `kein_bedarf`). **`set_lead_stage`, `add_lead_note` und die fünf neuen Werkzeuge haben einen Tagesdeckel von 50 Versuchen** je Integration und Werkzeug (UTC-Tag, im Speicher). Ein Stufenwechsel verschickt auf der geprüften Instanz keine Mail; bei einer anderen Instanz vorher prüfen, ob Automatisierungen daran hängen.
- **Sprints (ab 7.0.0):** Ein Projekt je Kunde, ein Sprint ist ein Meilenstein mit Stichtag (`deadline`, genau YYYY-MM-DD); Aufgaben hängen über `milestone_id` daran. `search_milestones` verlangt immer `project_id`. Keine Angebote, keine Rechnungen, kein Löschen. `create_project`, `create_milestone` und `update_milestone` haben den Tagesdeckel von 50.
- **Anhänge (ab 7.0.0):** an Lead, Kontakt und Aufgabe, nie an ein anderes Modell, nie öffentlich, nie als Link. Die Datei kommt als base64 (`datas`, höchstens 5 MiB, sonst Absage ohne Request) oder, für eine KI ohne Zugriff auf die Bytes, über eine Ablage (`datas_ablage` und `datas_datei`; der Aufrufer braucht dort das Leserecht). Im Audit stehen nur Größe und SHA-256, nie der Inhalt; der Dateiname ist redigiert. `mimetype` ist eine Auswahl (PDF, PNG, JPEG, DOCX, XLSX, Text, CSV) und die Angabe der KI, kein Beleg. Die Listen-Werkzeuge liefern nie den Inhalt. Kein Löschen oder Ändern eines Anhangs. Tagesdeckel 50 je attach-Werkzeug.
- **`count_leads`** liefert Zahlen nach Team, Stufe, Herkunft, Kampagne und Zeitraum, auch archivierter Leads, ohne Personenfelder.
- **Chatter:** nur interne Notizen, nur `id`, `date`, `body` (auf 2000 Zeichen gekürzt, Odoo-HTML), kein Autor, keine Mails; sie können Kundentext enthalten. Geschrieben wird nur ohne Empfänger.
- **Personenbezug:** Kontakte, Mitarbeiternamen, Stundentexte, Notizen. Beschreibung, Notiztext, Suchtext, Namen und die Personenfelder der Kontakt- und Lead-Werkzeuge (E-Mail, Telefon, Anschrift, Nachweis) stehen in `redact_params`: Das Audit nennt die Feldnamen, die Werte nur redigiert. Die Pseudonymisierung ist nicht vorbelegt, ein Notiz-Scan findet keine Namen. Die Filter gelten nur durch JanuaPort: Wer den Schlüssel direkt gegen Odoo nutzt, kann als interner Benutzer den sichtbaren Chatter lesen und Nachrichten an Kunden senden.
- **Fehlertexte** von Odoo (mit Python-Spur) erreichen die KI nicht.
- **Der Schlüssel läuft nach höchstens drei Monaten ab.** **Erneuern** heißt: im Profil des Benutzers einen neuen Schlüssel erzeugen, den alten widerrufen; ein Mensch ersetzt das Credential `odoo` (bzw. `odoo-chatter`) durch den neuen Wert, mit neuem Ablaufdatum im Kalender (Admin-GUI, REST oder `jnpt credential set --name odoo`), danach `admin_check_connector`.
- **Drosselung:** JanuaPort bremst sich selbst auf etwa zwei Aufrufe je Sekunde.

## Quellen

- https://www.odoo.com/documentation/19.0/developer/reference/external_api.html
- https://www.odoo.com/pricing

Geprüft am: 2026-12-08
