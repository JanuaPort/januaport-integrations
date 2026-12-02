# Microsoft-365-Postfach anbinden

Einrichtungsanleitung für die Vorlage `microsoft-graph-mail`: Nachrichten und Anhänge eines einzigen Postfachs lesen, Entwürfe anlegen und auf Wunsch antworten oder senden, mit den engsten Rechten, die Exchange dafür vorsieht.

## Voraussetzungen auf der Gegenseite

- **Ein Entra-Zugang, der App-Registrierungen anlegen darf**, und ein **Exchange-Online-Administrator**, der Berechtigungsbereiche und Rollenzuweisungen anlegen darf (PowerShell). Die Eingrenzung auf ein Postfach ist keine Option, sondern der Kern der Einrichtung.
- **Die Wahl des einen Postfachs.** Geeignet ist ein Postfach für einen Prozess (Rechnungseingang, Anfragen), nicht das Postfach einer Person. Jede Nachricht trägt Absender, Empfänger und Text; ein automatisierter Zugriff auf Postfächer von Beschäftigten ist in Deutschland typischerweise mitbestimmungspflichtig. Der Betreiber ist Verantwortlicher, JanuaPort bewertet das nicht für ihn.
- **Für Antworten oder Senden: ein eigenes Postfach nur für Anfragen von außen.** Der größere Schaden ist nicht die Adresse, sondern der Inhalt: Ein Fremder fragt nach „meinen Terminen", und die KI antwortet mit Daten aus anderen Mails desselben Postfachs. Kein Werkzeug verhindert das; deshalb liegt in diesem Postfach nichts Internes.
- **Eine laufende JanuaPort-Anlage** mit Admin-MCP, in der die Vorlage im Katalog steht (`admin_list_catalog`).

## Was angelegt wird

Alles ist auf genau ein Postfach begrenzt.

1. **Eine eigene App-Registrierung in Entra, nur für Mail.** Kontotyp: nur dieses Verzeichnis; keine Weiterleitungs-URI, denn es meldet sich kein Mensch an. Eigene App, weil ein Geheimnis nie Postfach und Dokumente zugleich öffnen soll. **Sie bekommt keine Graph-Berechtigung und keine Administratorzustimmung.**
2. **Ein Client Secret** mit notiertem Ablaufdatum. JanuaPort holt damit ein Token ohne angemeldeten Menschen.
3. **Eine Exchange-Rolle auf genau ein Postfach (RBAC for Applications).** Das ist die eigentliche Berechtigung:
   - Ein Dienstprinzipal-Zeiger auf die App (Werte aus den Unternehmensanwendungen, nicht aus den App-Registrierungen). Vorher einmal je Mandant die Organisationsanpassung freischalten, sonst lehnt Exchange eigene Bereiche ab.
   - Ein Berechtigungsbereich mit dem Filter auf die Hauptadresse des einen Postfachs.
   - Die Rolle `Application Mail.Read`, zugewiesen mit genau diesem Bereich, wenn nur gelesen wird (auch `save_attachment`). `Application Mail.ReadWrite` stattdessen erst, wenn `create_draft`, `move_message` oder `mark_read` gewählt sind; sie schließt das Lesen ein.
   - Eine Gegenprobe mit `Test-ServicePrincipalAuthorization`: wahr für das Postfach, falsch für jedes andere.

   **Warum nicht in Entra?** Eine Mail-Berechtigung dort gilt für alle Postfächer des Mandanten. Entra- und Exchange-Rechte addieren sich: Bleibt `Mail.ReadWrite` zusätzlich zugestimmt, ist die Postfach-Grenze wirkungslos. Der ältere Weg, die Application Access Policy, begrenzt eine in Entra erteilte Zustimmung; Microsoft rät von neuen Policies ab. Genau ein Weg, nie beide.
4. **Nur bei Bedarf zum Senden: ein zweiter, eigener Bereich mit der Rolle `Application Mail.Send`**, allein auf das Anfrage-Postfach, nie derselbe Bereich wie fürs Lesen. Ein eigener Sendebereich hält das Senden auf das Anfrage-Postfach, auch wenn der Lesebereich später wächst. Die Graph-Berechtigung `Mail.Send` wird nie erteilt; sie gälte mandantenweit.
5. **Eine JanuaPort-Integration aus der Vorlage mit ausdrücklicher Werkzeugauswahl.** Lesen: `list_messages`, `get_message`, `list_attachments`, `read_attachment`. Schreibend: `create_draft` (legt nur einen Entwurf ab), `reply` (antwortet einer vorhandenen Nachricht nur an deren Absender oder Antwortadresse) und `send_mail` (neue Mail an eine frei gewählte Adresse). Wähle `reply` und `send_mail` nur, wenn der Ablauf sie braucht. Dazu gehören die Werkzeuge `save_attachment` (legt einen Anhang auf einer Ablage ab, braucht eine Ablage-Integration als Ziel), `move_message` und `mark_read`. `save_attachment` kommt mit `Mail.Read` aus; `move_message` und `mark_read` brauchen `Mail.ReadWrite`.

Die Rechte vergibt ein Token oder Team **tool-genau** für jedes schreibende Werkzeug: Ein Recht auf die ganze Integration erfasst Schreibwerkzeuge nie. Ein Token, das nur antworten soll, bekommt `list_messages`, `get_message` und `reply` und sonst nichts.

## Welche Werte JanuaPort braucht

Vorlagen: `microsoft-graph-mail` (4.x)

| Wert | Geheim? | Woher | Wohin |
|---|---|---|---|
| Mandanten-ID (Verzeichnis-ID) | nein | Übersicht der App-Registrierung | Zielwert der Integration (Token-Adresse) |
| Anwendungs-ID (Client-ID) | nein | Übersicht der App-Registrierung | Zielwert der Integration (Client-ID) und Exchange-Dienstprinzipal |
| Postfachadresse | nein | der Betreiber | **nicht** in die Vorlage, sondern als Parameter `mailbox` jedes Aufrufs; die Grenze zieht Exchange |
| **Client Secret** | **ja** | App-Registrierung, einmal sichtbar | **nur** in den Vault, Name `microsoft-graph-mail` |

Die IDs sind Kennungen, keine Geheimnisse; die Vorlage trägt dafür nur die Null-GUID `00000000-0000-0000-0000-000000000000` als Platzhalter, den die Aktivierung ablehnt. Eine KI legt die Integration mit `admin_create_integration` an (Vorlage `microsoft-graph-mail`, Lesewerkzeuge in `tools`, Schreibwerkzeuge nur ausdrücklich in `write_tools`).

**Das Client Secret gibt ausschließlich ein Mensch ein**, über die Admin-GUI, die REST-Schnittstelle oder die Kommandozeile (`jnpt credential set --name microsoft-graph-mail`, Wert über die Standardeingabe). Die KI fragt nie danach und schreibt es nirgends hin. Sie kann mit `admin_prepare_credential` nur die leere Stelle im Vault anlegen.

## Prüfen

1. `admin_check_connector` prüft Spec, Platzhalter und das Credential. **Eine Probe gegen Microsoft gibt es hier nicht:** Jedes Werkzeug braucht `mailbox`, die Adresse steht bewusst nicht in der Vorlage.
2. Der erste echte Beleg ist ein Aufruf von `list_messages` auf das freigegebene Postfach: HTTP 200.
3. **Gegenprobe:** derselbe Aufruf auf ein zweites, existierendes Postfach muss 403 liefern. Erst diese Richtung belegt die Grenze.
4. **Beim Senden:** `reply` oder `send_mail` mit einer Testmail aus einem eigenen Testpostfach (202, die Mail steht in „Gesendete Elemente"), dann dieselbe Anfrage mit einem nicht freigegebenen Postfach (403). Bei 202 statt 403 nicht weitermachen und Rolle, Bereich und Entra-Zustimmung prüfen.
5. Erst danach vergibt der Mensch die Rechte (`admin_set_team_scopes` oder `admin_set_tool_token_scopes`).

Änderungen an App-Rechten greifen laut Microsoft nach 30 Minuten bis 2 Stunden; `Test-ServicePrincipalAuthorization` umgeht diesen Zwischenspeicher, der echte Aufruf nicht. Ein 403 direkt nach der Einrichtung ist kein Beweis.

| Meldung | Meist die Ursache |
|---|---|
| HTTP 401 | Token-Bezug scheitert: Mandanten-ID oder Anwendungs-ID falsch, oder das Secret ist abgelaufen. |
| HTTP 403 | Die Anmeldung hat geklappt; das Postfach liegt nicht im Bereich der Rolle, die Änderung wirkt noch nicht, oder (nur beim Altweg mit Zustimmung in Entra) JanuaPort hält ein Token von vor der Zustimmung und muss neu starten. |
| HTTP 429 | Microsoft drosselt; JanuaPort wiederholt bewusst nicht. |

## Grenzen und Datenschutz

- **Das Recht ist gröber als die Werkzeuge**, sobald `Application Mail.ReadWrite` vergeben ist: Es erlaubt auch das Ändern und Löschen von Mails. Verengt wird auf ein Postfach (Exchange), auf einzelne Werkzeuge (tool-genaue Rechte) und durch das Audit-Protokoll.
- **`mailbox` wählt die KI.** Die Postfach-Grenze gilt allein in Exchange, nicht in der Vorlage.
- **Senden hat keinen Freigabeschritt.** `reply` ist auf zehn Aufrufe je UTC-Tag begrenzt und geht an die Antwortadresse der Nachricht, die der Absender selbst setzt. `send_mail` hat keinen Tagesdeckel und prüft weder Adresse noch Domain; Text ist Klartext, ohne Anhänge, BCC und HTML. Ein 202 heißt nur, dass Microsoft die Mail angenommen hat. Nach einem Fehler erst in „Gesendete Elemente" nachsehen (er kann gesendet haben), dann wiederholen.
- **Was im Audit steht:** Postfach, Empfänger und Betreff im Klartext, der Text geschwärzt. Den Wortlaut belegt „Gesendete Elemente".
- **Anhänge liefern Text, nie die Datei.** PDF-Textebene, eingebettete E-Rechnungs-XML, Word, Excel, PowerPoint, XML, CSV, JSON; kein OCR, keine verschlüsselten PDFs, höchstens 10 MiB je Anhang, ein Anhang je Aufruf.
- **Freitext trägt Personenbezug.** Die Pseudonymisierung ist für diese Vorlage nicht vorbelegt. Die Filter gelten nur auf dem Weg durch JanuaPort; ein direkt angebundener KI-Client sieht alle Felder roh.
- **Bedingter Zugriff greift nicht:** Das Token entsteht ohne angemeldeten Menschen; die Anmeldeprotokolle der App zeigen die Zugriffe.
- **Das Secret läuft ab** (in Entra höchstens 24 Monate), danach 401. Erneuern an derselben App-Registrierung; ein Mensch ersetzt den Wert im Credential `microsoft-graph-mail` samt Ablaufdatum, dann `admin_check_connector`, danach das alte Secret löschen.
- **Suche und Filter** schließen sich aus; geblättert wird nur über Zeitraum und `skip`, nie automatisch. Die Liste umfasst alle Ordner des Postfachs.

## Quellen

- https://learn.microsoft.com/en-us/exchange/permissions-exo/application-rbac
- https://learn.microsoft.com/en-us/graph/api/user-list-messages?view=graph-rest-1.0
- https://learn.microsoft.com/en-us/graph/api/message-get?view=graph-rest-1.0
- https://learn.microsoft.com/en-us/graph/api/attachment-get?view=graph-rest-1.0
- https://learn.microsoft.com/en-us/graph/api/user-post-messages?view=graph-rest-1.0
- https://learn.microsoft.com/en-us/graph/api/message-reply?view=graph-rest-1.0
- https://learn.microsoft.com/en-us/graph/api/user-sendmail?view=graph-rest-1.0
- https://learn.microsoft.com/en-us/entra/identity-platform/v2-oauth2-client-creds-grant-flow

Geprüft am: 2026-12-01
