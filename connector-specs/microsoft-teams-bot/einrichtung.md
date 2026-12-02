# Microsoft Teams als Bot beschreiben

Einrichtung der Vorlage `microsoft-teams-bot`: Ein Bot der Firma postet Text in einen Teams-Kanal und antwortet im Thread, das Lesen bleibt bei `microsoft-graph-teams`.

## Voraussetzungen auf der Gegenseite

- Ein Microsoft-365-Mandant mit Teams und ein Team, in dem der Bot schreiben soll.
- Eine Person mit dem Recht, Apps im Organisationskatalog zu aktualisieren und im Team zu installieren
  (Teams-Administration oder Team-Besitz, je nach Richtlinie des Mandanten für eigene Apps).
- Zugang zum Teams Developer Portal. Im Live-Spike genügte der Mandant, ein Azure-Abonnement war nicht nötig.
- Das App-Paket der Lese-Vorlage ist im Team installiert (Lesen per ressourcenspezifischer Zustimmung).
  Der Bot kommt in dasselbe Paket, damit es ein Paket und eine Installation je Team bleibt.
- Der Betrieb ist mit den Beteiligten abgestimmt: Die Beiträge erscheinen für alle Teammitglieder sichtbar
  unter dem Namen der App. Ob Mitbestimmung oder Information nötig ist, entscheidet der Betreiber.

## Was angelegt wird

1. **Der Bot** im Teams Developer Portal (Werkzeug „Bot management“). Er erhält eine Bot-ID; sie ist die
   `client_id` der Vorlage. Der Bot gehört zum Mandanten und ist keine öffentliche App. Die Endpunkt-Adresse
   (messaging endpoint) des Bots bleibt **leer**: Mit `ChannelMessage.Read.Group` im Paket schickte Teams sonst
   jeden Kanalbeitrag an diese Adresse, an JanuaPort und am Audit vorbei.
2. **Genau ein Client Secret** für den Bot. Das Ablaufdatum wird notiert, denn JanuaPort meldet den Ablauf
   nur für Zugangsdaten mit gesetztem Ablauf. Test-Secrets, die beim Einrichten entstehen, werden gelöscht.
   Das Secret gilt außerhalb des Gateways: Wer es hat, kann als Bot schreiben, ohne dass JanuaPort es sieht.
3. **Der Bot im App-Paket** der Lese-Vorlage: Im Manifest steht der Abschnitt `bots` mit der Bot-ID, dem
   Bereich `team` und `isNotificationOnly: true`; dazu `supportsChannelFeatures: "tier1"`. Die Paketfassung
   wird angehoben, die App im Organisationskatalog aktualisiert und anschließend die Installation im Team.
   Das Feld `supportsChannelFeatures` war im Live-Spike nötig, damit der Katalog die neue Fassung annahm; die
   Manifest-Referenz nennt es beim Stand der Prüfung nicht.
4. **Rechte, so klein wie möglich:** Der Bot braucht kein Microsoft-Graph-Recht und keinen Admin-Consent. Die
   Schreibmöglichkeit entsteht allein dadurch, dass das Paket mit dem Bot in diesem einen Team installiert
   ist. Die ressourcenspezifischen Leserechte des Pakets (`ChannelSettings.Read.Group`,
   `ChannelMessage.Read.Group`) bleiben unverändert. Mandantenweite Rechte wären gröber: Sie reichten in jedes
   Team, und die Grenze läge allein bei JanuaPort. Mit der Installation im Team liegt eine zweite Grenze
   bei Microsoft.

Ein Skript für diese Schritte liegt im Repository unter `examples/microsoft-teams-bot/`.

## Welche Werte JanuaPort braucht

Vorlagen: `microsoft-teams-bot` (1.x)

| Wert | Wohin | Geheimnis |
|---|---|---|
| Mandanten-ID | `token_url` der Vorlage (`login.microsoftonline.com/<Mandant>/oauth2/v2.0/token`) | nein |
| Bot-ID | `client_id` der Vorlage | nein |
| Client Secret des Bots | Credential `microsoft-teams-bot` im Vault | **ja** |
| Kanal-ID der Form `19:…@thread.tacv2` | Parameter `channel_id` je Aufruf, aus `list_channels` der Lese-Vorlage | nein |
| Beitrags-ID des Thread-Anfangs | Parameter `message_id` von `reply_to_message` | nein |

- In der Vorlage stehen Mandanten-ID und Bot-ID als Null-GUID `00000000-0000-0000-0000-000000000000`. Die
  Aktivierung lehnt diesen Platzhalter ab. Den Host (`smba.trafficmanager.net/teams`) und den Scope
  (`https://api.botframework.com/.default`) setzt die Vorlage fest.
- Ein Mensch trägt das Secret ein (Oberfläche, REST oder Kommandozeile); ein KI-Zugang tut das nie. Über den
  Admin-MCP lässt sich der Platz dafür vorbereiten (`admin_prepare_credential`). Die Vorlage legt
  `admin_create_integration` an; Mandanten-ID und Bot-ID setzt ein Mensch, oder der Admin-MCP, wenn ein Mensch
  den Schalter `target_address` gesetzt hat.
- Rechte je Token sind werkzeuggenau: `microsoft-teams-bot:post_message` und
  `microsoft-teams-bot:reply_to_message`. Ein Recht auf die ganze Integration genügt nicht. Das Token, das
  schreiben darf, bekommt zum Prüfen zusätzlich Leserechte der Lese-Vorlage.
- Jedes Schreibwerkzeug ist auf 20 Aufrufe je UTC-Tag begrenzt. Der Zähler liegt im Speicher des Dienstes und
  beginnt nach einem Neustart bei null.

## Prüfen

1. **Erster Probeaufruf:** `post_message` in einen Test-Kanal mit einem Text, der „PROBE“ enthält. Es gibt keinen
   Trockenlauf; der Probeaufruf ist ein echter Beitrag. Erwartet: ein Ergebnis mit `message_id`.
2. `reply_to_message` mit dieser `message_id`. Die Antwort erscheint **im Thread**, nicht als neuer Beitrag.
   Über die Lese-Vorlage zeigt `list_replies` den Absender als Anwendung (`from.application`).
3. **Gegenprobe:** ein Post in einen Kanal eines Teams ohne das Paket muss scheitern.

Typische Fehler:

- **401:** Das Secret ist falsch oder abgelaufen, oder Mandanten-ID und Bot-ID passen nicht zusammen.
- **403:** Der Bot ist im Team nicht installiert, die Paketfassung mit dem Bot ist dort noch nicht
  aktualisiert, oder die Gegenprobe wirkt wie gewollt. Direkt nach dem Aktualisieren des Pakets kann der Dienst
  einige Minuten mit 401, 403 oder 404 antworten; dann abwarten und erneut prüfen.
- **404:** Die Kanal-ID stimmt nicht, oder `message_id` ist keine Wurzel-ID eines Threads. In privaten oder
  geteilten Kanälen kann es zusätzlich daran liegen, dass der Bot dort nicht hinzugefügt wurde.
- **Zeitüberschreitung oder unklarer Fehler:** Ein POST ist nicht idempotent. Zuerst mit `list_channel_messages`
  und `list_replies` der Lese-Vorlage prüfen, ob der Beitrag schon steht, und nur bei Fehlen wiederholen.

Das Audit führt jeden Aufruf mit Werkzeug, Kanal und Text (`admin_query_audit_log`).

## Grenzen und Datenschutz

- **Nur Text.** Keine Karten, Erwähnungen, Anhänge, kein Bearbeiten oder Löschen, keine Chats.
- **Der Text steht im Audit unverändert.** Er ist der einzige Beleg dafür, was der Bot im Namen der Firma
  geschrieben hat. Wer das nicht will, schreibt keine personenbezogenen Angaben in die Texte.
- **Die Grenze ist die Installation, nicht die Vorlage.** Der Bot erreicht nur Teams mit dem Paket. Wohin eine
  KI schreiben darf, entscheiden Installation und das werkzeuggenaue Recht je Token.
- **Schleifen vermeiden:** Beiträge mit `from.application` gleich dem Bot sind eigene; die Werkzeugtexte raten,
  nur Beiträge anderer Absender zu beantworten. Der Tagesdeckel begrenzt eine Schleife zusätzlich.
- **Keine Endpunkt-Adresse am Bot.** Sie bleibt leer. Eine gesetzte Adresse bekäme jeden Kanalbeitrag des
  Teams zugestellt, außerhalb von JanuaPort und ohne Audit.
- **Das Secret läuft ab** (das Developer Portal vergibt höchstens 24 Monate), danach scheitert schon der Token-Bezug mit 401. Erneuert wird es am Bot selbst im Teams Developer Portal, in der Bot-Verwaltung bei den Client Secrets dieses Bots: Dort entsteht das neue Secret, und nur dort lässt sich das alte löschen. Ein Mensch ersetzt den Wert im Credential `microsoft-teams-bot` samt neuem Ablaufdatum, dann `admin_check_connector`; erst danach das alte Secret löschen.
- **Notaus:** das Recht am Token entziehen; dauerhaft das Secret im Developer Portal löschen oder das Paket im
  Team deinstallieren.
- **Dienst-Adresse:** Die Vorlage nutzt den globalen Host `smba.trafficmanager.net/teams`. Für nationale Clouds
  nennt Microsoft eigene Hosts; dann ist die `base_url` anzupassen.
- **Thread-Pfad:** Die Vorlage antwortet über `…/conversations/<Kanal>;messageid=<Beitrag>/activities`; diese Form
  landete im Live-Spike im Thread. Für neue Integrationen beschreibt Microsoft inzwischen den Pfad
  `…/replyChains/<Beitrag>` (Vorschau); er ist hier nicht geprüft.

## Quellen

- Bot Connector REST API: https://learn.microsoft.com/en-us/azure/bot-service/rest-api/bot-framework-rest-connector-api-reference?view=azure-bot-service-4.0
- Authentifizierung am Bot Connector: https://learn.microsoft.com/en-us/azure/bot-service/rest-api/bot-framework-rest-connector-authentication?view=azure-bot-service-4.0
- Proaktive Nachrichten in Teams: https://learn.microsoft.com/en-us/microsoftteams/platform/bots/how-to/conversations/send-proactive-messages
- Threads in Kanälen: https://learn.microsoft.com/en-us/microsoftteams/platform/bots/how-to/conversations/agent-chat-threads
- Ressourcenspezifische Zustimmung: https://learn.microsoft.com/en-us/microsoftteams/platform/graph-api/rsc/resource-specific-consent
- App-Manifest, Bereich `bots`: https://learn.microsoft.com/en-us/microsoft-365/extensibility/schema/root-bots
- Developer Portal (Bot management): https://learn.microsoft.com/en-us/microsoftteams/platform/concepts/build-and-test/manage-your-apps-in-developer-portal

Geprüft am: 2026-12-01
