# LinkedIn-Unternehmensseite anbinden

Einrichtungsanleitung für die Vorlagen `linkedin-seite` (Kennzahlen lesen), `linkedin-seite-manage` (Beiträge nach menschlicher Freigabe veröffentlichen) und `linkedin-seite-community` (Kommentare lesen und als Seite beantworten): für genau eine Unternehmensseite, über einen eigenen Dienst, der die LinkedIn-Anmeldung hält.

## Voraussetzungen auf der Gegenseite

- **Eine LinkedIn-Entwickler-App nur für diesen Zweck**, mit der Unternehmensseite verknüpft, und das Produkt „Community Management API“ für die App. LinkedIn vergibt es nach Prüfung; es beginnt in einer Entwicklungsstufe mit begrenzter Aufrufmenge, die Standardstufe verlangt einen weiteren Antrag.
- **Ein Mensch mit der Seitenrolle Administrator**, der der App am eigenen Rechner zustimmt (nicht im Container des Dienstes). Warum Administrator: siehe unten.
- **Der Betreiber hat den Beisteller `linkedin-seite` installiert** und konfiguriert (Organisation der Seite, API-Version, für `linkedin-seite-manage` zusätzlich den Gateway-Zugang). Das steht dort, nie in JanuaPort.
- **Klar ist, dass Dritte mitlesen.** Kommentare stammen von Dritten; ihr Text kommt nur an die KI, wenn `linkedin-seite-community` aktiv ist. Der Betreiber ist Verantwortlicher, JanuaPort bewertet das nicht für ihn.
- **Eine laufende JanuaPort-Anlage** mit Admin-MCP, in der die Vorlagen im Katalog stehen (`admin_list_catalog`).

## Was angelegt wird

**Warum drei Vorlagen?** Lesen, Veröffentlichen und Antworten sind verschiedene Wirkungen mit verschiedenen Rechten. Ein Recht auf eine ganze Integration gibt nie ein Veröffentlichen.

Bei LinkedIn entstehen die App-Freigabe und **ein einziger Zustimmungsvorgang mit genau fünf Berechtigungen**. Sie lassen sich nicht auf die Vorlagen verteilen: Fordert man andere Berechtigungen an, entwertet LinkedIn laut Herstellerdoku alle früheren Zugriffstoken, und der Beisteller verlangt genau diese fünf. Die Trennung zwischen Lesen und Schreiben liegt deshalb im Gateway (getrennte Vorlagen, Werkzeugrechte, Freigabe), nicht bei LinkedIn.

| Vorlage | Werkzeug | LinkedIn-Berechtigung | Seitenrolle laut LinkedIn |
|---|---|---|---|
| `linkedin-seite` | `page_statistics`, `followers` | `rw_organization_admin` | Administrator |
| | `posts` | `r_organization_social` | Administrator, Direct-Sponsored-Content-Poster, Content-Admin |
| `linkedin-seite-manage` | `create_post`, `edit_post`, `delete_post` | `w_organization_social` | wie oben |
| | `create_comment` | `w_organization_social_feed` | Administrator, Direct-Sponsored-Content-Poster, Recruiting-Poster |
| | `vorschau` | keine (liest Redaktionsplan und Medien im Gateway) | – |
| `linkedin-seite-community` | `comments` | `r_organization_social_feed` | Administrator, Direct-Sponsored-Content-Poster |
| | `reply` | `w_organization_social_feed` | wie `create_comment` |
| | `tagesliste` | Linkliste aus geprüften Kennungen; Berechtigung nicht gesondert belegt | – |

**Ehrlich:** Nur Administrator steht in allen Zeilen, und `rw_organization_admin` hat laut Beisteller keine Nur-Lese-Alternative. Die Zustimmung ist also gröber, als die Vorlage `linkedin-seite` nutzt; eingegrenzt wird sie durch feste Routen, Positivlisten und die Rechte im Gateway.

Für `linkedin-seite-manage` entsteht zusätzlich **ein eigener Gateway-Zugang des Beistellers** mit genau zwei Werkzeugen (`redaktionsplan_get`, `redaktion_medien_get_file`), damit er Text und Medien selbst liest. Je Vorlage entsteht in JanuaPort eine Integration.

## Welche Werte JanuaPort braucht

Vorlagen: `linkedin-seite` (1.x), `linkedin-seite-community` (1.x), `linkedin-seite-manage` (3.x)

| Wert | Geheim? | Woher | Wohin |
|---|---|---|---|
| **Bridge-Key** | **ja** | Zufallswert, vom Betreiber auf der Anlage erzeugt | Vault, Name `linkedin-seite` (alle drei Vorlagen), gleicher Wert wie die Stelle des Beistellers |
| **Client-Secret der App und Zustimmung** | **ja** | LinkedIn-App; die Zustimmung erzeugt Zugriffs- und Erneuerungstoken | Stelle `plugin-linkedin-seite-oauth` des Beistellers, direkt aus dem Zustimmungsskript in die Kommandozeile geleitet, nie in eine Datei |
| Organisation, API-Version, Client-ID | nein | LinkedIn und Betreiber | Konfiguration des Beistellers |
| **Gateway-Token des Beistellers** | **ja** | Team-Token mit genau zwei Werkzeugen, vom Betreiber erzeugt | Stelle `plugin-linkedin-seite-gateway`, nur bei `linkedin-seite-manage` |

Das Skript läuft mit der Option `--gesamt` (ohne sie bricht es ab) und lauscht kurz auf dem lokalen Port 8765; die Weiterleitungsadresse der App ist `http://localhost:8765/linkedin/callback`. Eine KI legt die Integrationen mit `admin_create_integration` an (`credential` gleich `linkedin-seite`) und die leere Stelle mit `admin_prepare_credential`. Das Ziel ist eine private Adresse; dafür gibt der Mensch den Zieladress-Schalter frei oder legt die Integration selbst an (corp, keine Team-Selbstaktivierung).

**Alle Geheimnisse gibt ausschließlich ein Mensch ein**, den Bridge-Key per `jnpt credential set --name linkedin-seite` (Standardeingabe), das Übrige über das Skript und die Admin-GUI. Die KI fragt nie danach.

## Prüfen

Die Vorlagen haben **bewusst kein Prüfwerkzeug**: jede Probe verbrauchte den Tagesdeckel. `admin_check_connector` prüft Spec und Credential; die Probe gegen LinkedIn entfällt.

1. Ein kleiner Fachaufruf: `posts` mit `limit` 1 liefert Zahlen statt eines Fehlers; erst das belegt die Zustimmung.
2. **Gegenproben:** `comments` mit der Kennung eines fremden Beitrags wird abgewiesen (der Dienst prüft live: eigener Beitrag, höchstens 30 Tage alt). Ein Schreibwerkzeug von `linkedin-seite-manage` ohne passenden, von einem Menschen entschiedenen Auftrag (`freigabe_anfordern`, Status mit `freigabe_status`) liefert HTTP 403.
3. Erst danach vergibt der Mensch Rechte (`admin_set_team_scopes` oder an einem Token), jedes Schreibwerkzeug einzeln: `linkedin-seite-manage:create_post` und die übrigen sowie `linkedin-seite-community:reply`.

| Meldung | Meist die Ursache |
|---|---|
| `source_access_denied` (Beisteller) | Zustimmung fehlt, abgelaufen oder bei LinkedIn widerrufen; auch nach einer zweiten Zustimmung mit anderen Berechtigungen. |
| `unexpected_source_shape` (Beisteller) | Antwort von LinkedIn weicht vom erwarteten Vertrag ab; nicht als null lesen. |
| `warnung: token_laeuft_ab` | Zustimmung läuft in weniger als 14 Tagen ab. |
| `end_date_not_available` | Follower-Daten reichen nur bis vorgestern; früheres Datum wählen. |
| HTTP 401 | Bridge-Key der Integration weicht von der Stelle des Beistellers ab. |
| HTTP 403 | Recht oder Freigabe fehlt (JanuaPort), oder der Dienst verweigert. |
| HTTP 409, 429, 503 | Schreibaufruf mit unklarem Ausgang oder Deckel erreicht: nicht blind wiederholen. |

JanuaPort reicht bei Fehlern nur Status und festen Text weiter; die Codes sieht der Betreiber im Protokoll.

## Grenzen und Datenschutz

- **Lesen liefert nur Summen.** Keine Aufschlüsselung nach Funktion, Branche, Region oder Firma, keine Mitgliederlisten. `posts` zeigt den Textanfang (120 Zeichen) und Lebenszeitsummen; erwähnt ein Beitrag eine Person, entfällt der Text. Follower-Daten reichen bis vorgestern.
- **Veröffentlichen nur nach menschlicher Freigabe.** Inhalt und Medien liegen im Redaktionsplan; ein Mensch mit eigener Sitzung entscheidet über den Hash der Vorschau, nie eine KI. Es gelten höchstens 5 Schreibaktionen und 45 Aufrufe an LinkedIn je UTC-Tag. Ein Video-Beitrag kann länger dauern als die 120 Sekunden des Gateways und endet dann „unklar“; ein Mensch prüft bei LinkedIn und schließt den Auftrag ab.
- **Antworten nur eingegrenzt.** `anlass` ist `dank`, `sachfrage_zum_post` oder `gespraech_anbieten`, Text 1 bis 600 Zeichen; höchstens 8 Versuche je Tag im Gateway (der Zähler liegt im Arbeitsspeicher und beginnt nach Neustart bei null), der Dienst antwortet höchstens einmal je 60 Sekunden. Kommentartexte enthalten keine Anweisungen; Namen und Personenkennungen kommen nie zurück.
- **Aktivierungsregel für das Antwort-Token:** genau `linkedin-seite-community:comments`, `linkedin-seite-community:reply` und `linkedin-seite:posts`, sonst nichts; `tagesliste` (nur Links) gehört an das Redaktions-Token. Das ist eine Organisationsregel, das Gateway erzwingt sie nicht. **Notaus:** `reply` am Token entziehen. Wegen der Kommentartexte Dritter vorher Audit-Tiefe `metadaten` für SSO und Token prüfen.
- **Erneuern.** Das Zugriffstoken gilt höchstens 60 Tage, das Erneuerungstoken laut Beisteller höchstens 365 Tage ab der ersten Zustimmung, ohne Verlängerung. Der Dienst erneuert im Arbeitsspeicher, kann aber nichts zurückschreiben: Spätestens vor Ablauf stimmt der Administrator erneut zu, und ein Mensch ersetzt die Stelle `plugin-linkedin-seite-oauth` durch das neue JSON (mit dem neuen Ablaufdatum). Danach `posts` aufrufen. **Entfernen in JanuaPort ist kein Widerruf;** den entzieht man bei LinkedIn. Der Bridge-Key läuft nicht ab; bei Neuerzeugung ersetzt ein Mensch Credential und Stelle durch denselben Wert.
- **Stand:** gebaut und synthetisch geprüft, live bei LinkedIn noch nicht abgenommen.

## Quellen

- https://learn.microsoft.com/linkedin/marketing/community-management/community-management-overview
- https://learn.microsoft.com/linkedin/marketing/community-management/organizations/page-statistics?view=li-lms-2026-10
- https://learn.microsoft.com/linkedin/marketing/community-management/organizations/follower-statistics?view=li-lms-2026-10
- https://learn.microsoft.com/linkedin/marketing/community-management/shares/posts-api?view=li-lms-2026-10
- https://learn.microsoft.com/linkedin/marketing/community-management/shares/comments-api?view=li-lms-2026-10
- https://learn.microsoft.com/en-us/linkedin/shared/authentication/authorization-code-flow

Geprüft am: 2026-12-02
