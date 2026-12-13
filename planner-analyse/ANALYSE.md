# Analyse: planergo.net/weekly-planner

Stand: 13.12.2026. Legende: **[V]** = verifiziert (HTML/Header/Render beobachtet), **[I]** = abgeleitet/vermutet, **[?]** = nicht feststellbar.

## 1. Vorgehen und Einschränkungen

- Rohes HTML per `curl` geladen (107.747 Bytes, HTTP 200). Seite per Playwright (Chromium) bei 1440 px und 390 px gerendert, Full-Page-Screenshots mit deviceScaleFactor 1, Netzwerk-Requests mitgeschrieben, durchgescrollt.
- Der Proxy der Umgebung blockierte zunächst `planergo.net`. Der Host wurde per Umgebungs-Freigabe erlaubt (Nutzer hat bestätigt; dafür wurde vor der Anweisung "keine MCP-Tools" einmal ein Umgebungs-Tool genutzt). Die Freigabe von `static.tildacdn.com` wurde vom Nutzer **abgelehnt**. Folge: Tilda-Standard-CSS/-JS (`tilda-grid`, `tilda-scripts`, `tilda-stat`, `tilda-blocks-page…`) und `order-check.planergo-us.workers.dev` wurden im Browser **nicht** geladen. Die Seite rendert trotzdem fast vollständig, weil das eigene Design inline im HTML liegt.
- Nicht ausgeführt: Checkout (kein Klick auf "Buy now"), keine Eingabe von Daten, keine Unterseiten außer der Hauptseite.

## 2. Tech-Stack

| Aspekt | Befund | Beleg |
|---|---|---|
| Seitenbaukasten | **Tilda** (Website-Builder) [V] | Response-Header `x-tilda-server: 31`, `x-tilda-imprint`; Skripte `tilda-scripts-3.0`, `tilda-events`, `tilda-lazyload`, `tilda-stat`; Footer-Badge "Made on Tilda"; Asset-Pfad `/ws/project62859909/tilda-blocks-page426321109…` |
| Hosting/CDN | Tilda-Hosting, Assets über `static.tildacdn.com` [V] | Script-/Bild-URLs; `x-host: planergo.net` |
| DDoS-/Bot-Schutz | **DDoS-Guard** [V] | Header `server: ddos-guard`, Cookies `__ddg1_`, `__ddg8_`, `__ddg9_`, `__ddg10_` |
| Schriften | Google Fonts: Inter, Inter Tight (800 für Überschriften), Comfortaa (Logo), Nunito/Roboto (Tilda-Reste) [V] | `fonts.googleapis.com/css2?...`; Computed Style: h1 "Inter Tight" 64 px/800 |
| Analytics | **Tilda Statistics** (`tilda-stat-1.0.min.js`, Key im Inline-Script, `tildastatcookie='no'` = ohne Cookie) [V]; zusätzlich **eigener Zähler** auf Cloudflare Worker `order-check.planergo-us.workers.dev/hit` (Seitenaufrufe pro Session, nur Tag/Seite/Land) [V] | Inline-Skripte 1, 3, 14 |
| Tracking-Pixel | Kein Meta-Pixel, kein GA/gtag, kein TikTok-Pixel gefunden; nur `window.dataLayer=[]` als leere Deklaration [V] (Suche im HTML) | Grep nach fbq/gtag/pixel: keine Treffer |
| A/B-Tests | Keine Hinweise [V für HTML; ? für serverseitig] | – |
| Zahlungsanbieter | **Dodo Payments** (Merchant of Record), gehostete Single-Page-Checkout-Links [V] | Buy-Links `https://checkout.dodopayments.com/buy/pdt_…?quantity=1&singlePage=true&redirect_url=…/return`; Zahlungslogos Visa/Mastercard/Apple Pay/Google Pay (inline SVG) |
| Bestell-Backend | Cloudflare Worker `order-check.planergo-us.workers.dev` (Endpunkte `/prices`, `/hit`, `/return`) [V für URLs; I für Funktion: Zahlung prüfen und Template-Link ausliefern] | `redirect_url` des Checkouts, Inline-Skripte |
| Lokalisierte Preise | Skript holt `/prices` (Dodo-Preis des Besucherlandes) und ersetzt `$9/$11/$15/$22/$33` im DOM; sessionStorage-Cache `pgoPrices1`, Fallback USD [V] | Inline-Skript 2 |
| Produkt-Demo | Animierte "Story"-Engine: nachgebautes Google-Sheet aus DOM-Elementen/SVG in `<iframe srcdoc>`, Play/Pause, Schritt-Liste, Umschalter Computer/Phone [V] | Inline-Skripte 6–11 (`StoryEngine`, `#st-data` JSON) |
| SEO | `<title>`, Description, Open Graph, schema.org `Product` JSON-LD mit `price 9.00 USD`, `InStock` [V] | HTML |

## 3. Produkt

- **Digitales Produkt: Google-Sheets-Vorlage** ("Weekly Planner for Google Sheets"), kein App, kein Druckprodukt [V].
- Preis: **9 USD einmalig**, "Lifetime access", kostenlose Updates [V]. Weitere Produkte: Habit Tracker (Preis 11 USD genannt, Einzelpreis nicht sicher zuordenbar), Finance Tracker (15 USD), **Bundle 3-in-1 für 22 USD** ("11 $ weniger als einzeln") [V aus Skriptpreismapping und Text; Habit-Preis I].
- Auslieferung: Nach Zahlung öffnet sich die Vorlage; Nutzer macht "Datei → Kopie erstellen". Auslieferung auch per E-Mail (FAQ "Didn't get the email? Check Spam") [V].
- Funktionen [V, laut Seitentext]:
  - Wochenziele: 3 Hauptziele mit Checkboxen
  - 7 Tagesspalten, bis 13 Aufgaben/Tag, je Tag Fortschrittsring (% erledigt)
  - Wochenfortschritts-Diagramm (erledigt pro Tag)
  - Wochenanalyse: Gesamt, erledigt, offen, Ø Fortschritt, produktivster Tag, erreichte Ziele (automatisch)
  - Habit-Tracker: 7 Gewohnheiten x 7 Tage mit % und Sterne-Bewertung
  - Tagebuch: Schlaf, Energie, Stimmung (Dropdowns), Lektion des Tages, Dankbarkeit, Gedanken
  - Notizen des Tages
  - Nächste Woche: Tab duplizieren. Start-Datum per Doppelklick wählen, alle Datumsangaben folgen.
- Funktionsweise [I]: Formeln/Bedingte Formatierung/Diagramme in Google Sheets; die Mechanik ist reine Tabellenkalkulation, keine Server-Logik.

## 4. Seitenstruktur und Funnel (alle [V])

1. **Header**: Logo "PlanerGO" (Comfortaa), schlank.
2. **Hero**: Badge "Plan your week", H1 "Weekly Planner.", Subline, Mockup-Demo links (Umschalter Computer/Phone, "Enlarge"), Preis "$9 · Lifetime access", schwarzer CTA "Buy now", "Secure checkout" + Zahlungslogos, **Bundle-Cross-Sell-Box** (grün: "The full set is $22 … Take the set"), Vertrauenszeile "Pay once / Instant access / Computer + phone".
3. **"Watch it work"**: Animierte 7-Schritt-Tour (Startdatum, Ziele, Tage planen, abhaken, Woche ansehen, Habits, Tag abschließen) mit Play/Pause.
4. **"On the sheet"**: 7 Feature-Karten (Weekly goals, 7 daily columns, Progress chart, Analytics, Habit tracker, Diary, Notes).
5. **"How it works"**: 3 Schritte (kaufen und öffnen, Kopie erstellen, Datum wählen).
6. **FAQ** (5 Akkordeons): Installation, Handy, nur eine Woche?, Updates, E-Mail nicht erhalten.
7. **Schluss-CTA**: dunkler Block mit Preis und "Buy now".
8. **Footer**: Produkte, Hilfe, Rechtliches (Terms, Privacy, Refund Policy), Kontakt-E-Mail.

**Funnel-Logik**: Kein Quiz, keine Registrierung, keine E-Mail-Erfassung vor dem Kauf. Direkter Kauf (1 Klick zu Dodo-Checkout), Bundle als einziger Upsell (Preisanker "$33 was", "$11 save" im Preis-Mapping). Keine Countdown-/Knappheitselemente gefunden, keine Garantie-Badge auf der Seite (nur separate Refund-Policy-Seite verlinkt). Buy-Klicks werden getrackt (`sendBeacon` an `/hit` und Tilda-Pageview `/tilda/click/buy-<produkt>-<seite>/`, 300 ms Verzögerung vor Weiterleitung).

## 5. Design-System

Aus Inline-CSS (Variablen) und Computed Styles [V]:

- Farben: Hintergrund `#F8F6F1`, Karten `#FFFFFF`, Text `#1C1A16`, gedämpft `#6E685C`, Linien `#E7E2D7`, Sand `#C5BDA8` / `#DCD6C6` / `#EFEBE2`, Olive (Akzent) `#7D6F52` / dunkel `#665A41`, Salbei `#D8E7D0`, Rosa `#F4CCCC`, Butter `#FFF2CD`; Sheet-Mockup zusätzlich `#9DB88A`, `#918659`.
- Typografie: Überschriften Inter Tight 800 (H1 64 px, H2 48 px, enge Laufweite), Fließtext Inter 400/500/600 (16 px), Logo Comfortaa 700.
- Komponenten: Primär-Button schwarz (`#1C1A16`), weiße Schrift 18 px/700, Radius 14 px; Karten Radius ca. 10-14 px mit 1-px-Linie; Pillen-Badges (Radius 99 px, Versalien, gespreizt); Container max. 1200 px (Texte 640-980 px); Scroll-Reveal-Animationen, Respekt für `prefers-reduced-motion`.

## 6. Marketing-Mechaniken

- **Instagram-Funnel** [I]: Die Seite ist eine schlanke Einzelprodukt-Landingpage (mobil-optimiert, ein CTA), passend zu Link-in-Bio. Es gibt aber **keine UTM-Auswertung im Seitencode** [V]: Kein Skript liest `utm_*`; Tilda Statistics erfasst Referrer/UTM serverseitig [I].
- **E-Mail-Erfassung**: Kein Formular auf der Seite [V]. E-Mail entsteht im Dodo-Checkout und für den Versand der Vorlage [I].
- **Preis-Lokalisierung** nach Land (Dodo) und datensparsames Eigen-Tracking ("nur Tag, Seite, Land") [V].
- **Bot-Erkennung** im Tilda-Fade-in-Skript (Crawler ausgenommen) [V].

## 7. Nachbau-Leitfaden (mit eigener Marke)

1. **Produkt bauen**: Google-Sheets-Vorlage (Formeln `COUNTIF`/`SPARKLINE`/Diagramme, Dropdowns, bedingte Formatierung) oder wie im Prototyp als Web-App. Eigene Marke, eigene Farben, eigene Texte.
2. **Landingpage**: Tilda, Framer, Webflow oder statisches HTML auf Cloudflare Pages. Aufbau wie in Abschnitt 4 (Hero mit CTA, Demo, Features, 3 Schritte, FAQ, Schluss-CTA, Footer mit Rechtstexten). Demo als eigener animierter Screenshot/Video oder interaktive Mini-Version.
3. **Zahlung**: Merchant-of-Record (Dodo Payments, Paddle, Lemon Squeezy) mit gehostetem Checkout-Link; Rückleitungs-URL auf eine eigene "Danke"-Seite oder Worker.
4. **Auslieferung**: Worker/Serverless-Funktion prüft Zahlungs-Webhook und liefert Vorlagen-Link (Google-Sheets-Link mit `/copy`) per E-Mail aus. Webhook-Signatur prüfen.
5. **Preise**: Einmalpreis, Bundle als Preisanker/Upsell; ggf. Ländernpreise per API.
6. **Analytics**: datensparsames Zählen (Seitenaufrufe, Buy-Klicks, Land) oder Plausible/Umami; UTM-Parameter beim Klick an den Checkout als Metadaten weiterreichen, um Instagram-Kampagnen zuzuordnen.
7. **Rechtliches (DE/EU)**: Impressum, Datenschutz, Widerrufsbelehrung für digitale Inhalte, Cookie-/Tracking-Hinweis nach Bedarf. Keine fremden Marken, Texte oder Bilder übernehmen.

## 8. Nicht feststellbar

- Inhalt der Tilda-Standard-CSS/-JS und des Block-JS (Freigabe verweigert) und damit etwaige weitere Tracker, die dort nachgeladen werden.
- Antworten von `order-check.planergo-us.workers.dev` (`/prices`, `/hit`, `/return`) und das genaue Auslieferungsverfahren nach der Zahlung.
- Aufbau/Texte des Dodo-Checkouts, Zahlungsarten dort, Rückerstattungsfristen (Unterseiten nicht geladen), Upsells nach Kauf, Dankeseite.
- Die eigentliche Google-Sheets-Vorlage (hinter dem Kauf), tatsächliche Formeln.
- Server-seitige A/B-Tests, Retargeting über Instagram/Meta (kein Pixel im HTML, aber serverseitige Conversions-API nicht ausschließbar).
- Echter Habit-Tracker-Einzelpreis (nur "$11" als Ersparnis-Wert zuordenbar).
- Mobile Darstellung wurde gerendert, aber nur die Desktop-Ansicht wurde im Detail geprüft.

## 9. Prototyp

`prototyp/index.html`: eigene Marke "Wochenplaner", eigene Farben (Blaugrün/Koralle, Hell/Dunkel per `light-dark()`), System-Schriften, ohne externe Requests. Funktionen: Wochennavigation, 7 Tagesspalten mit Top-3-Prioritäten und 6 Aufgaben, Fortschrittsringe, Wochenziele, Auswertung samt Balkendiagramm, Notizen, Habit-Tracker (4 x 7, Quote und Sterne), Tagesabschluss (Stimmung, Notiz), Export per "Kopieren", Import per Einfügen, Print-CSS, localStorage (mit try/catch, funktioniert auch ohne Speicher).

Tests (Playwright, alle Nicht-`file:`-Requests blockiert): Aufgabe/Checkbox/Notiz bleiben nach Reload erhalten, Folgewoche leer, 0 externe Requests, 0 Konsolenfehler bei 1440 px hell, 390 px dunkel (mobil/Touch), 360 px und Dunkelmodus ohne Storage; kein horizontales Seiten-Scrollen (scrollWidth = Viewport). Screenshot: `prototyp/screenshot.png` (DSF 2).
