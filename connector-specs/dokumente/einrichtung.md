# Wissensspeicher (Dokumente) anbinden

Einrichtungsanleitung für die Vorlage `dokumente`: Die KI sucht in genau einem Wissensbereich des JanuaPort-Suchdienstes (Wissensspeicher) nach Textstellen eigener Dokumente und liest Umgebung, Quelle und Metadaten eines Treffers. Gegenseite ist der Suchdienst, kein Fremdanbieter.

## Voraussetzungen auf der Gegenseite

- **Ein laufender Suchdienst**, der den gewünschten Wissensbereich bedient und aus dem JanuaPort-Container erreichbar ist (gleiches Docker-Netz oder lokales Netz). Der Bereich ist eingelesen; ein leerer oder noch nicht eingelesener Bereich antwortet 503.
- **Der Dienstschlüssel** (Konfigurationswert `RAG_API_KEY` des Suchdienstes, mindestens 16 Zeichen), den der Betreiber des Suchdienstes kennt.
- **Der Name des Bereichs.** Ein Bereich ist eine Sammlung eingelesener Dokumente und genau eine JanuaPort-Integration. Mehrere Bereiche bekommen mehrere Integrationen.
- **Der Datenschutz ist geklärt.** Eigene Dokumente können Personenbezug tragen; der Betreiber ist Verantwortlicher, JanuaPort bewertet das nicht für ihn.
- **Eine laufende JanuaPort-Anlage** mit Admin-MCP, in der die Vorlage im Katalog steht (`admin_list_catalog`).

## Was angelegt wird

Es entstehen zwei Dinge, beide auf einen Bereich begrenzt.

1. **Eine JanuaPort-Integration aus der Vorlage**, benannt `dokumente-<bereich>` (etwa `dokumente-technik`). Nicht `wissen-…`: `wissen` ist im Gateway reserviert, `wissen_search` und `wissen_get` sind Basiswerkzeuge jedes Zugangs; ein ähnlicher Name verwirrt ein kleines Modell. Die Werkzeuge heißen dann `dokumente_technik_search` und so weiter. Es sind vier, alle lesend, ein schreibendes gibt es nicht:

| Werkzeug | Zweck | Recht auf der Gegenseite |
|---|---|---|
| `search` | Hybridsuche (Vektor und Stichwort) mit `q` (2 bis 1000 Zeichen) und `top_k` (Standard 5, höchstens 20): Passagen mit Quelle, Seite, Abschnitt und vollem Text | der Dienstschlüssel |
| `get_chunk_context` | eine Passage per `id` aus einem Treffer, dazu bis zu `context` (höchstens 3) Nachbarn | wie oben |
| `get_document_info` | Metadaten eines Quelldokuments per `dokument_hash` (Pfad, Dateiname, Zahl der Passagen, Zeitpunkt des Einlesens), ohne Text | wie oben |
| `get_area_status` | Erreichbarkeit und Zahl der Passagen des Bereichs (Prüfaufruf) | wie oben |

   **Der Bereich steht fest in der Basisadresse** (`…/bereiche/<bereich>`), nie als Parameter. Warum: Eine Team-Sicht kann einen Parameter nicht einschränken, eine feste Adresse schon. Wer `dokumente-technik:search` bekommt, kann nur in `technik` suchen.
2. **Die Rechte in JanuaPort** (`admin_set_team_scopes`), je Werkzeug oder für die ganze Integration; alle vier lesen nur.

**Offen:** Nach der Schnittstellenbeschreibung gibt es einen Dienstschlüssel, nicht einen je Bereich. Dann hält die Bereichsgrenze JanuaPort, nicht der Dienst; wer den Schlüssel kennt, erreicht den Dienst auch direkt. Ob ein Betreiber je Bereich einen eigenen Dienst mit eigenem Schlüssel betreiben sollte, entscheidet er.

## Welche Werte JanuaPort braucht

Vorlagen: `dokumente` (1.x)

| Wert | Geheim? | Woher | Wohin |
|---|---|---|---|
| Basisadresse mit Bereich | nein | Betreiber des Suchdienstes: Host, Port und `/bereiche/<bereich>` | Zielwert `base_url` der Integration |
| Bereichsname | nein | Betreiber | Ende der Basisadresse und Name der Integration |
| **Dienstschlüssel** | **ja** | Konfiguration des Suchdienstes | **nur** in den Vault, Name je Bereich, z. B. `dokumente-<bereich>-rag-key` (die Vorlage nennt `dokumente-rag-key` als Platzhalter) |

Die Vorlage trägt eine Beispieladresse mit Platzhalter-Host; die Aktivierung lehnt sie ab, bis der eigene Host steht. Eine KI legt die Integration mit `admin_create_integration` an (Vorlage `dokumente`, Name `dokumente-<bereich>`, `credential` mit dem Vault-Namen, `base_url` mit der vollen Adresse samt Bereich, die vier Lese-Werkzeuge). Die Zieladresse braucht die Freigabe für Zieladressen (`target_address`); bittet die Anlage darum, fragt die KI den Menschen. Adressen im lokalen Netz mit `http://` sind der übliche Fall; TLS vor dem Dienst ist Sache des Betreibers.

**Der Dienstschlüssel gehört ausschließlich einem Menschen**, über die Admin-GUI, die REST-Schnittstelle oder die Kommandozeile (`jnpt credential set --name dokumente-<bereich>-rag-key`, Wert über die Standardeingabe). Die KI fragt nie danach und schreibt ihn nirgends hin. Sie kann mit `admin_prepare_credential` nur die leere Stelle im Vault anlegen.

## Prüfen

1. `admin_check_connector` für die neue Integration. Die vierte Stufe ruft `get_area_status` wirklich auf; sie belegt Adresse, Schlüssel und Bereich.
2. **Gegenprobe:** eine Kopie mit erfundenem Bereich oder `search` mit `top_k` 21 oder `q` aus einem Zeichen liefert 404 beziehungsweise 422.
3. `search` mit einem Begriff, der sicher in den Dokumenten steht, liefert Treffer mit der erwarteten Quelle; `get_chunk_context` mit der `id` und `get_document_info` mit dem `dokument_hash` aus dem Treffer liefern 200.
4. Erst danach vergibt der Mensch die Rechte (`admin_set_team_scopes`).

| Meldung | Meist die Ursache |
|---|---|
| HTTP 401 | Schlüssel fehlt oder ist falsch. Ohne Grund im Text, auch bei erfundenem Bereich (kein Hinweis, ob ein Bereich existiert). |
| HTTP 404 | Bereich, Passage oder Dokument unbekannt, oder es gehört zu einem anderen Bereich; beides sieht gleich aus. |
| HTTP 422 | `top_k` über 20, `context` über 3, `q` zu kurz, zu lang oder nur Leerraum. |
| HTTP 503 | Index oder Embedding-Modell des Suchdienstes nicht erreichbar, oder der Bereich ist noch nicht eingelesen; vorübergehend, ohne interne Adresse im Text. |
| HTTP 500 | Fehler im Suchdienst selbst, nicht der Anfrage. |

## Grenzen und Datenschutz

- **Nur Suche und Lesen von Passagen.** Kein Auflisten aller Dokumente, kein ganzes Dokument, kein Schreiben, kein Einlesen; Blättern gibt es nicht, die KI fragt enger.
- **`score` ist kein Ähnlichkeitswert.** Er ordnet Treffer nur innerhalb einer Antwort. Ob der Dienst mit Neubewertung (Reranker) läuft, ändert die Skala und ist am Antwortformat nicht ablesbar; fällt der Reranker aus, antwortet die Suche mit 200 ohne Neubewertung.
- **Der Text ist ungekürzt.** `top_k` steuert, wie viel Kontext eine Antwort kostet; bei 20 langen Passagen kann sie sehr groß werden.
- **Dieselbe Datei unter mehreren Pfaden** erscheint mit jeder Quelle getrennt; `get_document_info` nennt dann eine davon.
- **Personenbezug:** Suchbegriffe können Personenbezug tragen. `redact_params` schwärzt `q` im Audit, und der Suchdienst schreibt `q` nicht in sein Protokoll. Steht die Protokolltiefe auf „Abfragen“ oder höher, steht `q` im Protokoll von JanuaPort. Die Passagen selbst sind eigene Dokumente und kommen ohne Pseudonymisierung durch; mit einem lokalen Modell ist das gewollt. Wer ein Cloud-Modell nachschaltet, ergänzt in seiner Kopie der Spec eine Pseudonymisierung des Feldes `text` bei `search` und `get_chunk_context` (Muster IBAN, E-Mail, Telefon).
- **Erste Suche nach einer Pause kann länger dauern** (etwa zwei Sekunden): Das Embedding-Modell wird nachgeladen. Ollama entlädt es nach fünf Minuten Leerlauf, `OLLAMA_KEEP_ALIVE` verlängert das.
- **Erneuerung des Schlüssels:** Der Dienstschlüssel läuft nicht ab. Wechseln erfolgt in der Konfiguration des Suchdienstes (`RAG_API_KEY`); der neue Wert ersetzt durch einen Menschen das Credential gleichen Namens (Admin-GUI unter Zugangsdaten, REST oder `jnpt credential set --name dokumente-<bereich>-rag-key`), danach `admin_check_connector`. Bis dahin liefert jeder Aufruf 401.

## Quellen

- https://januaport.ai/docs
- https://docs.ollama.com/faq

Geprüft am: 2026-12-02
