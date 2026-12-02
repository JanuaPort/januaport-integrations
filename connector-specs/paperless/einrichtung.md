# Paperless-ngx anbinden

Einrichtungsanleitung für die Vorlage `paperless`: Dokumente eines Paperless-ngx-Archivs auflisten, filtern und im Volltext suchen, dazu Korrespondenten, Dokumenttypen und Tags nachschlagen, nur als Metadaten und nie den Dokumenttext, mit einem eigenen Lese-Benutzer.

## Voraussetzungen auf der Gegenseite

- **Paperless-ngx ab Version 3.** Die Vorlage sendet fest die API-Version 10; der Hersteller führt für die abgerufene Fassung die Versionen 9 und 10 und weist eine ungültige Version mit 406 ab. Gegen Paperless 2.x ist die Vorlage nicht gebaut und nicht belegt.
- **Ein Administrator in Paperless**, der einen Benutzer anlegt, ihm Rechte gibt und Besitz und Freigaben der Dokumente festlegt.
- **Der Datenschutz ist geklärt.** Ein Archiv ist die Rohquelle von Namen und Adressen, dazu kommen oft besondere Kategorien (Arztbriefe, Lohnunterlagen). Titel tragen oft Personennamen. Der Betreiber ist Verantwortlicher, JanuaPort bewertet das nicht für ihn.
- **Eine laufende JanuaPort-Anlage** mit Admin-MCP, in der die Vorlage im Katalog steht (`admin_list_catalog`). Läuft Paperless im selben Docker-Netz, genügt der Dienstname als Adresse; Klartext-HTTP nur innerhalb eines Docker-Netzes, über jede andere Strecke `https`, denn das Token steht in jedem Aufruf. Ist in Paperless die Liste erlaubter Hostnamen gesetzt (oder die öffentliche Adresse), muss der Name dabei sein, unter dem JanuaPort Paperless anspricht; sonst antwortet Paperless mit 400.

## Was angelegt wird

Es entstehen drei Dinge in Paperless und eine Integration.

1. **Ein eigener Benutzer nur für JanuaPort**, kein Superuser, kein Mitarbeiter-Konto, mit **genau vier Rechten zum Ansehen**: `view_document`, `view_correspondent`, `view_documenttype` und `view_tag`. Kein Recht zum Ändern, Anlegen oder Löschen. Schreibversuche dieses Benutzers weist Paperless mit 403 ab, weil es die Rechte je Objektart vor dem einzelnen Objekt prüft. Eigener Benutzer, denn das Token trägt alle Rechte seines Benutzers.
2. **Besitz und Freigaben der Dokumente.** Das ist der eigentliche Hebel. Ein Benutzer sieht in Paperless seine eigenen Dokumente, die für ihn freigegebenen und **alle Dokumente ohne Besitzer**. Was über den Eingangsordner eingelesen wurde, hat standardmäßig keinen Besitzer; der Lese-Benutzer sieht es also. Was ihm nicht gehört und nicht freigegeben ist, sieht er nicht: Die Zählung enthält es nicht, `get_document` antwortet 404, die Suche findet es nicht. Wer etwa Lohnunterlagen schützen will, gibt sie einem anderen Benutzer. Korrespondenten, Typen und Tags folgen derselben Regel: Legt jemand sie an, gehören sie ihm, und der Lese-Benutzer sieht sie erst nach einer Freigabe.
3. **Ein API-Token des Lese-Benutzers**, angemeldet als dieser Benutzer erzeugt.
4. **Eine JanuaPort-Integration aus der Vorlage** mit sechs Lesewerkzeugen:

| Werkzeug | Zweck | Recht |
|---|---|---|
| `list_documents` | Dokumente filtern (Titelteil, Korrespondent, Typ, Tag, Datum, laufende Archivnummer) und sortieren; zugleich die Probe | `view_document` |
| `search_documents` | Volltextsuche, Antwort nur Metadaten, beste Treffer zuerst | `view_document` |
| `get_document` | die Metadaten eines Dokuments | `view_document` |
| `list_correspondents` | Korrespondenten mit Anzahl der Dokumente | `view_correspondent` |
| `list_document_types` | Dokumenttypen mit Anzahl | `view_documenttype` |
| `list_tags` | Tags mit Anzahl | `view_tag` |

**Die Vorlage hat keinen Schreibweg.** Sie liefert auch keine Datei, keine Vorschau und keinen Download-Link.

## Welche Werte JanuaPort braucht

Vorlagen: `paperless` (1.x)

| Wert | Geheim? | Woher | Wohin |
|---|---|---|---|
| Adresse der Paperless-Instanz | nein | der Betreiber | Zielwert `base_url` der Integration |
| **API-Token des Lese-Benutzers** | **ja** | Paperless, für diesen Benutzer erzeugt | **nur** in den Vault, Name `paperless` |

Eine KI legt die Integration mit `admin_create_integration` an (Vorlage `paperless`, die sechs Lese-Werkzeuge oder nur die fünf ohne `search_documents`, `base_url`); verlangt die Anlage dafür eine Freigabe für Zieladressen, bittet sie den Menschen darum. Die Vorlage trägt nur eine Beispieladresse, die die Aktivierung ablehnt.

**Das Token gibt ausschließlich ein Mensch ein**, über die Admin-GUI, die REST-Schnittstelle oder die Kommandozeile (`jnpt credential set --name paperless`, Wert über die Standardeingabe). Die KI fragt nie danach und schreibt es nirgends hin. Sie kann mit `admin_prepare_credential` nur die leere Stelle im Vault anlegen.

## Prüfen

1. `admin_check_connector` für die neue Integration. Die vierte Stufe ruft `list_documents` wirklich auf; sie belegt, dass das Token gilt und `view_document` trägt.
2. **Gegenprobe:** Die Zahl `count` in `list_documents` ist kleiner als die Zahl aller Dokumente, sobald es Dokumente mit anderem Besitzer ohne Freigabe gibt; ein solches Dokument liefert in `get_document` 404. Die Antworten tragen keinen Text, keinen Dateinamen und keine Notizen.
3. `list_correspondents`, `list_document_types` und `list_tags` liefern 200; mit einer Kennung daraus filtert `list_documents`.
4. Erst danach vergibt der Mensch die Lese-Berechtigung (`admin_set_team_scopes`). Die Werkzeuge sind einzeln vergebbar.

| Meldung | Meist die Ursache |
|---|---|
| HTTP 400 | Der Hostname steht nicht in der Liste erlaubter Hostnamen von Paperless, oder die Suche ist ungültig. |
| HTTP 401 | Das Token ist falsch oder durch ein neues ersetzt. |
| HTTP 403 | Dem Lese-Benutzer fehlt eines der vier Ansehen-Rechte. |
| HTTP 404 | Das Dokument gibt es nicht oder der Lese-Benutzer darf es nicht sehen, **oder die Seite liegt hinter der letzten**. |
| HTTP 406 | Die API-Version 10 kennt die Instanz nicht (etwa Paperless 2.x). |

## Grenzen und Datenschutz

- **Nur Metadaten, nie der Dokumenttext.** Ausgeliefert werden je Dokument Kennung, Titel, Korrespondent, Typ und Tags (als Kennungen), Datum, Eingangsdatum, Archivnummer, Seitenzahl und Dateityp. Nie: der OCR-Text, Notizen, benutzerdefinierte Felder, Besitzer, Berechtigungen, Dateinamen, Speicherpfad, bei Korrespondenten, Typen und Tags die Zuordnungsregel (enthält oft eine IBAN), Textauszüge der Suche, Dateien, Vorschauen und Download-Links. Die Feldliste ist in der Vorlage fest, die KI kann keine weiteren Felder anfordern.
- **Die Volltextsuche ist eine Sonde.** `search_documents` liefert nur Metadaten, aber ein Treffer verrät, dass Titel oder Dokumenttext die Suchworte enthalten. Wer das Werkzeug vergibt, vergibt diese Auskunft; die übrigen fünf lassen sich ohne sie vergeben. Die Vorlage nutzt die einfache Suche `text`: jedes Wort als Teilstring in Titel oder Inhalt, ohne Feld-Präfixe, Operatoren und Phrasen. Die Suche mit Syntax (`query`) wäre weiter, denn sie reicht laut Quelltext auch an Notizen samt Verfasser und Dateinamen.
- **Das Token hat weder Ablauf noch Rechtebegrenzung** und trägt alle Rechte seines Benutzers; deshalb ist der Lese-Benutzer Pflicht. Restrisiko: Wer das Token hat, kann damit das Profil des Lese-Benutzers ändern, ein Passwort setzen (dann gibt es dessen vier Leserechte auch in der Oberfläche) und ein neues Token erzeugen, wodurch das alte ungültig wird und die Integration ausfällt. Mehr Rechte gewinnt man so nicht. JanuaPort ruft diese Pfade nie auf.
- **Erneuerung:** Das Token läuft nicht von selbst ab, hat also keine Höchstlaufzeit; die Doku des Herstellers nennt keinen Ablauf. Es entsteht am Benutzerprofil des Lese-Benutzers (oder in der Django-Verwaltung) und lässt sich dort durch ein neues ersetzen, das das alte sofort ungültig macht. Eine Erneuerung ist ein Entscheid des Betreibers, etwa nach einem Verdacht. Den neuen Wert gibt ein Mensch ein; er ersetzt das bestehende Credential `paperless` (Admin-GUI unter Zugangsdaten, REST oder `jnpt credential set --name paperless`), danach `admin_check_connector`.
- **Blättern:** höchstens 50 Einträge je Aufruf; `has_more` sagt, ob eine weitere Seite folgt. Eine Seite hinter der letzten beantwortet Paperless mit 404: bei `has_more` falsch aufhören.
- **Unbekannte Filter ignoriert Paperless still.** Die Namen der Vorlage sind gegen den Quelltext geprüft; ein Tippfehler in einer eigenen Erweiterung ergäbe ein Werkzeug, das alles liefert.
- **Personenbezug:** Titel tragen oft Namen („Gehaltsabrechnung Vorname Nachname“), die kein Muster findet. Suchworte und Namensteile (`q`, `title_contains`, `name_contains`) stehen im Audit nur als `[REDACTED]`. Die Pseudonymisierung ist nicht vorbelegt; der Betreiber entscheidet, welche Felder er pseudonymisiert. Betreibt er neben Paperless einen KI-Zusatz, der Dokumenttexte an ein Sprachmodell schickt, gibt es einen zweiten, rohen Weg an JanuaPort vorbei; die Zusage „kein Dokumenttext“ gilt nur für den Weg über JanuaPort.
- **Drosselung:** Der Hersteller nennt keine Grenzen. JanuaPort bremst sich selbst auf etwa vier Aufrufe je Sekunde.
- **Quellenlage:** Die Webseite der Paperless-Dokumentation lässt automatische Abrufe nicht zu; die Quellen unten sind die Dokumentationsdateien des Herstellers in seinem Quellcode-Repository, Stand der abgerufenen Fassung 3.2.1. Filter-, Feld- und Suchverhalten stammt zusätzlich aus dem Quelltext und einem Lauf gegen 3.2.1.

## Quellen

- https://raw.githubusercontent.com/paperless-ngx/paperless-ngx/v3.2.1/docs/api.md
- https://raw.githubusercontent.com/paperless-ngx/paperless-ngx/v3.2.1/docs/usage.md
- https://raw.githubusercontent.com/paperless-ngx/paperless-ngx/v3.2.1/docs/configuration.md

Geprüft am: 2026-12-02
