# HubSpot anbinden

Einrichtungsanleitung für die Vorlage `hubspot`: Kontakte, Firmen und Deals eines HubSpot-CRM-Kontos suchen und lesen, mit einem Zugriffstoken, das genau drei Leserechte trägt.

## Voraussetzungen auf der Gegenseite

- **Ein HubSpot-Konto mit CRM.** Der kostenlose Tarif genügt; die Endpunkte der Vorlage stehen laut Hersteller ab „Free“ bereit.
- **Ein Mensch mit Super-Admin-Rolle im Konto**, oder, bei Schlüsseln der neuen Entwicklerplattform, mit dem Recht, Service-Schlüssel zu verwalten. Nur diese Rollen legen das Zugriffstoken an und sehen es.
- **Die Zugangsart ist geklärt.** HubSpot lässt seit dem 26.10.2026 keine neuen „Legacy Private Apps“ mehr anlegen; bestehende laufen weiter. Neue Konten brauchen ein Token der neuen Plattform: ein Service-Schlüssel oder das statische Token einer Ein-Konto-App. Die Vorlage braucht nur ein Bearer-Token mit den drei Leserechten unten; wie es entstanden ist, ist ihr gleich. Dass die Vorlage gegen ein Token der neuen Plattform läuft, ist **nicht verifiziert**.
- **Der Datenschutz ist geklärt.** Kontakte tragen Namen, E-Mail-Adressen und Telefonnummern. Der Betreiber ist Verantwortlicher, JanuaPort bewertet das nicht für ihn.
- **Eine laufende JanuaPort-Anlage** mit Admin-MCP, in der die Vorlage im Katalog steht (`admin_list_catalog`).

## Was angelegt wird

Es entstehen zwei Dinge.

1. **Ein eigener Zugang in HubSpot, nur für JanuaPort, mit genau drei Rechten:** `crm.objects.contacts.read`, `crm.objects.companies.read` und `crm.objects.deals.read`. Das letzte deckt laut Spec auch die Deal-Pipelines ab. **Kein `…write`-Recht** und keine Webhooks. Eigener Zugang, damit sich Rechte und Rotation unabhängig von anderen Integrationen entscheiden lassen. Selbst wenn jemand die Vorlage um einen schreibenden Aufruf erweiterte, wiese HubSpot ihn ohne Schreibrecht ab: Das ist die zweite Sicherung neben der Vorlage.
2. **Eine JanuaPort-Integration aus der Vorlage** mit acht Werkzeugen, alle lesend:

| Werkzeug | Zweck | Recht |
|---|---|---|
| `search_contacts` | Kontakte nach Vorname, Nachname oder E-Mail suchen | `crm.objects.contacts.read` |
| `get_contact` | ein Kontakt samt Kennungen verknüpfter Firmen und Deals; auch per E-Mail-Adresse | `crm.objects.contacts.read` |
| `search_companies` | Firmen nach Name oder Domain suchen | `crm.objects.companies.read` |
| `get_company` | eine Firma samt Kennungen verknüpfter Deals | `crm.objects.companies.read` |
| `list_company_contacts` | Kennungen der Kontakte einer Firma, ohne Namen | `crm.objects.companies.read` |
| `list_deals` | Deals auflisten, ohne Filter | `crm.objects.deals.read` |
| `get_deal` | ein Deal samt Kennungen verknüpfter Firmen und Kontakte | `crm.objects.deals.read` |
| `list_deal_pipelines` | Pipelines und Stufen; übersetzt die Kennungen aus den Deals in Namen; zugleich die Probe | `crm.objects.deals.read` |

Welche Rechte HubSpot für das Lesen von Verknüpfungen zusätzlich fordert, ist **nicht verifiziert**: Die Zuordnung in der Tabelle folgt der Spec, nicht einem Live-Lauf.

Die Vorlage hat **keinen Schreibweg**: kein Anlegen und kein Ändern von Kontakten, Firmen oder Deals. Wer schreiben will, braucht eine andere Vorlage.

## Welche Werte JanuaPort braucht

Vorlagen: `hubspot` (1.x)

| Wert | Geheim? | Woher | Wohin |
|---|---|---|---|
| Adresse der API | nein | fest `api.hubapi.com`; das Konto ergibt sich aus dem Token | in der Vorlage, nichts einzutragen |
| **Zugriffstoken** | **ja** | HubSpot, beim Anlegen des Zugangs | **nur** in den Vault, Name `hubspot` |

Die Vorlage hat keine Instanzfelder. Eine KI legt die Integration mit `admin_create_integration` an (Vorlage `hubspot`, die acht Lese-Werkzeuge, Credential-Name `hubspot`).

**Das Token gibt ausschließlich ein Mensch ein**, über die Admin-GUI, die REST-Schnittstelle oder die Kommandozeile (`jnpt credential set --name hubspot`, Wert über die Standardeingabe). Die KI fragt nie danach und schreibt es nirgends hin. Sie kann mit `admin_prepare_credential` nur die leere Stelle im Vault anlegen.

## Prüfen

**Stand: gebaut, live nicht belegt.** Die Vorlage ist gegen die HubSpot-Dokumentation geschrieben und durch Vertragstests abgesichert, aber noch nie gegen ein echtes Konto gelaufen.

1. `admin_check_connector` für die neue Integration. Die vierte Stufe ruft `list_deal_pipelines` wirklich auf; sie belegt, dass das Token gilt und `crm.objects.deals.read` trägt.
2. **Gegenprobe:** `search_contacts` mit einem Namen aus dem Konto, danach `get_contact` mit der Kennung aus dem Treffer, danach `get_deal`. Alle drei liefern 200. Ein schreibender Aufruf mit demselben Token (außerhalb von JanuaPort, mit einem Menschen) muss 403 liefern.
3. Erst danach vergibt der Mensch die Lese-Berechtigung (`admin_set_team_scopes`).

**Nicht verifiziert** (offen bis zum Live-Lauf): ob die Suche `after` als JSON-Zahl annimmt (sonst liefert sie nur die ersten 50 Treffer); ob der führende Platzhalter `*` und Umlaute im Suchbegriff wirken; ob der Pfad mit `deals` statt `0-3` in der Version 2026-09 gilt; ob `limit` und `after` bei `list_company_contacts` wirken und der Einzelabruf lange Verknüpfungslisten kappt.

| Meldung | Meist die Ursache |
|---|---|
| HTTP 401 | Das Token ist falsch, rotiert oder abgelaufen. |
| HTTP 403 | Dem Zugang fehlt eines der drei Rechte, oder es war ein schreibender Aufruf. |
| HTTP 404 | Die Kennung gibt es nicht; bei der E-Mail-Suche: kein Kontakt mit dieser Adresse. |
| HTTP 400 | Die Suche ist ungültig, etwa über die 10.000 Treffer hinaus geblättert. |
| HTTP 429 | HubSpot drosselt; JanuaPort wiederholt bewusst nicht. |

## Grenzen und Datenschutz

- **Nur lesen.** Keine Owners, auch nicht als Feld: Owners und Deals ergäben eine Auswertung „wer hat welche Deals“, die die Vorlage bewusst nicht möglich macht.
- **Feste Felder.** Jedes Werkzeug liest eine feste Auswahl an Eigenschaften; weitere kann die KI nicht anfordern. Die Suche nimmt genau einen Pflicht-Suchbegriff, ohne Filter nach Stufe, Owner oder Firma. `list_deals` hat keinen Filter; die KI blättert.
- **Kennungen statt Namen.** Die Kontakte einer Firma kommen als Kennungen; die Namen liefert `get_contact` je Kennung. Stufe und Pipeline eines Deals kommen als interne Kennungen, `list_deal_pipelines` übersetzt sie.
- **Blättern:** höchstens 50 Einträge je Aufruf und `next_after`; ist es nicht leer, holt der nächste Aufruf mit `after` die nächste Seite. HubSpot blättert eine Suche nicht über 10.000 Treffer hinaus. Frisch angelegte oder geänderte Datensätze erscheinen laut HubSpot erst nach einigen Momenten in der Suche.
- **Personenbezug:** Name, E-Mail-Adresse und Telefonnummer eines Kontakts sind personenbezogen. Suchbegriffe und E-Mail-Abfragen (`q`, `contact`) stehen im Audit nur als `[REDACTED]`. Die Pseudonymisierung ist nicht vorbelegt; der Betreiber entscheidet, welche Felder er pseudonymisiert. Die Filter gelten nur auf dem Weg durch JanuaPort: Hängt derselbe Mandant zusätzlich HubSpots eigenen MCP-Server direkt an einen KI-Client, gehen dieselben Kontakte dort roh durch.
- **Drosselung:** Die Suche ist auf fünf Aufrufe je Sekunde und Konto begrenzt, alle Apps zusammen. Für private Apps gelten im Tarif Free und Starter 100 Aufrufe je zehn Sekunden und 250.000 je Tag; höhere Tarife haben höhere Grenzen. JanuaPort hält höchstens vier Aufrufe je Sekunde, doch andere Integrationen am selben Konto können trotzdem 429 auslösen.
- **Versionspfad:** Die Vorlage nutzt die datierte API-Version 2026-09. HubSpot führt eine Version sechs Monate als „Current“, danach „Supported“, nach 18 Monaten „Unsupported“ (keine Korrekturen mehr, Aufrufe laufen eventuell weiter). Ein Wechsel kommt als neue Hauptfassung der Vorlage.
- **Erneuerung:** Das Token der Legacy-App läuft nicht von selbst ab; HubSpot empfiehlt, es alle sechs Monate zu erneuern, und erinnert Super-Admins nach 180 Tagen. Ein Service-Schlüssel kann auf Wunsch automatisch alle drei, sechs oder zwölf Monate rotieren. Erneuert wird am Zugang selbst (der App beziehungsweise dem Schlüssel): „Rotate and expire later“ lässt das alte Token noch sieben Tage gelten, bei Verdacht auf ein Leck gilt „Rotate and expire now“, dann liefert JanuaPort bis zum neuen Wert 401. Den neuen Wert gibt ein Mensch ein; er ersetzt das bestehende Credential `hubspot` mit dem neuen Ablaufdatum (Admin-GUI unter Zugangsdaten, REST oder `jnpt credential set --name hubspot`). Danach `admin_check_connector`. Das Datum der nächsten Erneuerung gehört in einen Kalender.

## Quellen

- https://developers.hubspot.com/docs/apps/legacy-apps/private-apps/overview
- https://developers.hubspot.com/docs/apps/developer-platform/build-apps/authentication/account-service-keys
- https://developers.hubspot.com/docs/api-reference/latest/crm/search-the-crm
- https://developers.hubspot.com/docs/developer-tooling/platform/usage-guidelines
- https://developers.hubspot.com/docs/developer-tooling/platform/versioning

Geprüft am: 2026-12-02
