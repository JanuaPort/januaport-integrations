# Microsoft Teams anbinden

Einrichtungsanleitung für die Vorlage `microsoft-graph-teams`: Kanäle und Nachrichten eines einzigen Teams lesen, mit den engsten Rechten, die Microsoft dafür vorsieht.

## Voraussetzungen auf der Gegenseite

- **Ein Entra-Zugang, der App-Registrierungen anlegen darf**, und ein **Besitzer des Teams**, das angebunden werden soll. Beide Rollen können dieselbe Person haben; sie sind aber zwei verschiedene Berechtigungen, und die Installation im Team ist die, auf die es ankommt.
- **Team und App-Registrierung liegen im selben Mandanten.** Teams lehnt sonst das Hochladen des App-Pakets ab.
- **Teams erlaubt in der Organisation eigene Apps.** Sperrt die Organisation das Hochladen eigener Apps, entscheidet darüber ein Teams-Administrator, nicht JanuaPort und nicht diese Anleitung.
- **Die Mitbestimmung ist geklärt**, bevor das Team angebunden wird. Jede Nachricht trägt den Anzeigenamen ihres Absenders; ein automatisierter Lesezugriff auf Kanäle, in denen Beschäftigte schreiben, ist in Deutschland typischerweise mitbestimmungspflichtig. Der Betreiber ist Verantwortlicher, JanuaPort bewertet das nicht für ihn. Geeignet sind Teams für Prozesse (Wareneingang, Störungen, Bestellungen), nicht Teams, in denen Menschen frei miteinander reden.
- **Eine laufende JanuaPort-Anlage** mit Admin-MCP, in der die Vorlage im Katalog steht (`admin_list_catalog`).

## Was angelegt wird

Es entstehen fünf Dinge, alle klein und alle auf genau ein Team begrenzt.

1. **Eine eigene App-Registrierung in Entra, nur für Teams.** Eigene App, damit ein Geheimnis nie Postfach und Teams zugleich öffnet. Kontotyp: nur dieses Verzeichnis; keine Weiterleitungs-URI, denn es meldet sich kein Mensch an. **Sie bekommt keine Graph-Berechtigung und keine Administratorzustimmung.** Das Recht entsteht erst durch die Installation in Schritt 4.
2. **Ein Client Secret** für diese App, mit notiertem Ablaufdatum. JanuaPort holt damit ein Token ohne angemeldeten Menschen.
3. **Ein Teams-App-Paket ohne Bot und ohne Tab.** Es besteht nur aus dem Manifest, das die Anwendungs-ID der App-Registrierung in `webApplicationInfo.id` trägt und unter `authorization.permissions.resourceSpecific` genau zwei Rechte vom Typ `Application` anfordert (ressourcenspezifische Zustimmung, RSC):

   | Recht | Wofür | Werkzeuge |
   |---|---|---|
   | `ChannelSettings.Read.Group` | Namen, Beschreibung und Art der Kanäle dieses Teams lesen. Nötig, damit die KI eine Kanalkennung findet. | `list_channels` |
   | `ChannelMessage.Read.Group` | Nachrichten dieses Teams lesen. Nötig für Nachrichten, Antworten und eine einzelne Nachricht. | `list_channel_messages`, `list_replies`, `get_message` |

   Jedes Recht trägt ein Werkzeug der Vorlage, und kein Werkzeug braucht mehr. Das Recht gilt nur in dem Team, in dem das Paket installiert ist; für private und geteilte Kanäle gilt es nur, wo die App ausdrücklich hinzugefügt wurde.
4. **Die Installation des Pakets in dem einen Team**, durch einen Team-Besitzer, der dabei die beiden Rechte bestätigt. Erst damit hat die App Zugriff. Dieselbe Installation in einem zweiten Team würde das Recht dort ebenfalls öffnen; die zweite Grenze ist also so eng wie der Kreis der Menschen, die Apps in Teams hochladen dürfen.
5. **Eine JanuaPort-Integration aus der Vorlage**, mit fest eingetragener Team-ID. Auch wenn die App in Entra mehr dürfte: JanuaPort spricht nur dieses eine Team an, und es gibt bewusst kein Werkzeug, das Teams auflistet.

**Nicht vergeben werden:** Chat-Rechte (sie läsen jeden privaten Chat des Mandanten), Schreibrechte, Verzeichnis- und Gruppenrechte und die mandantenweiten Lese-Rechte für Kanäle und Nachrichten. Posten ist per App-Recht bei Microsoft ohnehin nicht vorgesehen.

## Welche Werte JanuaPort braucht

Vorlagen: `microsoft-graph-teams` (1.x)

| Wert | Geheim? | Woher | Wohin |
|---|---|---|---|
| Mandanten-ID (Verzeichnis-ID) | nein | Übersicht der App-Registrierung | Zielwert der Integration (Token-Adresse) |
| Anwendungs-ID (Client-ID) | nein | Übersicht der App-Registrierung | Zielwert der Integration (Client-ID) und `webApplicationInfo.id` im Manifest |
| Team-ID (die `groupId` aus dem Link zum Team) | nein | Teams, Link zum Team abrufen | Zielwert der Integration (Ende der Basisadresse) |
| **Client Secret** | **ja** | App-Registrierung, einmal sichtbar | **nur** in den Vault, Name `microsoft-graph-teams` |

Die drei IDs sind Kennungen, keine Geheimnisse; ein Mensch nennt sie, und die Vorlage trägt dafür nur die Null-GUID `00000000-0000-0000-0000-000000000000` als Platzhalter, den die Aktivierung ablehnt. Eine KI legt die Integration mit `admin_create_integration` an (Vorlage `microsoft-graph-teams`, die vier Lese-Werkzeuge); verlangt die Anlage dafür eine Freigabe für Zieladressen, bittet sie den Menschen darum, oder dieser legt die Integration selbst an.

**Das Client Secret gibt ausschließlich ein Mensch ein**, über die Admin-GUI, die REST-Schnittstelle oder die Kommandozeile (`jnpt credential set --name microsoft-graph-teams`, Wert über die Standardeingabe). Die KI fragt nie danach, nimmt es nie an und schreibt es nirgends hin. Sie kann mit `admin_prepare_credential` nur die leere Stelle im Vault anlegen, damit die Integration darauf zeigen kann.

## Prüfen

1. `admin_check_connector` für die neue Integration. Stufe 4 ruft `list_channels` wirklich auf; sie belegt, dass die App in diesem Team lesen darf.
2. **Gegenprobe:** Dieselbe Vorlage mit der Team-ID eines zweiten Teams, in dem das Paket nicht installiert ist, muss HTTP 403 liefern.
3. Erst danach vergibt der Mensch die Lese-Berechtigung an ein Team (`admin_set_team_scopes`).

| Meldung | Meist die Ursache |
|---|---|
| HTTP 401 | Token-Bezug scheitert: Mandanten-ID oder Anwendungs-ID falsch, oder das Secret ist abgelaufen. |
| HTTP 403 | Die Anmeldung hat geklappt, aber das Paket ist in diesem Team nicht installiert oder die Zustimmung fehlt. Die Zustimmung eines Teams lässt sich bei Microsoft über die Berechtigungserteilungen des Teams ansehen (`permissionGrants`). |
| HTTP 404 | Team-ID oder Kanalkennung gibt es nicht. |
| HTTP 429 | Microsoft drosselt; JanuaPort wiederholt bewusst nicht. |

**Belegt ist:** `list_channels` und `list_channel_messages` mit einem Test-Team (HTTP 200) und die Gegenprobe auf ein zweites Team (403). `list_replies` und `get_message` sind nur gegen nachgebaute Antworten geprüft. Ob private und geteilte Kanäle in der Kanalliste erscheinen, ist nicht verifiziert.

## Grenzen und Datenschutz

**Was die Integration darf:** lesen, in einem Team, mit vier Werkzeugen. Je Aufruf höchstens 50 Einträge, kein Blättern: Bei einem lebhaften Kanal sind ältere Nachrichten nicht erreichbar. Microsoft sortiert Kanalnachrichten nach der letzten Änderung der ganzen Antwortkette und nennt keine Richtung.

**Was abfließt:** je Nachricht Kennung, Zeitstempel, Betreff, Wichtigkeit, der **Anzeigename** des Absenders (Person oder Anwendung), der Text (gekappt auf 4000 Zeichen, als HTML oder Text) und von Anhängen nur Name und Typ. Das ist ein Personenbezug, auch ohne Kennung und Mail-Adresse.

**Was nie abfließt:** Absender-Kennungen, Mandanten-ID, Mail-Felder, Erwähnungen, Reaktionen, eingebettete Bilder, Anhang-Inhalte, Links in die Nachricht. Das Recht erlaubt vieles davon; ausgeschlossen wird es in der Vorlage, weil Microsoft auf Nachrichten kein Feld-Auswahlverfahren anbietet.

- **Der Text ist Freitext.** Namen, Adressen, Preise oder Links, die Menschen schreiben, filtert die Vorlage nicht. Die Pseudonymisierung ist für diese Vorlage nicht vorbelegt; wer Namen im Text aus dem Modell halten will, deklariert sie für die eigene Integration.
- **Die Filter gelten nur auf dem Weg durch JanuaPort.** Hängt dasselbe Team zusätzlich direkt an einem KI-Client, gehen Erwähnungen, Reaktionen und Kennungen dort roh durch.
- **Bedingter Zugriff greift nicht.** Das Token entsteht mit dem Secret der App ohne angemeldeten Menschen; Regeln für Nutzer (zweiter Faktor, konformes Gerät) gelten hier nicht. Sinnvoll ist ein Blick in die Anmeldeprotokolle der App.
- **Das Secret läuft ab** (in Entra höchstens 24 Monate), danach liefert jeder Aufruf 401. Erneuert wird es an derselben App-Registrierung: ein neues Secret anlegen, ein Mensch ersetzt den Wert im Credential `microsoft-graph-teams` samt neuem Ablaufdatum, dann `admin_check_connector`, erst danach das alte Secret löschen.
- **Keine Änderungsverfolgung.** Die Integration liest nur auf Abruf; Microsoft bietet dafür Abonnements, die diese Vorlage nicht nutzt.

## Quellen

- https://learn.microsoft.com/en-us/microsoftteams/platform/graph-api/rsc/resource-specific-consent
- https://learn.microsoft.com/en-us/microsoftteams/platform/graph-api/rsc/declare-resource-specific-consent-requirements
- https://learn.microsoft.com/en-us/graph/api/channel-list?view=graph-rest-1.0
- https://learn.microsoft.com/en-us/graph/api/channel-list-messages?view=graph-rest-1.0
- https://learn.microsoft.com/en-us/graph/api/chatmessage-list-replies?view=graph-rest-1.0
- https://learn.microsoft.com/en-us/graph/api/chatmessage-get?view=graph-rest-1.0
- https://learn.microsoft.com/en-us/entra/identity-platform/v2-oauth2-client-creds-grant-flow

Geprüft am: 2026-12-01
