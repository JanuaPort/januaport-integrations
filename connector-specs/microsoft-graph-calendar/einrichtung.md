# Microsoft-365-Kalender anbinden

Einrichtungsanleitung für die Vorlage `microsoft-graph-calendar`: Termine eines einzigen Kalenders lesen, ohne Teilnehmer, Termintext und Einwahl-Links, mit der engsten Berechtigung, die Exchange dafür vorsieht.

## Voraussetzungen auf der Gegenseite

- **Ein Entra-Zugang, der App-Registrierungen anlegen darf**, und ein **Exchange-Online-Administrator**, der Berechtigungsbereiche und Rollenzuweisungen anlegen darf (PowerShell). Die Berechtigung entsteht allein in Exchange; ohne diesen Zugang gibt es keinen Zugriff.
- **Die Wahl des einen Kalenders.** Empfohlen sind Ressourcen- und Sammelkalender: ein Besprechungsraum, ein Fahrzeug, ein Team- oder Abwesenheitskalender. Dort stehen Buchungen, keine Arbeitszeiten einer Person.
- **Die Mitbestimmung ist geklärt**, falls es der Kalender einer Person sein soll. Er zeigt, wann sie wo ist und woran sie arbeitet; ein automatisierter Zugriff darauf ist in Deutschland typischerweise mitbestimmungspflichtig. Der Betreiber ist Verantwortlicher, JanuaPort bewertet das nicht für ihn.
- **Eine laufende JanuaPort-Anlage** mit Admin-MCP, in der die Vorlage im Katalog steht (`admin_list_catalog`).

## Was angelegt wird

Es entstehen vier Dinge, alle auf genau einen Kalender begrenzt.

1. **Eine eigene App-Registrierung in Entra, nur für den Kalender.** Kontotyp: nur dieses Verzeichnis; keine Weiterleitungs-URI, denn es meldet sich kein Mensch an. Eigene App, damit ein Geheimnis nie Postfach und Kalender zugleich öffnet. **Sie bekommt keine Graph-Berechtigung und keine Administratorzustimmung**, auch nicht `Calendars.Read` und nicht `Calendars.ReadBasic.All`.
2. **Ein Client Secret** mit notiertem Ablaufdatum. JanuaPort holt damit ein Token ohne angemeldeten Menschen.
3. **Eine Exchange-Rolle auf genau ein Postfach (RBAC for Applications).** Das ist die einzige Berechtigung der App:
   - Ein Dienstprinzipal-Zeiger auf die App (Werte aus den Unternehmensanwendungen, nicht aus den App-Registrierungen). Vorher ist einmal je Mandant die Organisationsanpassung freizuschalten, sonst lehnt Exchange eigene Bereiche ab.
   - Ein Berechtigungsbereich mit dem Filter auf die Hauptadresse dieses einen Postfachs.
   - Die Rolle `Application Calendars.Read`, zugewiesen mit genau diesem Bereich; nie die Schreibvariante.
   - Eine Gegenprobe mit `Test-ServicePrincipalAuthorization`: wahr für das Postfach, falsch für jedes andere.

   **Warum nicht in Entra?** Eine Kalender-Berechtigung dort gilt für alle Kalender des Mandanten. Entra- und Exchange-Rechte addieren sich: Ein zusätzlich zugestimmtes `Calendars.Read` macht die Grenze wirkungslos. Keine Application Access Policy daneben; zwei Begrenzungswege für dieselbe App sind ein Fehler.
4. **Eine JanuaPort-Integration aus der Vorlage**, mit dem Kalender-Postfach am Ende der Basisadresse. Sie hat drei Lesewerkzeuge (`get_calendar`, `list_events`, `get_event`) und kein Schreibwerkzeug. Das Postfach steht fest in der Adresse und ist kein Parameter: Auch JanuaPort selbst spricht nur diesen einen Kalender an, als zweite Grenze neben Exchange. Für einen zweiten Kalender entsteht eine zweite Integration mit eigener App, eigenem Secret und eigenem Bereich.

**Nicht vergeben werden:** Schreibrechte, mandantenweite Kalenderrechte, die Abfrage von Frei/Gebucht beliebiger Personen und Unterkalender.

## Welche Werte JanuaPort braucht

Vorlagen: `microsoft-graph-calendar` (1.x)

| Wert | Geheim? | Woher | Wohin |
|---|---|---|---|
| Mandanten-ID (Verzeichnis-ID) | nein | Übersicht der App-Registrierung | Zielwert der Integration (Token-Adresse) |
| Anwendungs-ID (Client-ID) | nein | Übersicht der App-Registrierung | Zielwert der Integration (Client-ID) und Exchange-Dienstprinzipal |
| Postfachadresse des Kalenders | nein | der Betreiber | Ende der Basisadresse der Integration |
| **Client Secret** | **ja** | App-Registrierung, einmal sichtbar | **nur** in den Vault, Name `microsoft-graph-calendar` |

Die IDs sind Kennungen, keine Geheimnisse; die Vorlage trägt dafür nur die Null-GUID `00000000-0000-0000-0000-000000000000` als Platzhalter, den die Aktivierung ablehnt. Eine KI legt die Integration mit `admin_create_integration` an (Vorlage `microsoft-graph-calendar`, die drei Lese-Werkzeuge). Für die Postfachadresse bietet die Vorlage kein Instanzfeld, denn die Basisadresse gilt als fest vorgegeben: Ein Mensch trägt das Postfach in die Spec-Datei ein und lädt sie über die Kommandozeile. Die Prüfung der Platzhalter erkennt die Beispieladresse am Ende der Basisadresse nicht: Steht sie noch dort, endet die Probe mit 404 oder 403.

**Das Client Secret gibt ausschließlich ein Mensch ein**, über die Admin-GUI, die REST-Schnittstelle oder die Kommandozeile (`jnpt credential set --name microsoft-graph-calendar`, Wert über die Standardeingabe). Die KI fragt nie danach und schreibt es nirgends hin. Sie kann mit `admin_prepare_credential` nur die leere Stelle im Vault anlegen.

## Prüfen

1. `admin_check_connector` für die neue Integration. Die vierte Stufe ruft `get_calendar` wirklich auf; sie belegt, dass Exchange dieses Postfach für die App freigibt.
2. **Gegenprobe:** Eine Kopie der Integration mit einem fremden, existierenden Postfach muss HTTP 403 liefern.
3. `list_events` mit einem Zeitfenster und `get_event` liefern 200, und in der Antwort steht kein Termintext, kein Teilnehmer, kein Einwahl-Link.
4. Erst danach vergibt der Mensch die Lese-Berechtigung (`admin_set_team_scopes`).

Änderungen an App-Rechten greifen laut Microsoft nach 30 Minuten bis 2 Stunden; `Test-ServicePrincipalAuthorization` umgeht diesen Zwischenspeicher, der echte Aufruf nicht. Ein 403 direkt nach der Einrichtung ist kein Beweis.

| Meldung | Meist die Ursache |
|---|---|
| HTTP 401 | Token-Bezug scheitert: Mandanten-ID oder Anwendungs-ID falsch, oder das Secret ist abgelaufen. |
| HTTP 403 | Die Anmeldung hat geklappt; Exchange gibt das Postfach (noch) nicht frei: Rolle fehlt, gilt einem anderen Postfach, oder die Änderung wirkt noch nicht. |
| HTTP 404 | Das Postfach in der Basisadresse gibt es nicht, oder dort steht noch die Beispieladresse. |
| HTTP 400 bei `list_events` | Beginn und Ende fehlen oder sind kein gültiger Zeitpunkt nach ISO 8601. |
| HTTP 429 | Microsoft drosselt; JanuaPort wiederholt bewusst nicht. |

## Grenzen und Datenschutz

- **Das Recht ist gröber als die Werkzeuge.** Die Rolle `Application Calendars.Read` erlaubt auch Termintext, Teilnehmer, Organisator, Einwahl-Links und den genauen Ort; Microsoft kennt dafür kein Recht „nur Zeiten und Betreff" auf ein einzelnes Postfach. Ausgeschlossen wird das in der Vorlage: Keine Anfrage fordert diese Felder an, jede Antwort ist eine feste Auswahl. Wer die App in Exchange ansieht, sieht ein gröberes Recht, als JanuaPort nutzt.
- **Das feinere Recht ließe sich nicht eingrenzen.** `Calendars.ReadBasic.All` lässt den Termintext schon vom Recht her weg, gilt aber für alle Kalender des Mandanten und ist in RBAC for Applications nicht verfügbar. Ein gröberes Recht auf einen Kalender ist die bessere Wahl als ein feineres auf alle.
- **Private Termine** (`sensitivity: private`) kommen mit Betreff und Ort als `(private)`; Zeit und Status bleiben echt, der Slot ist belegt. Nur `private` wird maskiert: `personal` und `confidential` kommen mit Betreff durch.
- **Zeitzonen:** Die Antwort kommt in deutscher Zeit. Das abgefragte Fenster richtet sich dagegen nach dem Versatz im Wert (`+02:00` oder `Z`); ein Wert ohne Versatz gilt als UTC und verschiebt das Fenster.
- **Die Filter gelten nur auf dem Weg durch JanuaPort.** Hängt derselbe Kalender zusätzlich direkt an einem KI-Client, gehen Termintext, Teilnehmer und Einwahl-Links dort roh durch.
- **Bedingter Zugriff greift nicht.** Das Token entsteht mit dem Secret der App ohne angemeldeten Menschen. Sinnvoll ist ein Blick in die Anmeldeprotokolle der App.
- **Das Secret läuft ab** (in Entra höchstens 24 Monate), danach liefert jeder Aufruf 401. Erneuert wird es an derselben App-Registrierung: ein neues Secret anlegen, ein Mensch ersetzt den Wert im Credential `microsoft-graph-calendar` samt neuem Ablaufdatum, dann `admin_check_connector`, erst danach das alte Secret löschen.
- **Blättern ist Handarbeit** (`top` und `skip`); die Antwort sagt nur, dass es mehr gibt. Betreff und Ort sind Freitext, die Pseudonymisierung ist nicht vorbelegt.

## Quellen

- https://learn.microsoft.com/en-us/exchange/permissions-exo/application-rbac
- https://learn.microsoft.com/en-us/graph/api/calendar-get?view=graph-rest-1.0
- https://learn.microsoft.com/en-us/graph/api/calendar-list-calendarview?view=graph-rest-1.0
- https://learn.microsoft.com/en-us/graph/api/event-get?view=graph-rest-1.0
- https://learn.microsoft.com/en-us/entra/identity-platform/v2-oauth2-client-creds-grant-flow

Geprüft am: 2026-12-01
