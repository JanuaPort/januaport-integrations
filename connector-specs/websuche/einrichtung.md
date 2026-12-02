# OpenAI- und Gemini-Websuche anbinden

Einrichtungsanleitung für die Vorlagen `openai-websuche` und `gemini-websuche`: je ein Werkzeug `ask`, das eine Suchfrage an die Websuche des Anbieters schickt und Antworttext samt Quellen zurückgibt, als Trendsignal für die Sichtbarkeit einer Marke in KI-Antworten (GEO-Stichprobe).

## Voraussetzungen auf der Gegenseite

- **Ein Konto beim Anbieter mit aktivierter Abrechnung**, das Projekte und API-Schlüssel verwalten darf: OpenAI-Plattform bzw. Google AI Studio (Gemini-API). Die Websuche ist kostenpflichtig.
- **Klar ist, was abfließt.** Die Frage geht im Klartext an den Anbieter, und dessen Modell setzt daraus eigene Suchanfragen ab. Der Betreiber ist Verantwortlicher und prüft die Nutzungsbedingungen des Anbieters; JanuaPort bewertet das nicht für ihn.
- **Ein Mensch beim Betreiber**, der Rechte auf Integrationen und Datenschutzeinstellungen vergeben darf.
- **Eine laufende JanuaPort-Anlage** mit Admin-MCP, in der die Vorlagen im Katalog stehen (`admin_list_catalog`).

## Was angelegt wird

Es gibt keinen Beisteller und kein Dienstkonto: JanuaPort spricht den Anbieter direkt an. Je Anbieter entstehen drei Dinge:

1. **Ein Projekt nur für diese Messung, darin ein API-Schlüssel.** Eigenes Projekt, damit Ausgabengrenze und Widerruf nichts anderes treffen. **Ehrlich:** Das Recht des Schlüssels ist breiter als die Vorlage; fest verdrahtet sind das Modell (`gpt-5-mini` bei OpenAI, `gemini-3.5-flash-lite` bei Gemini) und das Suchwerkzeug, nicht der Schlüssel. Bei Gemini den Schlüssel auf die Gemini-API beschränken.
2. **Eine Ausgabengrenze beim Anbieter.** Das Gateway setzt für Lesewerkzeuge keinen Kostendeckel; ein Tageslimit am Werkzeug lehnt es als Ladefehler ab. Bei OpenAI gibt es je Projekt ein hartes Ausgabenlimit und Benachrichtigungen bei Schwellen. Bei Gemini gibt es eine monatliche Ausgabengrenze je Projekt; sie wird durchgesetzt, kann aber wegen Abrechnungsverzögerung (etwa zehn Minuten) überschritten werden. Laut Google rechnet Gemini ab Version 3 jede einzelne Suchanfrage des Modells ab, auch ungenutzte; OpenAI rechnet jeden Aufruf des Suchwerkzeugs ab.
3. **Eine JanuaPort-Integration** je Vorlage mit dem einen Werkzeug `ask` und dem Parameter `frage` (freier Text).

## Welche Werte JanuaPort braucht

Vorlagen: `gemini-websuche` (1.x), `openai-websuche` (1.x)

| Wert | Geheim? | Woher | Wohin |
|---|---|---|---|
| **API-Schlüssel OpenAI** | **ja** | Projekt bei OpenAI, einmal sichtbar | **nur** in den Vault, Name `openai-geo` |
| **API-Schlüssel Gemini** | **ja** | Projekt bei Google AI Studio | **nur** in den Vault, Name `gemini-geo` |

Die Vorlagen haben keine Instanzwerte. Eine KI legt die Integration mit `admin_create_integration` an (Vorlage, `credential` gleich `openai-geo` bzw. `gemini-geo`, Werkzeug `ask`) und die leere Stelle mit `admin_prepare_credential`.

**Den Schlüssel gibt ausschließlich ein Mensch ein**, über die Admin-GUI, die REST-Schnittstelle oder die Kommandozeile (`jnpt credential set --name openai-geo`, Wert über die Standardeingabe). Die KI fragt nie danach.

**Pflichtschritt vor dem ersten Aufruf: Rückwandlung abschalten.** Ein Pseudonym in der Frage wird vor dem Aufruf in Klartext zurückgewandelt, auch wenn es in einer anderen Integration entstand; ohne diesen Schritt gehen Klarnamen an den Anbieter. Der Schalter ist eine Betreiber-Einstellung je Integration und Werkzeug und steht bewusst nicht in der Vorlage: `admin_set_tool_privacy` mit `integration`, `tool` gleich `ask` und `rehydrate` gleich `off`. Vorher den Stand mit `admin_get_integration_privacy` lesen und Bestehendes mitgeben: Das Werkzeug ersetzt die Listen als Ganzes. Danach erhält der Anbieter das Pseudonym statt des Klartexts.

## Prüfen

Die Vorlagen haben kein Prüfwerkzeug: `admin_check_connector` prüft Spec und Credential, die Probe gegen den Anbieter entfällt.

1. `admin_get_integration_privacy`: Für `ask` steht die Rückwandlung auf `off`.
2. Eine Probe mit harmloser öffentlicher Frage über `ask` liefert `text` und `quellen` (bei Gemini Umleitungslinks von Google mit der Quelldomain als Titel).
3. Erst danach vergibt der Mensch das Recht auf die ganze Integration, **nur** an das Token der GEO-Messung (`admin_set_tool_token_scopes`), an kein weiteres: Das Recht auf die Integration genügt, weil `ask` ein lesender Aufruf ist; die Frage selbst ist frei, die Grenze ist das Recht.

| Meldung | Meist die Ursache |
|---|---|
| HTTP 401 oder 403 | Schlüssel falsch, widerrufen, abgelaufen oder das Projekt hat keinen Zugriff auf Modell oder Websuche. |
| HTTP 404 | Der Anbieter bietet die festgelegte Modell-ID nicht mehr an; die Vorlage braucht eine neue Fassung. |
| HTTP 429 | Quote oder Ausgabenlimit beim Anbieter erreicht; JanuaPort wiederholt bewusst nicht. |
| Zeitüberschreitung | Antwort dauerte länger als 90 Sekunden. |

## Grenzen und Datenschutz

- **Die Frage ist nirgends fest.** Sie steht im Audit nur auf der Protokolltiefe `metadaten` als `[REDACTED]`; auf höherer Tiefe liegt sie im Inhaltsspeicher, beim Anbieter ist sie nie geschwärzt. Keine Personen- oder Kundendaten in die Frage.
- **Kein Abbild der Verbraucher-App.** Das Ergebnis ist ein Trendsignal: Die ChatGPT-App und Googles KI-Übersichten verwenden eigene Modelle und eigenes Suchverhalten. Das Modell entscheidet selbst, ob es sucht; Antworten schwanken.
- **Was zurückkommt:** Antworttext und Quellen (Adresse, Titel), sonst nichts. Der Text stammt von einem Modell und enthält Fremdinhalte.
- **Kosten:** Jeder Aufruf kostet beim Anbieter; das Skript der Messung begrenzt die Läufe, der Anbieter die Ausgaben.
- **Erneuern.** Beide Schlüssel entstehen am Projekt beim Anbieter. Eine feste Höchstlaufzeit nennen die Anbieter nicht (OpenAI erlaubt Administratoren, eine Laufzeit vorzugeben); Wechsel bei Verdacht und regelmäßig. Neuen Schlüssel erzeugen, ein Mensch ersetzt das Credential gleichen Namens (`openai-geo` bzw. `gemini-geo`) in der Admin-GUI, per REST oder mit `jnpt credential set --name <name>`, bei einer vorgegebenen Laufzeit mit dem neuen Ablaufdatum; danach `admin_check_connector` und eine Probe, dann den alten Schlüssel beim Anbieter löschen. **Ersetzen in JanuaPort ist kein Widerruf.**
- **Stand:** live belegt mit 13 Fragen des Skripts, alle ohne Fehler; Modell-ID, Zugang und Feldpfade bleiben je Anbieter zu prüfen.

## Quellen

- https://developers.openai.com/api/docs/guides/tools-web-search
- https://developers.openai.com/api/reference/resources/responses/methods/create
- https://developers.openai.com/api/docs/guides/production-best-practices
- https://aistudio.google.com/docs/google-search
- https://aistudio.google.com/api-reference/generate-content
- https://aistudio.google.com/docs/api-key
- https://aistudio.google.com/docs/billing

Geprüft am: 2026-12-02
