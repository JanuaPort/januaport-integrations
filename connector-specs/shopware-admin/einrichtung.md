# Shopware 6 anbinden

Einrichtungsanleitung für die Vorlage `shopware-admin`: Produkte mit Bestand und Preis, Bestellungen, Bestellpositionen, Lieferungen und Kunden eines Shopware-6-Shops über die Admin API lesen, mit einer Integration, deren Rolle nur Leserechte trägt.

## Voraussetzungen auf der Gegenseite

- **Shopware 6 mit erreichbarer Admin API über HTTPS.** Die Vorlage ist gegen die Version 6.7 geschrieben und belegt. Der Token-Aufruf trägt das Secret; JanuaPort lehnt eine Token-Adresse ohne `https` ab. Ein interner Shop mit eigener Zertifizierungsstelle braucht deren Wurzelzertifikat im JanuaPort-Container.
- **Ein Administrator des Shops**, der Rollen und Integrationen anlegen darf. Die Rolle ist das einzige Recht, das zählt.
- **Der Datenschutz ist geklärt.** Kunden tragen Name, E-Mail und Firma; bei Privatkunden sind sie personenbezogen. Der Betreiber ist Verantwortlicher, JanuaPort bewertet das nicht für ihn.
- **Eine laufende JanuaPort-Anlage** mit Admin-MCP, in der die Vorlage im Katalog steht (`admin_list_catalog`).

## Was angelegt wird

Es entstehen drei Dinge im Shop und eine Integration in JanuaPort.

1. **Eine eigene Rolle nur mit Leserechten.** Sie bekommt ausschließlich `:read` auf diese Entitäten, jede mit dem Werkzeug, das sie braucht:

   | Entität | Wofür | Werkzeug |
   |---|---|---|
   | `product` | Produkte, Bestand, Preis | `search_products` |
   | `order` | Bestellungen | `search_orders` |
   | `order_customer` | Filter nach Kundennummer (die Nummer selbst kommt auch ohne) | `search_orders` |
   | `order_line_item` | Positionen einer Bestellung | `list_order_line_items` |
   | `order_delivery` | Lieferungen | `list_deliveries` |
   | `state_machine_state` | Status von Bestellung und Lieferung | `search_orders`, `list_deliveries` |
   | `currency` | Währung an Preisen und Bestellungen | `search_products`, `search_orders` |
   | `shipping_method` | Versandart der Lieferung | `list_deliveries` |
   | `customer` | Kunden | `search_customers` |

   Kein Schreiben, Anlegen oder Löschen. Wer die Kundensuche nicht freigeben will, lässt `customer` weg: Dieses Werkzeug antwortet dann mit 403, die übrigen laufen weiter. Das Werkzeug `check` (Version des Shops) braucht kein Recht.
2. **Eine Integration ohne Administrator-Schalter, mit dieser Rolle.** Mit dem Schalter hätte sie alle Rechte, und die Rolle wäre wirkungslos. Die Hersteller-Doku zeigt die Integration mit dem Schalter; ohne ihn gilt allein die Rolle, das ist im Live-Lauf belegt (ein Schreibversuch endete mit 403).
3. **Zugangs-ID und Sicherheitsschlüssel** der Integration. Die Zugangs-ID ist eine Kennung, der Sicherheitsschlüssel ist das Geheimnis; der Shop zeigt ihn nur einmal.
4. **Eine JanuaPort-Integration aus der Vorlage** mit den fünf Lesewerkzeugen `search_products`, `search_orders`, `list_order_line_items`, `list_deliveries` und `search_customers` (dazu `check`). Alle sind lesend, jede Liste liefert höchstens 25 Datensätze je Seite.

**Nicht vergeben werden:** Schreibrechte, der Administrator-Schalter, Rechte auf Adressen oder Dokumente.

## Welche Werte JanuaPort braucht

Vorlagen: `shopware-admin` (1.x)

| Wert | Geheim? | Woher | Wohin |
|---|---|---|---|
| Shop-Adresse (`https://…`) | nein | der Betreiber | Basisadresse der Integration |
| Token-Adresse | nein | dieselbe Shop-Adresse, Pfad `/api/oauth/token` | Token-Adresse der Integration |
| Zugangs-ID der Integration | nein | Integration im Shop, beginnt mit `SWIA` | Client-ID der Integration |
| **Sicherheitsschlüssel** | **ja** | Integration im Shop, einmal sichtbar | **nur** in den Vault, Name `shopware-admin` |

Basisadresse und Token-Adresse tragen immer denselben Host; wer nur eine ändert, schickt das Secret an den falschen Server. Die Vorlage trägt Platzhalter (`shop.example.com`, Null-GUID `00000000-0000-0000-0000-000000000000`), die die Aktivierung ablehnt. Eine KI legt die Integration mit `admin_create_integration` an (Vorlage `shopware-admin`, die Lesewerkzeuge, Basisadresse, Token-Adresse, Client-ID); verlangt die Anlage dafür eine Freigabe für Zieladressen, bittet sie den Menschen darum.

Der Bereich (`scope`) in der Vorlage lautet `write`. Das ist ein Formalwert: Shopware kennt drei Bereiche und lehnt jeden anderen mit 400 ab; für eine Integration ist er wirkungslos, die Rechte kommen allein aus der Rolle.

**Den Sicherheitsschlüssel gibt ausschließlich ein Mensch ein**, über die Admin-GUI, die REST-Schnittstelle oder die Kommandozeile (`jnpt credential set --name shopware-admin`, Wert über die Standardeingabe). Die KI fragt nie danach und schreibt ihn nirgends hin. Sie kann mit `admin_prepare_credential` nur die leere Stelle im Vault anlegen.

## Prüfen

1. `admin_check_connector` für die neue Integration. Die vierte Stufe ruft `check` auf; sie belegt, dass der Token-Bezug klappt und die Admin API antwortet.
2. **Gegenprobe:** Ein Schreibversuch mit dem Token der Integration (etwa ein PATCH auf ein Produkt, direkt gegen den Shop) muss 403 liefern. Bekommt er 200, hat die Integration den Administrator-Schalter.
3. Jedes Werkzeug einmal ohne und einmal mit Filter aufrufen; ein 403 an einem Werkzeug benennt die Entität, deren Leserecht fehlt.
4. Erst danach vergibt der Mensch die Lese-Berechtigung (`admin_set_team_scopes`).

| Meldung | Meist die Ursache |
|---|---|
| HTTP 400 am Token | Zugangs-ID ungültig, oder in der Spec steht ein anderer Bereich als `write`. |
| HTTP 401 | Zugangs-ID oder Sicherheitsschlüssel falsch, oder die Integration wurde gelöscht. |
| HTTP 403 | Der Rolle fehlt das Leserecht für diese Entität. |
| HTTP 400 an einem Werkzeug | Shopware lehnt ein Kriterium ab, etwa eine ungültige Bestell-ID. |
| Zeitüberschreitung | Shop nicht erreichbar oder Basisadresse falsch. |

## Grenzen und Datenschutz

- **Nur lesen.** Kein Schreiben, keine Rechnungs-PDFs, keine Zahlungen, keine Storefront-Schnittstelle, keine Datumsbereiche.
- **Felder sind fest.** Welche Felder der Shop schickt, legt die Vorlage fest; was die KI davon sieht, legt die Projektion ein zweites Mal fest.
- **Personenbezug:** `search_orders` zeigt vom Besteller nur die Kundennummer, `list_deliveries` nie die Lieferadresse. `search_customers` liefert Name, E-Mail und Firma, aber keine Adresse, keinen Geburtstag, kein Telefon. Suchtext und Kundennummer stehen in `redact_params` und erscheinen im Audit nur redigiert. Die Pseudonymisierung ist nicht vorbelegt; der Betreiber entscheidet, welche Kundenfelder er pseudonymisiert. Die Filter gelten nur auf dem Weg durch JanuaPort: Hängt derselbe Shop zusätzlich direkt an einem KI-Client, gehen die Kundendaten dort roh durch.
- **Der Token läuft kurz** (im Live-Lauf zehn Minuten); JanuaPort holt rechtzeitig einen neuen.
- **Der Sicherheitsschlüssel hat keine Höchstlaufzeit,** die die Hersteller-Doku nennt. **Erneuern** heißt: In der Integration im Shop einen neuen Schlüssel erzeugen; laut Hilfeseite entstehen dabei **Zugangs-ID und Sicherheitsschlüssel neu**. Ein Mensch ersetzt dann das Credential `shopware-admin` durch den neuen Wert (Admin-GUI unter Credentials, REST oder `jnpt credential set --name shopware-admin`); die neue Zugangs-ID setzt die KI mit `admin_upgrade_connector` als `client_id` (Freigabe für Zieladressen). Danach `admin_check_connector`.
- **Drosselung:** Die Admin API nennt keine festen Grenzen; JanuaPort bremst sich selbst auf etwa fünf Aufrufe je Sekunde.
- **Sprache:** Texte kommen in der Systemsprache des Shops; für eine andere gehört die Sprach-ID des Shops als Kopfzeile in die Spec, die ein Mensch pflegt.
- **Nicht in der Hersteller-Doku belegt:** die Schreibweise der Abfragen als GET mit `filter[…]`, `includes[…]` und `associations[…]` (die Doku beschreibt nur die POST-Suche), und dass die Antwort ohne `Accept: application/json` im JSON:API-Format kommt. Beides stützt sich auf den Quelltext und den Live-Lauf gegen Shopware 6.7.

## Quellen

- https://docs.shopware.com/en/shopware-6-en/settings/system/integrationen
- https://docs.shopware.com/en/shopware-6-en/settings/system/user
- https://developer.shopware.com/docs/guides/development/integrations-api/
- https://developer.shopware.com/docs/guides/integrations-api/general-concepts/request-headers.html

Geprüft am: 2026-12-02
