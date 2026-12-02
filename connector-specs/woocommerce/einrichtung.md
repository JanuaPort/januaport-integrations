# WooCommerce anbinden

Einrichtungsanleitung für die Vorlage `woocommerce`: Produkte mit Bestand und Preis, Varianten, Bestellungen, Kunden und den Verkaufsbericht eines WooCommerce-Shops über die REST API lesen, mit einem Schlüssel, der nur lesen darf, und einem eigenen Benutzer.

## Voraussetzungen auf der Gegenseite

- **WooCommerce mit REST API v3** auf WordPress und ein **Administrator des Shops**, der Benutzer und API-Schlüssel anlegen darf.
- **HTTPS ist Pflicht.** WooCommerce wertet die Anmeldung per Basic-Kopfzeile nur über HTTPS aus; über HTTP verlangt es eine OAuth-1.0a-Signatur je Anfrage, die JanuaPort nicht erzeugt. Steht ein Reverse Proxy vor WordPress, muss WordPress den Proxy-Hinweis auf HTTPS auswerten, sonst hält es die Anfrage für unverschlüsselt und lehnt sie mit 401 ab.
- **Lesbare Permalinks.** Unter der Struktur „Einfach" gibt es die Adresse `/wp-json/` nicht; die Hersteller-Doku nennt dafür lesbare Permalinks oder den Umweg über `rest_route`. Die Vorlage nutzt nur `/wp-json/`.
- **Die Adresse stimmt mit der Website-Adresse von WordPress überein** (mit oder ohne `www`). Bei einer Weiterleitung auf einen anderen Host verwirft der HTTP-Client die Anmeldung. Nicht live belegt.
- **Bei PHP-FPM oder CGI** muss die Authorization-Kopfzeile bei PHP ankommen; manche Webserver verwerfen sie (Symptom laut Hersteller: „Consumer key is missing" trotz HTTPS). Nicht live belegt.
- **Der Datenschutz ist geklärt.** Kunden und Bestellungen tragen Namen und Kennungen; bei Privatkunden sind sie personenbezogen. Der Betreiber ist Verantwortlicher, JanuaPort bewertet das nicht für ihn.
- **Eine laufende JanuaPort-Anlage** mit Admin-MCP, in der die Vorlage im Katalog steht (`admin_list_catalog`).

## Was angelegt wird

1. **Ein eigener WordPress-Benutzer nur für JanuaPort, mit der Rolle Shop-Manager.** Nicht ein Administrator und kein persönlicher Zugang: Der Schlüssel erbt die WordPress-Rechte seines Benutzers. Shop-Manager reicht für alle Werkzeuge, auch für Kunden und Bericht; ein Schlüssel eines Benutzers mit der Rolle Kunde bekommt überall 403. Das ist live belegt, die Hersteller-Doku nennt die Rolle nicht.
2. **Ein REST-API-Schlüssel mit der Berechtigung „Lesen"** für diesen Benutzer. WooCommerce zeigt Consumer Key und Consumer Secret nur einmal. Ein Lese-Schlüssel scheitert an jedem Schreibversuch (live belegt: 401), das ist die Grenze „nur lesen" auf der Gegenseite.
3. **Eine JanuaPort-Integration aus der Vorlage** mit den Werkzeugen:

   | Werkzeug | Zweck |
   |---|---|
   | `check` | Währung des Shops, Probe |
   | `search_products` | Produkte, Preis, Lager |
   | `list_product_variations` | Varianten eines Produkts |
   | `search_orders` | Bestellungen nach Status, Zeitraum, Kunden-ID |
   | `get_order` | eine Bestellung mit Positionen, Versand, Erstattungen |
   | `search_customers` | registrierte Kunden |
   | `get_sales_report` | Verkaufsbericht nach Zeitraum |

   Alle sind lesend. Jede Liste liefert höchstens 25 Datensätze und dazu `count`; bei 25 ruft die KI mit der nächsten Seite erneut auf.

**Nicht vergeben werden:** Schreibrechte, der Administrator als Benutzer, Webhooks.

## Welche Werte JanuaPort braucht

Vorlagen: `woocommerce` (1.x)

| Wert | Geheim? | Woher | Wohin |
|---|---|---|---|
| Shop-Adresse mit `/wp-json` am Ende | nein | der Betreiber | Basisadresse der Integration |
| **Consumer Key und Consumer Secret** | **ja** | API-Schlüssel im Shop, einmal sichtbar | **nur** in den Vault, Name `woocommerce` |

Der Wert im Vault ist **`base64("<Consumer Key>:<Consumer Secret>")`** in einer Zeile ohne Umbruch, denn die Vorlage setzt ihn unverändert hinter `Basic `. Ein Mensch erzeugt ihn und gibt ihn ein; die KI sieht Key und Secret nie. Die Anmeldung per Adressparameter (`consumer_key=…`) nutzt die Vorlage bewusst nicht, weil der Schlüssel dann in Server-Protokollen stünde.

Die Basisadresse trägt in der Vorlage den Platzhalter `shop.example.com`, den die Aktivierung ablehnt. Eine KI legt die Integration mit `admin_create_integration` an (Vorlage `woocommerce`, die Lesewerkzeuge, Basisadresse); verlangt die Anlage dafür eine Freigabe für Zieladressen, bittet sie den Menschen darum.

**Das Geheimnis gibt ausschließlich ein Mensch ein**, über die Admin-GUI, die REST-Schnittstelle oder die Kommandozeile (`jnpt credential set --name woocommerce`, Wert über die Standardeingabe). Die KI fragt nie danach und schreibt es nirgends hin. Sie kann mit `admin_prepare_credential` nur die leere Stelle im Vault anlegen.

## Prüfen

1. `admin_check_connector` für die neue Integration. Die vierte Stufe ruft `check` auf; sie belegt, dass HTTPS, Permalinks und Anmeldung stimmen.
2. **Gegenprobe:** Ein Schreibversuch mit dem Schlüssel (etwa das Anlegen eines Produkts, direkt gegen den Shop) muss 401 liefern; ein falsches Secret ebenfalls.
3. `search_orders` und `get_order` liefern 200; in der Antwort steht von der Person nur `customer_id`, keine Adresse, keine E-Mail, kein Telefon.
4. Erst danach vergibt der Mensch die Lese-Berechtigung (`admin_set_team_scopes`).

| Meldung | Meist die Ursache |
|---|---|
| HTTP 401 | Schlüssel oder Secret falsch oder widerrufen; Wert nicht als Base64 in einer Zeile; Aufruf über HTTP; Authorization-Kopfzeile erreicht PHP nicht. |
| HTTP 403 | Dem Benutzer des Schlüssels fehlen die Rechte (Rolle Shop-Manager nötig). |
| HTTP 404 | Keine lesbaren Permalinks, WooCommerce nicht aktiv, oder `/wp-json` fehlt in der Basisadresse. |
| HTTP 400 | WooCommerce lehnt einen Parameter ab, etwa ein Datum nicht im Format `YYYY-MM-DD`. |

## Grenzen und Datenschutz

- **Nur lesen.** Kein Schreiben, keine Adressen, keine Webhooks, keine Freitextsuche über Bestellungen.
- **WooCommerce kennt keine Rechte auf Feldebene.** Der Schlüssel darf technisch alles lesen, was sein Benutzer lesen darf. Die Minimierung leistet die Vorlage: Eine feste Feldliste verlangt nur die Felder der Werkzeuge, die Projektion schneidet ein zweites Mal zu.
- **Personenbezug:** Bestellungen nennen vom Besteller nur `customer_id` (Gast: 0). Nie in einer Antwort stehen Rechnungs- und Lieferadresse, Telefon, IP-Adresse, Browser-Kennung, Kundennotiz, `meta_data` und der Grund einer Erstattung. `search_customers` liefert Name, E-Mail und Firma, aber keine Adresse, kein Telefon, keinen Benutzernamen. Suchtext, E-Mail und Kunden-ID stehen in `redact_params` und erscheinen im Audit nur redigiert. Die Pseudonymisierung ist nicht vorbelegt; der Betreiber entscheidet. Die Filter gelten nur auf dem Weg durch JanuaPort.
- **Zeit und Zahlen:** `from` und `to` gelten in der Zeitzone des Shops; Preise und Summen kommen als Zeichenketten. Der Verkaufsbericht stammt aus dem Zwischenspeicher von WooCommerce und kann eine frische Bestellung noch nicht zeigen; maßgeblich ist `search_orders`.
- **Gäste:** `search_customers` findet nur registrierte Kunden.
- **Das Schlüsselpaar hat keine Höchstlaufzeit,** die die Hersteller-Doku nennt. **Erneuern** heißt: Im Shop beim API-Schlüssel des JanuaPort-Benutzers einen neuen Schlüssel anlegen und den alten widerrufen (danach liefert er 401). Ein Mensch ersetzt dann das Credential `woocommerce` durch den neuen Base64-Wert (Admin-GUI unter Credentials, REST oder `jnpt credential set --name woocommerce`), danach `admin_check_connector`.
- **Drosselung:** Die REST API nennt keine festen Grenzen; JanuaPort bremst sich selbst auf etwa fünf Aufrufe je Sekunde.
- **Die Summe der Treffer** (Kopfzeile `X-WP-Total`) erreicht die KI nicht; sie sieht `count` je Seite.

## Quellen

- https://woocommerce.github.io/woocommerce-rest-api-docs/
- https://woocommerce.com/document/woocommerce-rest-api/
- https://developer.wordpress.org/rest-api/using-the-rest-api/global-parameters/
- https://developer.wordpress.org/rest-api/key-concepts/

Geprüft am: 2026-12-02
