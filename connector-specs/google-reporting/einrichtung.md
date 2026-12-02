# Google Analytics und Search Console anbinden

Einrichtungsanleitung für die Vorlagen `google-analytics`, `google-analytics-manage`, `google-search-console` und `google-search-console-manage`: feste Berichte und wenige Verwaltungshandgriffe für eine öffentliche Website, über einen eigenen Dienst statt einer Google-Anmeldung im Gateway.

## Voraussetzungen auf der Gegenseite

- **Ein Google-Cloud-Zugang**, der ein Projekt anlegen, APIs aktivieren und ein Dienstkonto samt Schlüssel erzeugen darf.
- **Ein Inhaber der Search-Console-Property** (er fügt Nutzer hinzu) und **ein Administrator der GA4-Property** (er vergibt Zugriff); gern dieselbe Person.
- **Der Betreiber hat den Beisteller `google-reporting` installiert** und konfiguriert: je Website ein Kurzname, die Property-Kennungen, die Zeitzone der GA4-Property, die erlaubten Hosts und 1 bis 100 exakte öffentliche Seitenpfade. Das steht dort, nie in JanuaPort.
- **Der Datenschutz ist geklärt.** Die Berichte sind Summen ohne Personenbezug; Suchanfragen können dennoch Namen enthalten (siehe Grenzen). Der Betreiber ist Verantwortlicher, JanuaPort bewertet das nicht für ihn.
- **Eine laufende JanuaPort-Anlage** mit Admin-MCP, in der die Vorlagen im Katalog stehen (`admin_list_catalog`).

## Was angelegt wird

**Warum zwei Vorlagen je Quelle?** Ein Recht auf eine ganze Integration soll nie etwas ändern. Darum tragen `google-analytics` und `google-search-console` nur lesende Werkzeuge; Schreibhandgriffe stehen in den `-manage`-Vorlagen und brauchen je Werkzeug ein eigenes Recht.

Bei Google entstehen drei Dinge:

1. **Ein neues Cloud-Projekt nur für diesen Zweck**, mit den APIs Search Console, Analytics Data und (nur für `google-analytics-manage`) Analytics Admin. Kein bestehendes Projekt, damit kein fremdes Recht mitreist.
2. **Ein Dienstkonto ohne jede Rolle im Projekt** und genau ein JSON-Schlüssel. Die Rechte kommen allein aus den Property-Freigaben; ein abgeflossener Schlüssel kann nicht mehr als diese.
3. **Zwei Freigaben für die Adresse des Dienstkontos:**

   | Quelle | Freigabe | Warum genau diese |
   |---|---|---|
   | Search Console | „Uneingeschränkt“, nie „Inhaber“ | Sitemaps einreichen darf laut Google nur ein uneingeschränkter Nutzer. Nutzer verwalten braucht keine Vorlage. |
   | GA4 | „Bearbeiter“ auf genau dieser Property, nie „Administrator“; Datenbeschränkung „Keine Kosten- und Umsatzmesswerte“ | Annotationen und Kanalgruppen ändern Property-Einstellungen, das darf ein Bearbeiter. |

   Das ist mehr, als die lesenden Vorlagen brauchen. Wer nur lesen will, kann laut Rollenbeschreibung enger freigeben („Eingeschränkt“, „Betrachter“); mit dem Beisteller **nicht verifiziert**.

| Vorlage | Werkzeuge | Google-Scope (im Beisteller) |
|---|---|---|
| `google-search-console` | `get_status`, `performance_overview`, `query_summary`, `page_summary`, `page_compare` | `webmasters.readonly` |
| `google-search-console-manage` | lesend `list_sitemaps`, `get_sitemap`, `inspect_url`; schreibend `submit_sitemap` | lesend `webmasters.readonly`, schreibend `webmasters` |
| `google-analytics` | `get_status`, `traffic_summary`, `landing_pages`, `key_events` | `analytics.readonly` |
| `google-analytics-manage` | lesend `list_annotations`, `list_channel_groups`; schreibend `create_annotation`, `update_annotation`, `create_channel_group`, `update_channel_group` | lesend `analytics.readonly`, schreibend `analytics.edit` |

In JanuaPort entsteht je Website und Vorlage **eine Integration** mit dem Instanzwert `site`. Namen kurz halten: KI-Clients begrenzen Werkzeugnamen auf 64 Zeichen.

## Welche Werte JanuaPort braucht

Vorlagen: `google-analytics` (2.x), `google-analytics-manage` (1.x), `google-search-console` (2.x), `google-search-console-manage` (1.x)

| Wert | Geheim? | Woher | Wohin |
|---|---|---|---|
| Site-Kurzname | nein | Konfiguration des Beistellers | Instanzwert `site`; die Vorlage sendet ihn als Kopfzeile, nie als Werkzeug-Parameter |
| **Bridge-Key** | **ja** | Zufallswert, vom Betreiber auf der Anlage erzeugt | Vault, Name `google-reporting` (alle vier Vorlagen), gleicher Wert wie die Stelle des Beistellers |
| **Dienstkonto-JSON** | **ja** | Google Cloud, einmal herunterladbar | **nicht** in eine Integration, sondern in die Stelle des Beistellers (Admin-GUI, Basis-Einrichtung); die Datei danach löschen |

Eine KI legt die Integration mit `admin_create_integration` an (Vorlage, `credential` gleich `google-reporting`, `instance` mit `site`, Werkzeuge) und die leere Credential-Stelle mit `admin_prepare_credential`. Das Ziel ist eine private Adresse im Netz der Beisteller; dafür gibt der Mensch den Zieladress-Schalter frei oder legt die Integration selbst an (corp, keine Team-Selbstaktivierung).

**Beide Geheimnisse gibt ausschließlich ein Mensch ein:** den Bridge-Key über die Kommandozeile (`jnpt credential set --name google-reporting`, Wert über die Standardeingabe), das Dienstkonto-JSON in der Admin-GUI. Die KI fragt nie danach.

## Prüfen

1. `admin_check_connector` je Integration (`get_status` bei den lesenden, `list_sitemaps` bzw. `list_annotations` bei den Verwaltungsvorlagen).
2. `get_status` nennt `site` und `hosts`. Stimmen sie nicht, ist die Integration kopiert oder vertippt: korrigieren, bevor jemand sie nutzt.
3. **Gegenprobe:** Ein Team ohne Recht bekommt HTTP 403; ein Schreibwerkzeug lässt sich mit `dry_run` gefahrlos prüfen (Vorschau mit `before` und `after`, nichts wird geschrieben).
4. Erst danach vergibt der Mensch Rechte (`admin_set_team_scopes`): Lesen auf die Integration, jedes Schreibwerkzeug einzeln (`google-analytics-manage:create_annotation`, `google-search-console-manage:submit_sitemap` …). Ein Recht auf die ganze Verwaltungsintegration gibt nur die lesenden Werkzeuge. Rechte gelten je Instanz: exakte Instanznamen, nur dem Team der Website.

| Meldung | Meist die Ursache |
|---|---|
| `get_status`: `access_denied` | Freigabe fehlt, liegt auf der falschen Property, oder die API ist im Projekt nicht aktiviert. |
| `get_status`: `quota_limited` | Google oder der Beisteller drosselt (30 Berichte je Quelle und Minute). |
| `get_status`: `definition_invalid` | Messvertrag oder Zeitzone im Beisteller stimmt nicht; der Betreiber prüft. |
| HTTP 401 | Bridge-Key der Integration weicht von der Stelle des Beistellers ab. |
| HTTP 400 | `site` fehlt oder ist unbekannt, oder ein Parameter ist ungültig (Zeitraum, `end_date`, Seitenpfad). |
| HTTP 403 | In JanuaPort fehlt das Recht auf Integration oder Werkzeug. |
| HTTP 429 | Tagesdeckel des Beistellers oder Google-Quote erreicht. |

JanuaPort reicht bei Fehlern nur Status und festen Text weiter; die Codes sieht der Betreiber im Protokoll des Beistellers.

## Grenzen und Datenschutz

- **Nur feste Berichte:** 1 bis 90 Tage, endend frühestens drei Tage vor heute; keine freien Dimensionen, Filter oder Exporte, keine Nutzerebene.
- **Zahlen richtig lesen.** Die Search Console liefert laut Google nur die obersten Zeilen: Auswahlen nicht addieren, CTR und Position nicht mitteln. GA4 hält kleine Gruppen zurück; sie erscheinen als unterdrückt, nie als 0. GA4-Sitzungen sind keine Treffer der Search Console, Schlüsselereignisse keine qualifizierten Kontakte.
- **Suchanfragen sind aus.** `query_summary` ist per Betreiberschalter deaktiviert und unterdrückt kleine Gruppen. Die Prüfung auf E-Mail, Telefonnummer und IBAN erkennt keine Namen. Alle Parameter stehen in `redact_params`; ab höherer Audit-Tiefe als `metadaten` stehen sie im Inhaltsspeicher, deshalb vorher die Tiefe für SSO und Token prüfen.
- **Verwaltung eng.** Nichts wird gelöscht. `submit_sitemap` meldet nur an und löst kein Crawling aus; Indexierung beantragen gibt es bei Google nicht als Schnittstelle. `inspect_url` liest den Indexstand (Google: etwa 2.000 Abfragen je Tag und Property). Annotationen tragen das Präfix `[JP]` und werden auf Personenangaben geprüft; die Kanalgruppe wird nie Standard. Annotationen und Kanalgruppen gibt es nur in der Admin-API v1alpha: Ändert Google die Form, bricht der Beisteller vor dem Schreiben ab.
- **Deckel im Beisteller:** 20 Schreibversuche je Quelle, Website und Tag, der Zähler beginnt nach Neustart bei null; keine Wiederholung. Das Audit hält Werkzeug und Ergebnis, die Änderung steht im Beisteller-Protokoll.
- **Mandantentrennung setzt voraus,** dass nur der Betreiber Admin-Zugang hat: Wer Instanzwerte setzt, kann eine Integration auf eine fremde Website umbiegen.
- **Erneuern.** Der Schlüssel des Dienstkontos entsteht am Dienstkonto in Google Cloud und läuft von sich aus nicht ab (eine Organisationsrichtlinie kann eine Laufzeit setzen). Wechsel jährlich und bei Verdacht: neuen Schlüssel erzeugen, ein Mensch trägt ihn in die Stelle des Beistellers ein, danach den alten bei Google löschen. **Entfernen in JanuaPort ist kein Widerruf;** erst das Löschen bei Google macht den Schlüssel ungültig. Der Bridge-Key läuft nicht ab; bei Neuerzeugung ersetzt ein Mensch Credential `google-reporting` und Stelle durch denselben Wert (`jnpt credential set --name google-reporting`, Admin-GUI oder REST), danach `admin_check_connector`.

## Quellen

- https://developers.google.com/webmaster-tools/v1/sitemaps/submit
- https://developers.google.com/webmaster-tools/v1/searchanalytics/query
- https://developers.google.com/webmaster-tools/limits
- https://support.google.com/webmasters/answer/7687615
- https://developers.google.com/analytics/devguides/reporting/data/v1/rest/v1beta/properties/runReport
- https://developers.google.com/analytics/devguides/config/admin/v1/rest/v1alpha/properties.reportingDataAnnotations/create
- https://support.google.com/analytics/answer/9305587
- https://support.google.com/analytics/answer/9383630
- https://docs.cloud.google.com/iam/docs/keys-create-delete

Geprüft am: 2026-12-02
