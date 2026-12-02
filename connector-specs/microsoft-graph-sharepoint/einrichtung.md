# SharePoint-Dokumentbibliothek anbinden

Einrichtungsanleitung für die Vorlage `microsoft-graph-sharepoint`: Bibliotheken, Ordner und Dateien einer einzigen SharePoint-Site lesen, nur als Metadaten, mit der engsten Berechtigung, die Microsoft dafür vorsieht.

## Voraussetzungen auf der Gegenseite

- **Ein Entra-Zugang, der App-Registrierungen anlegen und Administratorzustimmung erteilen darf**, und ein **SharePoint-Administrator oder höher**. Den Site-Grant setzt nur ein Mensch mit dieser Rolle; die Graph-Berechtigung dafür (`Sites.FullControl.All`) ist laut Microsoft bewusst sehr hoch und wird nie der neuen App erteilt: Der Administrator setzt den Grant mit eigenem Werkzeug. JanuaPort führt den Grant nie selbst aus.
- **Die eine Site steht fest**, samt Dokumentbibliothek und ihrer Adresse (`https://<mandant>.sharepoint.com/sites/<Name>`). Die App kann sie nicht selbst finden: Site-Suche und Wurzel-Site sind für sie gesperrt, und das ist richtig so.
- **Die Site enthält nur, was die KI sehen darf.** Der Grant vererbt sich auf alle Bibliotheken, Ordner und Dateien der Site. Soll die KI nur einen Teil sehen, entsteht dafür eine eigene Site.
- **Eine laufende JanuaPort-Anlage** mit Admin-MCP, in der die Vorlage im Katalog steht (`admin_list_catalog`).

## Was angelegt wird

Es entstehen fünf Dinge, alle auf genau eine Site begrenzt.

1. **Eine eigene App-Registrierung in Entra, nur für diese Site.** Kontotyp: nur dieses Verzeichnis; keine Weiterleitungs-URI, denn es meldet sich kein Mensch an. Eigene App: Weder die Mail-App noch eine App der JanuaPort Box wird erweitert, damit ein Geheimnis nie Postfach und Dokumente zugleich öffnet. Je Site eine eigene App, nie zwei Site-Grants an einer App.
2. **Die Graph-Berechtigung `Sites.Selected` (Anwendung) mit Administratorzustimmung.** Genau diese eine. Allein bewirkt sie **nichts**: Eine App mit einer `Selected`-Zustimmung hat zunächst keinen Zugriff. Nicht vergeben werden `Sites.Read.All` und `Sites.ReadWrite.All` (sie gelten für jede Site des Mandanten und machen den Grant wirkungslos) und die feineren `*.SelectedOperations.Selected` (sie erzeugen eigene Rechte je Objekt und brechen die Vererbung innerhalb der Site).
3. **Ein Client Secret** mit notiertem Ablaufdatum. JanuaPort holt damit ein Token ohne angemeldeten Menschen.
4. **Der Site-Grant mit der Rolle `read`.** Das ist die eigentliche Freigabe. Der Administrator ermittelt die Site-ID (Abruf `GET /sites/<host>:/sites/<Name>`, Antwort in der Form `host,guid,guid`) und legt dann `POST /sites/<siteId>/permissions` an, mit `roles: ["read"]` und der **Anwendungs-ID** der App (nicht der Objekt-ID) als Empfänger. Er notiert die zurückgegebene Berechtigungs-ID, denn mit ihr nimmt er die Freigabe wieder zurück. `write`, `owner` und `fullcontrol` wären für diese Vorlage zu viel.
5. **Eine JanuaPort-Integration aus der Vorlage** mit den vier Lesewerkzeugen (`get_site`, `list_libraries`, `list_children`, `get_item`) und der Site-ID als Instanzwert `site_id`. Sie hat kein Schreibwerkzeug.

Es gibt zwei unabhängige Notbremsen: den Grant löschen (nur diese Site) oder die Zustimmung in Entra entziehen (alle Sites dieser App). Danach antwortet die Integration wieder mit 403, ohne dass jemand ein Secret anfasst.

## Welche Werte JanuaPort braucht

Vorlagen: `microsoft-graph-sharepoint` (3.x)

| Wert | Geheim? | Woher | Wohin |
|---|---|---|---|
| Mandanten-ID (Verzeichnis-ID) | nein | Übersicht der App-Registrierung | Zielwert der Integration (Token-Adresse) |
| Anwendungs-ID (Client-ID) | nein | Übersicht der App-Registrierung | Zielwert der Integration (Client-ID) und Empfänger des Site-Grants |
| Site-ID (`host,guid,guid`) | nein | Abruf der Site durch den Administrator | Instanzwert `site_id` der Integration |
| **Client Secret** | **ja** | App-Registrierung, einmal sichtbar | **nur** in den Vault, Name `microsoft-graph-sharepoint` |

Die IDs sind Kennungen, keine Geheimnisse; die Vorlage trägt dafür nur die Null-GUID `00000000-0000-0000-0000-000000000000` als Platzhalter, den die Aktivierung ablehnt. Eine KI legt die Integration mit `admin_create_integration` an (Vorlage `microsoft-graph-sharepoint`, die vier Lese-Werkzeuge, `instance` mit `site_id`); verlangt die Anlage dafür eine Freigabe für Zieladressen, bittet sie den Menschen darum, oder dieser legt die Integration selbst an. Bei einer älteren Integration ohne `site_id` rät niemand einen Wert: Er wird bei der Anhebung (`admin_upgrade_connector`) ausdrücklich genannt.

**Das Client Secret gibt ausschließlich ein Mensch ein**, über die Admin-GUI, die REST-Schnittstelle oder die Kommandozeile (`jnpt credential set --name microsoft-graph-sharepoint`, Wert über die Standardeingabe). Die KI fragt nie danach und schreibt es nirgends hin. Sie kann mit `admin_prepare_credential` nur die leere Stelle im Vault anlegen.

## Prüfen

1. `admin_check_connector` für die neue Integration. Die vierte Stufe ruft `get_site` wirklich auf; sie belegt, dass der Grant greift.
2. **Gegenprobe:** Dieselbe Vorlage mit der Site-ID einer zweiten, nicht freigegebenen Site muss HTTP 403 liefern, nicht 200 und nicht 404. Erst diese Richtung belegt die Grenze. Der Administrator kann zusätzlich die Berechtigungen der Site abrufen (`GET /sites/<siteId>/permissions`): Dort steht genau diese eine App.
3. `list_libraries`, danach `list_children` mit `folder_id` gleich `root` für die oberste Ebene. In keiner Antwort steht ein Download-Link.
4. Erst danach vergibt der Mensch die Lese-Berechtigung (`admin_set_team_scopes`).

| Meldung | Meist die Ursache |
|---|---|
| HTTP 401 | Token-Bezug scheitert: Mandanten-ID oder Anwendungs-ID falsch, oder das Secret ist abgelaufen. |
| HTTP 403 | Die Anmeldung hat geklappt, aber der Grant fehlt oder gilt einer anderen Site, `Sites.Selected` ist nicht zugestimmt, oder JanuaPort hält noch ein Token von vor der Zustimmung (bis zu eine Stunde): neu starten. |
| HTTP 404 | Die Site-ID stimmt nicht. Das ist keine Ablehnung: Die App durfte fragen, es gibt dort nur nichts. |
| HTTP 429 | Microsoft drosselt; JanuaPort wiederholt bewusst nicht. |

**Nicht verifiziert:** Ob Graph die Pfadform unter der Site auch für Elemente einer Bibliothek annimmt und ob eine Bibliotheks-ID einer fremden Site mit 403 oder 404 abgelehnt wird, ist live nicht belegt. Verlasse dich auf den Grant, nicht auf den Pfad: Je Site eine eigene App bleibt die Grenze.

## Grenzen und Datenschutz

- **Nur Metadaten, nie Inhalt.** Die KI erfährt Namen, Größe, Änderungszeit und die Adresse zum Öffnen. Sie bekommt nie den Inhalt einer Datei und nie einen Download-Link: Graph liefert Inhalte über eine vorauthentifizierte Adresse, die ohne Anmeldung funktioniert; wer sie sieht (Audit, Chatverlauf, Bildschirmfoto), lädt die Datei an jeder Prüfung vorbei. Die Adresse zum Öffnen verlangt dagegen eine Anmeldung. Braucht ein Ablauf Dateiinhalte, ist der Weg ein eigener (Beisteller und Datei-Integration), nicht diese Vorlage.
- **Der Grant vererbt sich auf die ganze Site.** Ordnergenaue Freigaben sind hier nicht vorgesehen.
- **Dateinamen sind Personenbezug.** Namen wie „Kündigung_Mustermann" stehen im Klartext in der Antwort; die Pseudonymisierung ist nicht vorbelegt. Die Filter gelten nur auf dem Weg durch JanuaPort.
- **Bedingter Zugriff greift nicht.** Das Token entsteht mit dem Secret der App ohne angemeldeten Menschen. Sinnvoll ist ein Blick in die Anmeldeprotokolle der App.
- **Das Secret läuft ab** (in Entra höchstens 24 Monate), danach liefert jeder Aufruf 401. Erneuert wird es an derselben App-Registrierung: ein neues Secret anlegen, ein Mensch ersetzt den Wert im Credential `microsoft-graph-sharepoint` samt neuem Ablaufdatum, dann `admin_check_connector`, erst danach das alte Secret löschen.
- **Blättern ist Handarbeit:** `top` setzt die Seitengröße, die Antwort nennt die Folgeadresse, aus der der Wert von `$skiptoken` als `skiptoken` in den nächsten Aufruf geht.
- **Eine Bibliothek ist kein Archiv.** Menschen verschieben, benennen um und löschen; die Element-ID bleibt stabil, der Pfad nicht.

## Quellen

- https://learn.microsoft.com/en-us/graph/permissions-selected-overview
- https://learn.microsoft.com/en-us/graph/api/site-post-permissions?view=graph-rest-1.0
- https://learn.microsoft.com/en-us/graph/api/site-get?view=graph-rest-1.0
- https://learn.microsoft.com/en-us/graph/api/drive-list?view=graph-rest-1.0
- https://learn.microsoft.com/en-us/graph/api/driveitem-list-children?view=graph-rest-1.0
- https://learn.microsoft.com/en-us/graph/api/driveitem-get?view=graph-rest-1.0
- https://learn.microsoft.com/en-us/entra/identity-platform/v2-oauth2-client-creds-grant-flow

Geprüft am: 2026-12-01
