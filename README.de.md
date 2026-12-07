# januaport-integrations

[English](README.md) · **Deutsch**

Ausgang für JanuaPort: Connector-Specs, Spec-Formate, Katalog und Beispiel-Konfigurationen, also alles, was JanuaPort an fremden Systemen anspricht.

JanuaPort ist ein self-hosted MCP-Gateway. Es verbindet KI-Assistenten fein berechtigt mit den
bestehenden Systemen eines Unternehmens und protokolliert die Zugriffe in einem append-only Audit-Log. Der
Kern von JanuaPort ist proprietäre Software der JanuaPort GmbH und nicht Teil dieses Repositorys. Dieses
Repository ist einer der offenen Ränder darum herum.

- **Lizenz:** Apache License 2.0 ([`LICENSE`](LICENSE), [`NOTICE`](NOTICE))
- **Links:** [januaport.ai](https://januaport.ai) · [Sicherheitsrichtlinie](SECURITY.md) · [Beiträge](CONTRIBUTING.md)

Keine Kundendaten, keine Schlüssel, keine Betreiberwerte in diesem Repository.

---

## Worum es geht

JanuaPort macht aus einem Bestandssystem — ERP, Buchhaltung, Postfach, Dateiablage —
fein berechtigte MCP-Werkzeuge für KI-Agenten. **Was JanuaPort dabei anspricht, steht
hier:** eine Spec beschreibt in YAML, welche Aufrufe an ein fremdes System erlaubt sind
und wie deren Antwort beim Agenten ankommt. Aus jeder Spec entstehen beim Laden
MCP-Werkzeuge; Berechtigung, Pseudonymisierung und Audit legt das Gateway darüber. Die
Pseudonymisierung ist deterministisch und regelbasiert, ohne Sprachmodell im Pfad, und greift nur, wo sie
eingerichtet ist: Sie ersetzt durch feste Kürzel nur die Felder, die der Betreiber deklariert, und im
Fließtext nur, wofür der Betreiber ein Muster zuweist (z. B. IBAN, E-Mail, Telefon). Namen im Fließtext
erkennt sie nicht.

Eine Spec ist **Konfiguration, kein Code** — sie wird gelesen, nicht ausgeführt. Deshalb
kann sie von außen beigetragen und geprüft werden, ohne dass jemand das Gateway anfasst.

## Was hier liegt

| Ordner | Inhalt |
|---|---|
| [`connector-specs/`](connector-specs/) | Die ausgelieferten REST-Specs, Tabelle unten. |
| `connector-specs/<Schlüssel>/einrichtung.md` | Die Einrichtungsanleitung zu einer oder mehreren Specs, geschrieben für eine KI mit dem Admin-MCP und für den Menschen, der einrichtet: sechs feste Abschnitte, von den Voraussetzungen auf der Gegenseite bis zu den Quellen. Ein CI-Wächter (`scripts/einrichtung_waechter.py`) prüft das Format und dass jede Spec von genau einer Anleitung abgedeckt ist. |
| [`upstream-specs/`](upstream-specs/) | Beispiel-Konfiguration für einen **MCP-Upstream** (fremder MCP-Server unter unserer Governance): `github.yaml`. |
| [`docs/`](docs/) | Die vier Format-Verträge, die Bau-Disziplin und vier Betreiber-Anleitungen. |
| [`examples/`](examples/) | Beilagen zu den Anleitungen (heute: das Exchange-Skript zur Ein-Postfach-Grenze). |

## Die vier Format-Verträge

Vier Integrationsarten, vier Formate. Welche die richtige ist, entscheidet sich **vor**
dem Bau — die Faustregel steht in [`docs/connector-treue.md`](docs/connector-treue.md) §8:
*Gibt es für das System bereits einen MCP-Server, ist er der Weg.*

| Art | Vertrag | Wofür |
|---|---|---|
| REST-Connector | [`docs/connector-spec.md`](docs/connector-spec.md) | System mit brauchbarer REST-API — ein Tool je Endpunkt. |
| MCP-Upstream | [`docs/upstream-mcp.md`](docs/upstream-mcp.md) | Für das System existiert ein MCP-Server: proxen statt nachbauen. |
| Datenbank | [`docs/db-connector-spec.md`](docs/db-connector-spec.md) | Bestandssystem ohne API, aber mit Datenbank — kuratierte Sicht statt freier SQL-Zugriff. |
| Datei | [`docs/file-connector-spec.md`](docs/file-connector-spec.md) | Was als Datei in ein Verzeichnis fällt (z. B. ein Kontoauszug). |

Dazu: [`docs/connector-treue.md`](docs/connector-treue.md) — Auth-Muster, die verbindliche
Bau-Disziplin und wann ein Upstream die bessere Wahl ist.

## Wie eine Spec entsteht

1. **Integrationsart wählen** (Tabelle oben). Ein REST-Connector, der einen vorhandenen
   MCP-Server in YAML nachbaut, ist doppelte Arbeit mit halber Abdeckung.
2. **Doku zuerst.** Aus der offiziellen Anbieter-Dokumentation arbeiten — Endpunkt,
   Parameter, Antwort **und die Kopfzeilen der Anfrage**. Die Doku-Stelle wird notiert,
   nicht nur gelesen; sie gehört zum Beitrag.
3. **Spec schreiben.** `version` ist Pflicht (SemVer). Die Werkzeug-Beschreibungen sind
   ein **Produktmerkmal**, kein Beiwerk: Eine KI wählt allein danach aus, was sie
   aufruft. Schreibende Werkzeuge werden einzeln als solche gekennzeichnet.
4. **Live prüfen.** `jnpt connector check` läuft in vier Stufen bis zum echten Aufruf
   gegen die echte API.
5. **Belegen.** Was beobachtet wurde, gehört in den Beitrag — ohne Zugangsdaten und ohne
   echte Daten.

### Doku zuerst, dann live — und warum beides

**Doku zuerst** verhindert erfundene Aufrufe. **Live danach** verhindert den teureren
Fehler: eine Spec, die *aussieht* wie die Dokumentation und trotzdem nicht funktioniert.
Beides ist bei uns Lehrgeld, kein Prinzip — Endpunkte, die ohne den richtigen
`Accept`-Header mit 400 antworten, Berechtigungen, die erst ressourcenseitig greifen,
Fehlermeldungen, die „es gibt nichts“ als „der Aufruf ist kaputt“ ausgeben. Keiner dieser
Fälle stand in einer Dokumentation.

**Der Live-Beleg ist Definition of Done — auch für Beiträge von außen.** Kein Werkzeug
gilt als fertig ohne einen echten Erfolg gegen das echte System (200 beim Lesen,
kontrollierter Erfolg beim Schreiben), beschrieben im Pull Request. Wer keinen echten
Zugang zu dem System hat, sagt das: **Ein ungeprüfter Entwurf ist willkommen** — er wird
dann als Entwurf geführt und nicht als geprüft zusammengeführt. Das ist keine Hürde
gegen Beiträge, sondern die Zusage, dass hier nichts liegt, was nur auf dem Papier geht.

## Was ins Produkt gelangt

**Nur gegatete Specs.** Dieses Repository ist die Werkbank, nicht der Auslieferungskanal:
Ein Merge hier ist noch keine Zusage, dass eine Spec im Produkt erscheint. Der Katalog im
JanuaPort-Image ist eine **kuratierte Auswahl** — jede aufgenommene Spec durchläuft das
Quality Gate der JanuaPort GmbH (Format, Sicherheits-Invarianten, Live-Beleg, Pflegezusage).
Was hier liegt und nicht ausgeliefert wird, bleibt trotzdem nutzbar: Ein Betreiber kann
jede Spec selbst in sein Connector-Verzeichnis legen.

## Stand der ausgelieferten Specs

Kennzeichnung: **Gebaut** · **Im Bau** · **Geplant**. „Live belegt“ heißt: gegen das echte System
gelaufen, im Backlog dokumentiert.

| Spec | Werkzeuge | Stand |
|---|---|---|
| [`gemini-websuche.yaml`](connector-specs/gemini-websuche.yaml) (1.0.1) | 1, lesend | Gebaut; live belegt (03.11.2026, 13 Fragen des Skripts). Je Aufruf eine freie Frage an die Gemini-API mit Google-Suche; Antworttext und Quelldomains. Die Frage steht auf der Standard-Protokolltiefe geschwärzt im Audit-Log, beim Anbieter nicht. Pflichtschritt vor dem ersten Aufruf: die Rückwandlung der Pseudonyme für `ask` abschalten ([Anleitung](docs/connector-websuche-geo.md)). Das Recht hält nur das Skript-Token der GEO-Messung. Trend-Signal für die Sichtbarkeit in KI-Antworten, kein Abbild von Google AI Overviews. Kostenpflichtige API; den Anbieterdeckel setzt der Betreiber. |
| [`google-search-console.yaml`](connector-specs/google-search-console.yaml) (2.0.0) | 5, lesend | Gebaut, synthetisch geprüft; Live-Abnahme offen. Privater Beisteller, feste öffentliche Seitenliste; Zeiträume 1–90 Tage, `page_compare` für zwei gleich lange Zeiträume. Query-Freitext standardmäßig gesperrt (Betreiberschalter); Auditmetadaten nötig. |
| [`google-analytics.yaml`](connector-specs/google-analytics.yaml) (2.0.0) | 4, lesend | Gebaut, synthetisch geprüft; Live-Abnahme offen. Feste GA4-Aggregate, Host-/Seitenfilter, optionaler Key-Event-Messvertrag. |
| [`google-search-console-manage.yaml`](connector-specs/google-search-console-manage.yaml) (1.1.0) | 4, davon 1 schreibend | Gebaut; live belegt (22.10.2026). Sitemaps auflisten, lesen und einreichen, URL-Inspektion. Kein Löschen; Einreichen löst kein Crawling aus. Tagesdeckel und Änderungszeile im Beisteller. |
| [`google-analytics-manage.yaml`](connector-specs/google-analytics-manage.yaml) (1.1.0) | 6, davon 4 schreibend | Gebaut; live belegt (22.10.2026). GA4-Annotationen und eine Kanalgruppe für KI-Assistenten anlegen und ändern, über die Admin API v1alpha. Kein Löschen; Vorschau per `dry_run`. |
| [`bing-webmaster.yaml`](connector-specs/bing-webmaster.yaml) (1.0.0) | 3, lesend | Gebaut; Live-Beleg ausstehend. Index-Eintrag einzelner öffentlicher Seiten, registrierte Sitemaps und Einreichkontingent von Bing Webmaster über den Dienst `bing-webmaster` aus januaport-plugins. Der Bing-Schlüssel bleibt im Dienst; keine Seitenstatistik, keine Suchbegriffe. |
| [`bing-webmaster-manage.yaml`](connector-specs/bing-webmaster-manage.yaml) (1.0.0) | 3, alle schreibend | Gebaut; Live-Beleg ausstehend. Einzelne URLs oder eine Sitemap bei Bing und URLs über IndexNow melden. Melden garantiert weder Crawl noch Aufnahme in den Index; kein Entfernen oder Sperren. Der Dienst begrenzt Schreibversuche auf 20 je Route und UTC-Tag; `dry_run` liefert eine Vorschau. |
| [`demo-erp.yaml`](connector-specs/demo-erp.yaml) | 2, lesend | **Gebaut, nur zur Vorführung.** Attrappe für den Rundgang — spricht ein erfundenes ERP an, kein echtes System. Braucht das Beispiel-ERP aus dem Produkt-Repository. |
| [`docusign-esignature.yaml`](connector-specs/docusign-esignature.yaml) (2.0.2) | 6, davon 1 schreibend | Gebaut; live belegt (30.11.2026), `get_template_fields` und das Füllen der Textfelder live belegt (02.12.2026). Statusänderungen von Umschlägen verfolgen, Umschläge, Empfänger und Vorlagen lesen, Rollen und Textfeld-Labels einer Vorlage lesen und einen Umschlag aus einer Vorlage senden, bis zu fünf Textfelder gefüllt (`send_from_template` schickt sofort eine Mail an den Unterzeichner; Feldwerte im Audit geschwärzt; Tagesdeckel von 20). Ein Konto, ein technischer Benutzer; JWT-Grant, der private Schlüssel bleibt im Vault. Kein Stornieren, kein Dokument-Download, keine eigenen Dokumente, keine Webhooks. Einrichtung: [`einrichtung.md`](connector-specs/docusign-esignature/einrichtung.md). |
| [`dokumente.yaml`](connector-specs/dokumente.yaml) | 4, lesend | **Gebaut.** Live belegt (20.09.2026): alle vier Prüfstufen grün, Suche über `/mcp` mit erwartetem Treffer, Audit mit redigiertem Suchbegriff. Vorlage — ein Wissensbereich je Integration. |
| [`lexware-office.yaml`](connector-specs/lexware-office.yaml) (3.0.1) | 8, davon 4 schreibend | **Gebaut.** Lesen live belegt. Kontakt anlegen und Rechnung erstellen live belegt (15.10.2026); Rechnungen entstehen immer abgeschlossen, das Werkzeug versendet nichts. Beleg hochladen ist im Produktiveinsatz erprobt (23.10.2026). Belegbild anheften ist gebaut, sein Live-Beleg steht aus. |
| [`linkedin-seite.yaml`](connector-specs/linkedin-seite.yaml) (1.0.0) | 3, lesend | Gebaut; Live-Beleg ausstehend. Seitenkennzahlen, Follower-Summe und -Zuwachs, letzte Beiträge mit Gesamtwerten über den Dienst `linkedin-seite` aus januaport-plugins. Nur Summen, keine Aufschlüsselung nach Merkmalen von Mitgliedern. |
| [`linkedin-seite-manage.yaml`](connector-specs/linkedin-seite-manage.yaml) (3.0.0) | 5, davon 4 schreibend | Gebaut; Live-Beleg ausstehend. Eintrag des Redaktionsplans als Vorschau zeigen, dann seinen Beitrag veröffentlichen, bearbeiten oder löschen oder einen Kommentar anlegen. Die menschliche Freigabe läuft im Gateway: Jedes Schreibwerkzeug trägt einen `freigabe`-Block, ein Mensch gibt den Hash einer serverseitigen Vorschau per SSO frei, und das Gateway reicht die Freigabe in der Kopfzeile `X-Jnpt-Freigabe` an den Dienst weiter. Der Dienst 0.3.0 nimmt nur noch diese Form an; die Freigabe über `redaktion_freigabe` im Dienst ist abgelöst. |
| [`linkedin-seite-community.yaml`](connector-specs/linkedin-seite-community.yaml) (1.0.1) | 3, davon 1 schreibend | Gebaut; Live-Beleg ausstehend. Unbeantwortete Kommentare der obersten Ebene unter eigenen Beiträgen der Seite, eine Antwort im Namen der Organisation (feste Anlass-Liste, 8 Versuche je UTC-Tag und je Prozesslauf: Der Zähler beginnt nach Neustart oder Neuladen bei null) und eine tägliche Linkliste. Keine Namen oder Personenkennungen. Zum Einschalten braucht es ein Antwort-Token, das genau drei Rechte hält: die Werkzeuge `comments` und `reply` dieser Vorlage und `linkedin-seite:posts`; das Werkzeug `tagesliste` gehört an das Redaktions-Token. |
| [`microsoft-graph-mail.yaml`](connector-specs/microsoft-graph-mail.yaml) | 10 insgesamt: 7 YAML + 3 nativ, davon 6 schreibend | **Gebaut.** Live belegt (06./07.08.2026): Lesen mit 200, Entwurf real angelegt samt Gegenprobe „nichts versendet“. **Ein-Postfach-Grenze belegt (13.08.2026):** zweites, existierendes Postfach antwortet mit 403. Senden ist Opt-in und hat zwei Wege: `reply` antwortet auf eine vorhandene Nachricht (nur an deren Absender), `send_mail` sendet eine neue Mail an einen frei gewählten Empfänger (ein Empfänger, optional eine Kopie; kein Tagesdeckel, kein Freigabeklick). Kein `reply_all`, kein Weiterleiten, keine Anhänge, kein BCC. Native Werkzeuge: `save_attachment`, `move_message`, `mark_read`; YAML auf 4.0.0 (neues Werkzeug `send_mail`; Live-Beleg für `reply` und `send_mail` steht aus). |
| [`microsoft-graph-sharepoint.yaml`](connector-specs/microsoft-graph-sharepoint.yaml) (3.0.0) | 4, lesend | **Gebaut.** Live belegt am echten Tenant (25.08.2026): 403 vor dem Site-Grant, 200 danach. Nur Metadaten, nie Datei-Inhalte. Alle vier Werkzeuge laufen unterhalb der Site der Integration; die Grenze, auf die es ankommt, ist der `Sites.Selected`-Grant der App, also je Site eine eigene App-Registrierung. Die Pfadform der 3.0.0 ist noch nicht live belegt. |
| [`business-central.yaml`](connector-specs/business-central.yaml) (2.0.0) | 11, lesend | Gebaut; Live-Beleg ausstehend. Online-API v2.0, eine Firma in einer Umgebung; Mandant und Firma sind Instanzwerte. |
| [`hubspot.yaml`](connector-specs/hubspot.yaml) (1.0.0) | 8, lesend | Gebaut; Live-Beleg ausstehend. Kontakte, Firmen und Deals; lesende Suchen per POST. |
| [`jtl-wawi.yaml`](connector-specs/jtl-wawi.yaml) (1.0.0) | 10, lesend | Gebaut; Live-Beleg ausstehend. On-Prem-API-Version 2.0; feste Request-Header, kein Schreiben. |
| [`microsoft-graph-calendar.yaml`](connector-specs/microsoft-graph-calendar.yaml) (1.0.0) | 3, lesend | Gebaut; Live-Beleg ausstehend. Ein Postfach; keine Teilnehmer und kein Termintext. |
| [`microsoft-graph-teams.yaml`](connector-specs/microsoft-graph-teams.yaml) (1.0.0) | 4, lesend | Gebaut; live belegt (30.11.2026). Kanäle, Kanalnachrichten, Antworten und eine einzelne Nachricht EINES Teams: Die Team-ID steht fest in der Basisadresse, ein `list_teams` gibt es nicht. App-only; der empfohlene Weg ist die ressourcenspezifische Zustimmung, das Recht besteht also nur in dem Team, in dem das App-Paket installiert ist. Der Nachrichtentext ist Freitext und läuft durch (gekappt auf 4000 Zeichen); höchstens 50 Einträge je Aufruf, kein Weiterblättern. Keine Chats, kein Schreiben. Einrichtung: [`einrichtung.md`](connector-specs/microsoft-graph-teams/einrichtung.md). |
| [`microsoft-teams-bot.yaml`](connector-specs/microsoft-teams-bot.yaml) (1.0.0) | 2, beide schreibend | Gebaut; live belegt (02.12.2026). Ein Bot postet eine Textnachricht in einen Kanal und antwortet im Thread eines Beitrags. Die Grenze ist die Installation des App-Pakets im Team, nicht die Vorlage. Tagesdeckel von 20 je Werkzeug; kein `dry_run`, jeder Aufruf postet wirklich; der Text wird im Audit bewusst nicht geschwärzt. Keine Karten, Erwähnungen, Anhänge, kein Bearbeiten, Löschen oder Chats; Lesen bleibt in `microsoft-graph-teams`. Einrichtung: [`einrichtung.md`](connector-specs/microsoft-teams-bot/einrichtung.md). |
| [`netsuite.yaml`](connector-specs/netsuite.yaml) (1.0.0) | 4, lesend | Gebaut; Live-Beleg ausstehend. SuiteQL (nur SELECT, als lesender POST) und drei Datensatz-Abfragen (Kunde, Kundenauftrag, Rechnung) über SuiteTalk REST; OAuth 2.0 Client Credentials mit signierter Assertion, der private Schlüssel bleibt im Vault. Die Abfrage wird im Audit geschwärzt; die Datensatz-Projektionen sind Positivlisten ohne Adressen, Notizen, Kreditlimit und Vertriebsmitarbeiter. Kein Schreiben. Es gibt keine kostenlose NetSuite-Sandbox, den Beleg bringt das erste echte Konto. Einrichtung: [`einrichtung.md`](connector-specs/netsuite/einrichtung.md). |
| [`odoo.yaml`](connector-specs/odoo.yaml) (7.0.0) | 33, davon 16 schreibend | Gebaut. Werkzeuge bis 3.0.0 live belegt (30.09.2026); 5.0.0 legt Kontakte und Leads an, ändert sie und schreibt eine freie Lead-Notiz, live belegt am 02.12.2026. 7.0.0 sucht interne Benutzer, legt Projekte mit Sprints (Meilensteinen) an und hängt Dateien an Leads, Kontakte und Aufgaben (base64 oder aus einer Ablage, höchstens 5 MiB). Die Ergänzungen der 4.0.0 und 7.0.0 sind noch nicht live belegt. Suchtext, Namen und Personenfelder (E-Mail, Telefon, Anschrift u. a.) stehen im Audit-Log geschwärzt. Chatter sowie die Kontakt- und Lead-Werkzeuge benötigen eine eigene Integration mit internem Odoo-Nutzer. Vertragsmodell und DSGVO-Felder sind eine Erweiterung, kein Odoo-Standard. |
| [`openai-websuche.yaml`](connector-specs/openai-websuche.yaml) (1.0.1) | 1, lesend | Gebaut; live belegt (03.11.2026, 13 Fragen des Skripts). Je Aufruf eine freie Frage an die OpenAI-Responses-API mit Websuche; Antworttext und zitierte URLs. Die Frage steht auf der Standard-Protokolltiefe geschwärzt im Audit-Log, beim Anbieter nicht. Pflichtschritt vor dem ersten Aufruf: die Rückwandlung der Pseudonyme für `ask` abschalten ([Anleitung](docs/connector-websuche-geo.md)). Das Recht hält nur das Skript-Token der GEO-Messung. Trend-Signal für die Sichtbarkeit in KI-Antworten, kein Abbild der ChatGPT-App. Kostenpflichtige API; den Anbieterdeckel setzt der Betreiber. |
| [`openproject.yaml`](connector-specs/openproject.yaml) (1.0.0) | 7, lesend | Gebaut; live belegt gegen 17.8.0 (30.09.2026). Projekte und Arbeitspakete; keine Zeitbuchungen und keine Nutzerlisten. |
| [`paperless.yaml`](connector-specs/paperless.yaml) (1.0.0) | 6, lesend | Gebaut; live belegt gegen 3.2.1 (30.09.2026). Nur Metadaten; kein OCR-Text, Datei-Inhalt oder Download. |
| [`shopware-admin.yaml`](connector-specs/shopware-admin.yaml) (1.0.0) | 6, lesend | Gebaut; live belegt gegen 6.7.14.2 (29.09.2026). ACL-Rolle nur lesend; JSON-Antwortformat und geerbte Variantennamen. |
| [`woocommerce.yaml`](connector-specs/woocommerce.yaml) (1.0.0) | 7, lesend | Gebaut; live belegt gegen 11.1.2 (30.09.2026). Read-Key per Basic über HTTPS; feste Feldlisten. |
| [`zammad.yaml`](connector-specs/zammad.yaml) (1.0.0) | 7, lesend | Gebaut; live belegt gegen 7.2.0 (30.09.2026). Nur Metadaten; keine Artikel oder Notizen. Der Anbieter-Token kann Kunden und Organisationen schreiben; JanuaPort bietet nur GET-Werkzeuge an. |
| [`upstream-specs/github.yaml`](upstream-specs/github.yaml) | Allowlist | **Gebaut.** Ausgeliefert seit v0.2.0, Lese-Relay live belegt. Beispiel für das Instanz-Modell: dieselbe URL, verschiedene Zugänge und Allowlists. |

Die Vorlagen tragen die Produktversionen. Jede Vorlage hat ihre Einrichtungsanleitung
unter `connector-specs/<schluessel>/einrichtung.md`; Formatregeln und Herstellerverweise stehen in den
Spec-Kommentaren und in der [Bau-Disziplin](docs/connector-treue.md). Die Live-Belege
oben stammen aus dem Produkt; dieser Spiegel-Nachzug wurde lokal ohne
Anbieter-Aufrufe geprüft.

Die Einrichtung der beiden Websuche-Vorlagen steht in der [Anleitung](docs/connector-websuche-geo.md). Betreiber-Anleitungen liegen für die beiden Graph-Connectoren bei
([Postfach](docs/connector-microsoft-graph-mail.md),
[SharePoint](docs/connector-microsoft-graph-sharepoint.md)) — sie beschreiben die
Einrichtung auf der **Gegenseite** (App-Registrierung, Berechtigungen, Grenzen) und sind
zugleich das Muster dafür, wie eine Spec dokumentiert sein sollte.

## Hinweise zum Lesen

- **`#`-Nummern** (z. B. `#347`) verweisen auf das Backlog des Produkt-Repositoriums, das
  heute geschlossen ist. Sie nennen die Herkunft einer Entscheidung und sind kein Link.
- **„(Produkt-Doku, nicht öffentlich)“** markiert einen Verweis auf eine Datei, die im
  geschlossenen Kern liegt. Der umgebende Absatz steht für sich; es fehlt nur die
  Vertiefung.
- **Für Datenbank- und Datei-Specs gibt es hier noch keine eigenständige
  Beispieldatei** — das vollständige Beispiel steht jeweils im Format-Vertrag selbst
  (Abschnitt „Vollständiges Beispiel“). Datei-Specs erzeugt das Produkt in aller Regel
  selbst, sie werden nicht von Hand geschrieben.

## Google Reporting (#1130)

[Search Console und GA4](docs/connector-google-reporting.md): zwei Vorlagen 2.0.0, neun feste Lesewerkzeuge über den privaten Google-Reporting-Beisteller. Stufe 1, gebaut/synthetisch geprüft; Live-Abnahme offen. Queryfreitext bleibt standardmäßig gesperrt (Betreiberschalter); beide Vorlagen nutzen eine Connector-Credential `google-reporting`; Auditmetadaten sind Betriebsbedingung.

Zwei weitere Vorlagen 1.0.0, `google-search-console-manage` und `google-analytics-manage`, ergänzen Schreibhandgriffe für ein Website-Team: Sitemap einreichen, Annotationen und eine Kanalgruppe für KI-Assistenten anlegen und ändern. Die Lesevorlagen bleiben unverändert, die Schreibwerkzeuge tragen tool-genaue Rechte. Details in der [Anleitung](docs/connector-google-reporting.md).
