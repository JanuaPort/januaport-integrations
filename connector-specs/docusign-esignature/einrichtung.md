# DocuSign eSignature anbinden

Einrichtungsanleitung für die Vorlage `docusign-esignature`: Umschläge, Empfänger und Vorlagen eines DocuSign-Kontos lesen, Umschlagstatus verfolgen, einen Umschlag aus einer Vorlage senden. Anmeldung über einen technischen Benutzer (JWT-Bearer mit RSA-Schlüssel).

## Voraussetzungen auf der Gegenseite

- **Ein DocuSign-Konto**, zum Ausprobieren ein Entwicklerkonto (Sandbox). Die Vorlage zeigt auf die Sandbox (Signaturen dort sind nicht rechtsverbindlich); Produktion siehe unten.
- **Jemand, der im Konto Apps und Schlüssel anlegen darf**, und jemand, der als technischer Benutzer im Browser zustimmen kann.
- **Mindestens eine DocuSign-Vorlage** mit benannter Unterzeichner-Rolle. Jede Mail geht im Namen des technischen Benutzers an echte Empfänger; der Betreiber ist Verantwortlicher.
- **Eine laufende JanuaPort-Anlage** mit Admin-MCP, in der die Vorlage im Katalog steht (`admin_list_catalog`).

## Was angelegt wird

Es entstehen sechs Dinge, alle auf ein Konto und einen Benutzer begrenzt.

1. **Eine eigene App bei DocuSign (Integration Key).** Eigene App nur für JanuaPort, damit sich Zugriff und Schlüssel einzeln widerrufen lassen. Für die einmalige Zustimmung braucht die App eine Weiterleitungsadresse; sie wird nie aufgerufen, ein Platzhalter genügt.
2. **Ein RSA-Schlüsselpaar der App.** DocuSign zeigt den privaten Schlüssel genau einmal; der öffentliche bleibt bei DocuSign. Der private Schlüssel entsteht beim Menschen und geht nur über den menschlichen Geheimnisweg in den Vault (siehe unten), nie über eine KI und in keine Datei.
3. **Ein technischer Benutzer, in dessen Namen alles läuft**. Er ist Absender der Umschläge und sieht nur, was sein Konto erlaubt. **Das ist die eigentliche Grenze:** Die Scopes `signature impersonation` sind grob, sie gelten für alles, was dieser Benutzer darf. Deshalb bekommt er das engste Berechtigungsprofil, das die benötigten Vorlagen sehen und Umschläge senden darf, und Zugriff nur auf die gebrauchten Vorlagen. Welches Standardprofil genügt, klärt das Entwicklerkonto.
4. **Die einmalige Zustimmung** nur durch den technischen Benutzer selbst zu den Scopes `signature impersonation`. Keine Organisations-Zustimmung: Sie gälte für jeden Benutzer der Domäne, und ein abgeflossener Schlüssel könnte dann im Namen jedes Benutzers senden, Administratoren eingeschlossen. Ohne sie lehnt DocuSign die Anmeldung mit `consent_required` ab; Neues wirkt erst nach einigen Minuten.
5. **Eine JanuaPort-Integration aus der Vorlage** mit sechs Werkzeugen:

| Werkzeug | Art | DocuSign-Aufruf | Recht auf der Gegenseite |
|---|---|---|---|
| `list_envelopes_changed` | lesend | Umschläge mit Statusänderung seit `from_date` | Umschläge sehen, die dem Benutzer zugänglich sind |
| `get_envelope` | lesend | ein Umschlag mit Status, Betreff, Zeitpunkten | wie oben |
| `list_recipients` | lesend | Unterzeichner und Kopien eines Umschlags | wie oben |
| `list_templates` | lesend (Prüfaufruf) | Vorlagen des Kontos | Vorlagen sehen |
| `get_template_fields` | lesend | Rollen und Textfeld-Labels einer Vorlage | Vorlagen sehen |
| `send_from_template` | **schreibend** | legt einen Umschlag aus einer Vorlage an, füllt bis zu fünf Textfelder, sendet sofort | Umschläge senden, die gewählte Vorlage nutzen |

   Die Konto-ID steht fest in der Adresse, nie als Parameter. Ein zweites Konto braucht eine zweite Integration mit eigener App.
6. **Die Rechte in JanuaPort** (`admin_set_team_scopes`). `send_from_template` braucht das werkzeuggenaue Recht `docusign-esignature:send_from_template`; das Recht auf die ganze Integration genügt dafür nicht. Tagesdeckel: 20 Versuche.

**Nicht vergeben werden:** Kontoverwaltung, Dokumente herunterladen, eigene Dokumente senden, Webhooks, Stornieren (bei DocuSign selbst).

## Welche Werte JanuaPort braucht

Vorlagen: `docusign-esignature` (2.x)

| Wert | Geheim? | Woher | Wohin |
|---|---|---|---|
| Integration Key (Client-ID) | nein | App bei DocuSign | Zielwert `client_id` der Integration |
| Konto-ID (API Account ID) | nein | Kontodaten bei DocuSign | Ende der Basisadresse |
| User-ID des technischen Benutzers | nein | Benutzerdaten bei DocuSign | `auth.jwt.subject` in der Spec-Datei |
| **Privater RSA-Schlüssel (PEM)** | **ja** | DocuSign, einmal sichtbar | **nur** in den Vault, Name `docusign-esignature` |

Die Vorlage trägt für Konto-ID, Integration Key und User-ID die Null-GUID `00000000-0000-0000-0000-000000000000` als Platzhalter; die Aktivierung lehnt sie ab, solange eine davon steht.

**Aktivierungsfelder sind nur Basisadresse (Konto-ID) und `client_id`. Das JWT-Subjekt ist keines.** Eine KI kommt mit `admin_create_integration` allein nicht ans Ziel (Platzhalter im Subjekt). Der Weg ist ein Mensch mit der Kommandozeile: die Vorlage als Datei kopieren, die drei Werte eintragen und mit `jnpt connector add --file` laden. Das gilt nur für Integrationen im Besitz der Firma; Team-Integrationen und eigene Team-Specs mit diesem Anmeldeverfahren weist JanuaPort ab.

**Der private Schlüssel gehört ausschließlich einem Menschen**, über die Admin-GUI (Rolle „Privater Schlüssel (JWT)“), die REST-Schnittstelle oder die Kommandozeile (`jnpt credential set --name docusign-esignature`, PEM über die Standardeingabe). Die KI fragt nie danach und schreibt ihn nirgends hin. Die KI legt mit `admin_prepare_credential` nur die leere Stelle an.

**Sandbox → Produktion:** App zur Prüfung einreichen; die Übernahme kopiert den Integration Key, Schlüssel und Weiterleitungsadresse sind neu einzutragen. Token-Adresse wird `https://account.docusign.com/oauth/token`; Host und Konto-ID der Basisadresse liefert `/oauth/userinfo` (`base_uri`, `account_id`): `<base_uri>/restapi/v2.1/accounts/<account_id>`. Die Zustimmung wird mit dem Produktions-Host wiederholt; das geht nur über eine angepasste Datei.

## Prüfen

1. `admin_check_connector` für die neue Integration. Die vierte Stufe ruft `list_templates` wirklich auf und belegt Schlüssel, Zustimmung und Konto-ID.
2. `list_envelopes_changed` mit `from_date` (ISO 8601, UTC, `2026-11-20T00:00:00Z`) liefert 200.
3. **Gegenprobe Schreiben:** Ein Zugang mit dem Recht auf die ganze Integration, aber ohne `docusign-esignature:send_from_template`, darf nicht senden.
4. **Probelauf Senden:** DocuSign kennt keinen Trockenlauf. In der Sandbox mit einer eigenen Adresse senden, `list_envelopes_changed` zeigt den Umschlag als `sent`, danach den Umschlag bei DocuSign stornieren.
5. Danach vergibt der Mensch die Rechte (`admin_set_team_scopes`).

| Meldung | Meist die Ursache |
|---|---|
| `consent_required` (Token-Bezug, HTTP 400) | Der technische Benutzer hat nicht zugestimmt, oder zu anderen Scopes. |
| `invalid_grant` | Subjekt (User-ID) falsch, Schlüssel passt nicht zur App, oder neuer Schlüssel und neue Zustimmung wirken noch nicht (einige Minuten warten). |
| `invalid_client`, `invalid_scope` | Integration Key falsch oder App ohne die Scopes. |
| HTTP 401 | Host von Token- und Basisadresse passen nicht (Sandbox gegen Produktion). |
| HTTP 403 | Der technische Benutzer darf Umschlag oder Vorlage nicht sehen oder senden. |
| HTTP 404 | Konto-ID, Umschlag- oder Vorlagen-ID gibt es nicht. |
| HTTP 400 | `from_date` fehlt oder ist kein Zeitpunkt; beim Senden fehlt die Rolle in der Vorlage oder die Adresse ist ungültig. |
| HTTP 429 | DocuSign drosselt; JanuaPort wiederholt nicht. |


## Grenzen und Datenschutz

- **Senden ist nicht rückholbar und nicht idempotent.** DocuSign mailt den Unterzeichner sofort; ein wiederholter Aufruf sendet einen zweiten Umschlag. Nach einem unklaren Ergebnis zuerst `list_envelopes_changed` ansehen. Grenze: das werkzeuggenaue Recht und der Tagesdeckel.
- **Ein Unterzeichner je Aufruf**, in einer Rolle der Vorlage. Rolle und Labels der Textfelder liefert `get_template_fields`; nur Textfelder, andere Feldarten nicht. Zu unbekannten Labels schweigt die Referenz. Status wird nicht je Umschlag abgefragt: DocuSign erlaubt je Umschlag höchstens eine Statusabfrage alle 15 Minuten. Der Agent merkt sich den Zeitpunkt seines letzten Aufrufs und gibt ihn als `from_date` mit.
- **Drosselung:** 3.000 Aufrufe je Stunde und Konto (alle Integrationen teilen sie); JanuaPort hält 1,2 s Abstand.
- **Personenbezug:** Name und E-Mail von Unterzeichnern stehen in Empfängerlisten; `signer_name`, `signer_email` und die Feldwerte sind im Audit geschwärzt. Ablehnungsgrund, Betreff und Feldwerte sind Freitext. Antworten sind feste Auswahlen ohne Dokument-Adressen, Absender, Zugangscodes, Notizen. Pseudonymisierung ist nicht vorbelegt; der Betreiber entscheidet.
- **Kein angemeldeter Mensch beim Zugriff:** Das Token entsteht aus dem Schlüssel; Anmelderegeln des Benutzers (etwa eine zweite Stufe) greifen nicht.
- **Erneuerung des Schlüssels:** Er gehört zur App (Integration Key); dort entsteht ein neues Paar (bis zu fünf je App), das alte wird nach dem Wechsel entfernt. Eine Höchstlaufzeit nennt die geprüfte Doku nicht; JanuaPort zeigt weder Fingerprint noch Ablauf an. Der neue private Schlüssel ersetzt durch einen Menschen das Credential gleichen Namens (Admin-GUI unter Zugangsdaten, REST oder `jnpt credential set --name docusign-esignature`), danach `admin_check_connector`.

## Quellen

- https://developers.docusign.com/platform/auth/jwt-get-token/
- https://developers.docusign.com/platform/auth/consent/
- https://developers.docusign.com/docs/esign-rest-api/esign101/rules-and-limits/
- https://developers.docusign.com/docs/esign-rest-api/go-live/
- https://developers.docusign.com/docs/esign-rest-api/reference/envelopes/envelopes/create/
- https://developers.docusign.com/docs/esign-rest-api/reference/envelopes/envelopes/liststatuschanges/
- https://developers.docusign.com/docs/esign-rest-api/reference/envelopes/enveloperecipients/list/
- https://developers.docusign.com/docs/esign-rest-api/reference/templates/templates/list/
- https://developers.docusign.com/docs/esign-rest-api/reference/templates/templaterecipients/list/

Geprüft am: 2026-12-02
