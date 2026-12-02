# Bing Webmaster und IndexNow anbinden

Einrichtungsanleitung für die Vorlagen `bing-webmaster` (Indexstand und Sitemaps lesen) und `bing-webmaster-manage` (Adressen und Sitemaps bei Bing und über IndexNow anmelden): für eine öffentliche Website, über einen eigenen Dienst, der den Bing-Schlüssel hält.

## Voraussetzungen auf der Gegenseite

- **Ein Bing-Konto mit Zugang zu Bing Webmaster Tools**, in dem die Website hinzugefügt und bestätigt ist. Bing gibt den API-Schlüssel an das Konto, nicht an eine Website: Er gilt für alle bestätigten Websites dieses Kontos.
- **Der Betreiber hat den Beisteller `bing-webmaster` installiert** und konfiguriert: Website-Adresse, erlaubte Hosts und optional den IndexNow-Schlüssel. Das steht dort, nie in JanuaPort.
- **Für IndexNow (optional):** Der Betreiber der Website legt im Wurzelverzeichnis der Website eine Textdatei an, deren Name der Schlüssel ist und deren Inhalt der Schlüssel ist. Ohne Schlüssel in der Konfiguration meldet nur `indexnow_submit_urls` „nicht eingerichtet“.
- **Eine laufende JanuaPort-Anlage** mit Admin-MCP, in der die Vorlagen im Katalog stehen (`admin_list_catalog`).

## Was angelegt wird

**Warum ein Beisteller?** Die Bing-Schnittstelle nimmt den Schlüssel nur als Parameter der Adresse (`apikey`) an. Connector-Vorlagen setzen Zugangsdaten aber nur in Kopfzeilen. Deshalb hält ein privater Beisteller den Bing-Schlüssel und spricht Bing selbst an; JanuaPort kennt nur einen Bridge-Key, mit dem es den Beisteller anspricht. Der Bing-Schlüssel steht so nur in der ausgehenden TLS-Verbindung des Beistellers, nie im Gateway, im Audit oder im Protokoll.

**Warum zwei Vorlagen?** Ein Recht auf eine ganze Integration soll nie etwas ändern. `bing-webmaster` liest nur; `bing-webmaster-manage` enthält ausschließlich schreibende Werkzeuge, jedes mit eigenem Recht.

Auf der Gegenseite entsteht **ein API-Schlüssel**, am besten in einem Bing-Konto, das nur diese Website verwaltet. **Ehrlich:** Das Recht ist breiter, als die Vorlagen nutzen. Bing kennt keine Rechte je Website oder Werkzeug; enger wird es nur durch das eigene Konto und durch den Beisteller, der ausschließlich die konfigurierte Website und die erlaubten Hosts anspricht. Microsoft empfiehlt für Anwendungen OAuth; der Beisteller nutzt den Schlüssel.

| Vorlage | Werkzeug | Bing-Aufruf |
|---|---|---|
| `bing-webmaster` | `url_info` | Indexeintrag einer Seite (GetUrlInfo) |
| | `sitemaps` | registrierte Sitemaps und Feeds (GetFeeds) |
| | `submission_quota` | Einreichungsquote (GetUrlSubmissionQuota) |
| `bing-webmaster-manage` | `submit_urls` | bis zu 100 Adressen anmelden (SubmitUrlBatch) |
| | `submit_sitemap` | Sitemap anmelden (SubmitFeed) |
| | `indexnow_submit_urls` | bis zu 100 Adressen über IndexNow anmelden |

## Welche Werte JanuaPort braucht

Vorlagen: `bing-webmaster` (1.x), `bing-webmaster-manage` (1.x)

| Wert | Geheim? | Woher | Wohin |
|---|---|---|---|
| **Bridge-Key** | **ja** | Zufallswert, vom Betreiber auf der Anlage erzeugt | Vault, Name `bing-webmaster` (beide Vorlagen), gleicher Wert wie die Stelle des Beistellers |
| **Bing-API-Schlüssel** | **ja** | Bing Webmaster Tools, Bereich API-Zugriff, einmal sichtbar | **nicht** in eine Integration, sondern in die Stelle des Beistellers (Admin-GUI, Basis-Einrichtung) |
| IndexNow-Schlüssel | nein, öffentlich | Website-Betreuung | Konfiguration des Beistellers |

Die Vorlagen haben keine Instanzwerte. Eine KI legt die Integrationen mit `admin_create_integration` an (Vorlage, `credential` gleich `bing-webmaster`) und die leere Credential-Stelle mit `admin_prepare_credential`. Das Ziel ist eine private Adresse im Netz der Beisteller; dafür gibt der Mensch den Zieladress-Schalter frei oder legt die Integration selbst an (corp, keine Team-Selbstaktivierung).

**Beide Geheimnisse gibt ausschließlich ein Mensch ein:** den Bridge-Key über die Kommandozeile (`jnpt credential set --name bing-webmaster`, Wert über die Standardeingabe), den Bing-Schlüssel in der Admin-GUI. Die KI fragt nie danach.

## Prüfen

1. `admin_check_connector` für `bing-webmaster`: Es ruft `submission_quota` auf und liefert Zahlen für Tag und Monat.
2. `url_info` mit einer Adresse der Website zeigt Entdeckung, letzten Crawl, HTTP-Status und Größe; „keine Daten“ heißt, Bing kennt die Adresse nicht.
3. **Gegenprobe:** `url_info` mit einer Adresse eines fremden Hosts wird vom Beisteller abgewiesen, bevor Bing gefragt wird. Ein Schreibwerkzeug prüft man mit `dry_run`: Es validiert und zeigt die Vorschau, ruft Bing nicht auf.
4. Erst danach vergibt der Mensch Rechte (`admin_set_team_scopes`): Lesen auf `bing-webmaster`, jedes Schreibwerkzeug einzeln (`bing-webmaster-manage:submit_urls`, `…:submit_sitemap`, `…:indexnow_submit_urls`).

| Meldung | Meist die Ursache |
|---|---|
| HTTP 401 | Bridge-Key der Integration weicht von der Stelle des Beistellers ab. |
| HTTP 400 | Adresse nicht erlaubt: kein https, fremder Host, Port, Zugangsdaten oder Fragment. |
| HTTP 403 | In JanuaPort fehlt das Recht auf Integration oder Werkzeug. |
| HTTP 429 | Tagesdeckel des Beistellers oder Quote von Bing erreicht; ein Aufruf, der die Restquote überschritte, geht gar nicht erst hinaus. |
| HTTP 503 bei `indexnow_submit_urls` | Kein IndexNow-Schlüssel konfiguriert. |
| Beisteller-Code `bing_api_key_invalid` | Schlüssel fehlt, gehört nicht zur Website oder wurde bei Bing widerrufen. |

JanuaPort reicht bei Fehlern nur Status und festen Text weiter; die Codes sieht der Betreiber im Protokoll des Beistellers.

## Grenzen und Datenschutz

- **Anmelden ist keine Indexierung.** Eine Einreichung meldet Adressen an und garantiert weder Crawling noch Zeitpunkt noch Aufnahme in den Index. IndexNow antwortet 200 oder 202; 202 heißt, die Schlüsselprüfung steht noch aus.
- **Was nicht geht:** Seitenstatistik und Suchbegriffe (dafür die Google-Vorlagen, `admin_get_doc id=connectoren/google-reporting`), der Bericht „AI Performance“ (laut Bing ohne Schnittstelle), Crawl, Entfernen oder Blockieren von Adressen.
- **Grenzen im Beisteller:** höchstens 100 Adressen je Aufruf (Bing erlaubt bis zu 500), nie mehr als die von Bing gemeldete Tagesquote, 20 Schreibversuche je Route und UTC-Tag (Fehlversuche zählen, `dry_run` nicht; Zähler beginnt nach Neustart bei null), keine Wiederholung. Was `DailyQuota` und `MonthlyQuota` genau bedeuten, erklärt Microsoft nicht; **offen**, live nicht belegt.
- **Personenbezug:** Es fließen nur öffentliche Adressen und Indexeinträge. Alle Parameter stehen in `redact_params`; ab höherer Audit-Tiefe als `metadaten` stehen sie im Inhaltsspeicher, deshalb vorher die Tiefe für SSO und Token prüfen. Die Antworten sind eine feste Feldliste; Bing-Fehlertexte werden nicht weitergereicht.
- **Erneuern.** Der Schlüssel gehört zum Bing-Konto und Microsoft nennt dafür keine Laufzeit; empfohlen ist ein Wechsel jährlich und bei Verdacht. Ein Konto hat nur einen Schlüssel: Zuerst löscht man ihn dort, dann erzeugt man einen neuen, und jede damit verbundene Anwendung steht still, bis ein Mensch den neuen Wert in die Stelle des Beistellers einträgt (er startet danach selbst neu). Danach `admin_check_connector`. **Entfernen in JanuaPort ist kein Widerruf;** erst das Löschen bei Bing entwertet den Schlüssel. Der Bridge-Key läuft nicht ab; bei Neuerzeugung ersetzt ein Mensch Credential `bing-webmaster` und Stelle durch denselben Wert (`jnpt credential set --name bing-webmaster`, Admin-GUI oder REST). Ein Wechsel des IndexNow-Schlüssels gilt für alle, die damit melden.
- **Stand:** gebaut und synthetisch geprüft, live bei Bing noch nicht belegt.

## Quellen

- https://learn.microsoft.com/en-us/bingwebmaster/getting-access
- https://learn.microsoft.com/en-us/dotnet/api/microsoft.bing.webmaster.api.interfaces.iwebmasterapi.geturlinfo
- https://learn.microsoft.com/en-us/dotnet/api/microsoft.bing.webmaster.api.interfaces.iwebmasterapi.getfeeds
- https://learn.microsoft.com/en-us/dotnet/api/microsoft.bing.webmaster.api.interfaces.iwebmasterapi.geturlsubmissionquota
- https://learn.microsoft.com/en-us/dotnet/api/microsoft.bing.webmaster.api.interfaces.iwebmasterapi.submiturlbatch
- https://learn.microsoft.com/en-us/dotnet/api/microsoft.bing.webmaster.api.interfaces.iwebmasterapi.submitfeed
- https://www.indexnow.org/documentation

Geprüft am: 2026-12-02
