# Changelog

## Nächste Version

### 📷 Rezept aus Fotos (KI)
- Neue Import-Möglichkeit „📷 Rezept aus Fotos“: Kochbuchseite, handgeschriebener Zettel oder Screenshot direkt fotografieren oder aus der Galerie wählen
- Bis zu 5 Fotos pro Rezept (z. B. ein Rezept über zwei Seiten), Reihenfolge per ↑/↓ änderbar; alle Fotos gehen in einem Aufruf und in dieser Reihenfolge an die KI
- Die Texterkennung übernimmt der KI-Dienst, der in Home Assistant eingerichtet ist (AI Task) – kein zusätzliches OCR-Paket im Add-on. Ohne passenden KI-Dienst bleibt die Funktion ausgeblendet
- Das Ergebnis läuft durch dieselbe Auswertung wie der Text-Import und landet in derselben Vorschau zum Prüfen. Erkennt die KI kein Rezept, gibt es eine klare Meldung statt eines leeren Rezepts
- Fotos werden schon im Browser auf ca. 2000 px verkleinert und nach dem Lesen sofort wieder aus Home Assistant gelöscht; ein Hinweis zeigt, dass sie an den KI-Dienst gehen
- In den Einstellungen lässt sich der KI-Dienst wählen (Liste aus der eigenen HA), sonst nimmt Home Assistant den bevorzugten

## 2.2.0

### 💶 Preis und Geschäft am Produkt
- Jedes Produkt kann einen Preis und ein Geschäft haben. Das Geschäft ist eine deiner Einkaufslisten, z. B. „Edeka“ oder „Aldi“. Beides gilt für das ganze Produkt, also für alle MHD und Lagerorte
- Ein Scan auf die Einkaufsliste (Scan-Station, Scanner über Home Assistant) und das automatische Nachkaufen setzen das Produkt auf die Liste seines Geschäfts. Ohne Geschäft gilt wie bisher die Ziel-Liste aus den Einstellungen
- 🛒 in der Übersicht wählt das Geschäft des Produkts vor; „⚡ Auto“ auf einer Liste lässt Produkte aus, die zu einem anderen Geschäft gehören
- Der Preis steht gleich auf der Einkaufsliste, auch bei Zutaten aus Rezepten, und lässt sich dort wie bisher ändern – ein geänderter Preis wird auch beim Produkt gespeichert. Bei g/kg und ml/l gibst du ihn je kg bzw. je Liter ein
- Die Übersicht zeigt bei jedem Produkt den Gesamtpreis (Menge × Preis) und oben die Summe über den ganzen Vorrat – mit Filter die Summe der Auswahl, z. B. nur für den Keller. Produkte ohne Preis zählen nicht mit, ihre Anzahl steht dabei
- Behoben: Die Übersicht der Einkaufslisten zeigte die Summe einer Liste nie an

### 📥 Import aus Grocy
- Umstieg von Grocy unter Einstellungen → „📥 Import aus Grocy“: Adresse und API-Schlüssel eintragen, Vorschau prüfen, übernehmen. In Grocy wird nichts geändert, der Schlüssel wird nicht gespeichert
- Übernommen werden Produkte mit allen Barcodes (auch mit der Menge je Scan), der Bestand mit MHD und Lagerort, angebrochene Packungen, Mindestmengen, der letzte Preis, das Geschäft (als Einkaufsliste), Produktgruppen als Kategorien, Beschreibungen als Notiz und – wenn in Grocy hinterlegt – der Packungsinhalt, z. B. 500 g. Neue Lagerorte, die in Grocy Gefrierschränke sind, werden als ❄️ Gefrierfach markiert
- In der Vorschau lässt sich jede Einheit zuordnen und je Produkt wählen: neu anlegen, Bestand zum vorhandenen Produkt dazubuchen, nur Barcodes, Preis und Geschäft übernehmen oder auslassen. Vorhandene Produkte erkennt die App am Barcode oder am Namen
- Ein zweiter Import übernimmt schon importierte Produkte nicht noch einmal
- Vorher sichert die App ihre Datenbank nach `/share/vorratsverwaltung/sicherungen/`; geht etwas schief, wird nichts übernommen
- Nicht dabei: Rezepte, Einkaufslisten, Bilder und Aufgaben

### 📷 Mehrere Barcodes pro Produkt
- Ein Produkt kann beliebig viele Barcodes haben, z. B. verschiedene Marken oder Packungsgrößen – auf der Produktseite scannen, eintippen oder mit ✕ entfernen. Jeder davon findet das Produkt: beim Scan, in der Suche, auf der Einkaufsliste, in der Scan-Station und mit Scannern über Home Assistant
- Zu jedem Barcode lassen sich auf Wunsch eine Bezeichnung und die Menge je Scan eintragen: Ein 6er-Pack bucht dann gleich 6. Bei Produkten in g/kg/ml/l ersetzt die Menge die Packungsgröße aus Open Food Facts – praktisch, wenn das Produkt dort fehlt
- Die Barcodes gelten für das ganze Produkt, also für alle MHD und Lagerorte. Auch umgelagerte Teilmengen findet der Scan jetzt
- Einen unbekannten Barcode einem vorhandenen Produkt zuordnen: Er kommt dazu, statt nach Rückfrage den alten zu ersetzen
- Bucht ein Scan mehrere Packungen auf einmal aus und reicht die Zeile mit dem frühesten MHD nicht, kommt der Rest aus den nächsten Zeilen
- „Übernehmen“ bei der Open-Food-Facts-Suche ändert einen schon eingetragenen Barcode nicht mehr
- Vorhandene Barcodes werden beim ersten Start automatisch übernommen

## 2.1.0

### 🔄 Einkaufslisten in Home Assistant
- Jede Einkaufsliste der App lässt sich mit einer eigenen To-do-Liste von Home Assistant abgleichen, z. B. „Edeka“ mit der eingebauten Einkaufsliste und „Aldi“ mit einer Liste „Aldi“ – einstellbar unter Einstellungen, die Auswahl kommt live aus der eigenen HA (weitere To-do-Listen legt man in HA z. B. mit „Lokale To-do-Liste“ an)
- Die App bleibt führend, Änderungen kommen aber in beide Richtungen an: hinzufügen, abhaken, wieder öffnen, umbenennen (auch mit Menge wie „Eier (10 Stück)“), löschen
- In HA abgehakt kann auf Wunsch gleich in den Vorrat buchen – nur Einträge, die mit einem Produkt verknüpft sind; Freitext wird nur abgehakt
- Per Sprachassistent in HA hinzugefügte Einträge erscheinen in der App und werden mit dem Produkt gleichen Namens verknüpft
- Abgeglichen wird sofort nach Änderungen auf beiden Seiten (HA meldet Änderungen per Websocket) und zur Sicherheit alle 5 Minuten; ist HA nicht erreichbar, wird nichts gelöscht
- Im Laden in HA abgehakt und dort „Abgehakte entfernen“ getippt: Noch nicht eingebuchte Einträge bleiben in der App stehen – fürs Einbuchen zu Hause mit „📦 Alle buchen“
- Bekommt eine To-do-Liste eine andere Liste der App, zeigt sie danach deren Einträge; die Einträge der bisherigen Liste kommen nicht in die neue. Wird ein Abgleich abgeschaltet, bleiben die Einträge in HA stehen
- Scanner über Home Assistant und alle Abgleiche teilen sich eine Verbindung zu Home Assistant

🙏 Den Abgleich mit Home Assistant hat [@Wambo86](https://github.com/Wambo86) beigesteuert – danke!

### 📟 Scan-Station
- Neue Seite fürs Küchen-Tablet (Seitenleiste bzw. 📟 in der Übersicht): oben den Modus wählen – **📥 Einbuchen**, **📤 Ausbuchen** oder **🛒 Einkaufsliste** –, danach bucht jeder Scan sofort, ohne weiteren Klick
- **Handscanner:** einfach scannen, auch wenn gerade ein anderer Knopf ausgewählt ist; zwei gleiche Scans hintereinander sind zwei Packungen. Die Bildschirmtastatur bleibt zu, mit ⌨️ lässt sich ein Barcode eintippen
- **Kamera:** Im Browser bleibt die Kamera offen und bucht jede Packung, die ins Bild kommt; dieselbe Packung zählt erst wieder, wenn sie kurz aus dem Bild war. In der Home-Assistant-App öffnet 📷 deren Scanner für je einen Barcode
- Großes Ergebnis zum Ablesen im Vorbeigehen, kurzer Piep (abschaltbar) und eine Liste der letzten Scans
- Unbekannter Barcode: gleich „➕ Neu anlegen“ oder „🔗 Vorhandenem Produkt zuordnen“ – danach wird sofort gebucht. Ist bei g/ml-Produkten die Packungsgröße unbekannt, fragt die Station nach der Menge
- Gebucht wird genau wie beim Scanner über Home Assistant (eine Stelle für beides); `?modus=aus` in der Adresse wählt den Modus vor, z. B. für ein Lesezeichen am Tablet. Jedes Gerät merkt sich seinen zuletzt gewählten Modus

### 📷 Fester Modus je Scanner
- Unter Einstellungen → „📷 Scanner & Nachkaufen“ bekommt jeder Scanner auf Wunsch einen festen Modus – z. B. der Handscanner bucht immer aus, das Handy immer ein
- **Scan-Station:** Handscanner (auch eingetippte Barcodes) und Kamera bzw. Scanner der HA-App lassen sich getrennt festlegen. Sind beide fest, verschwinden die Modus-Kacheln; sonst gelten sie für den Weg ohne festen Modus
- **ESP32-Scanner mit ESPHome** erscheinen nach dem ersten Scan von selbst unter ihrem Gerätenamen (Event `esphome.barcode_scanned`). Mit festem Modus bucht die App direkt – ganz ohne Automation. Ohne festen Modus bucht sie nichts selbst, damit eine vorhandene Automation nicht doppelt zählt
- **Andere Scanner über Home Assistant** erscheinen, sobald sie im Event `vorrat_scan` eine `quelle` mitschicken (z. B. `Küche`); ein fester Modus gilt dann statt `modus` aus dem Event, die Automation braucht keinen Modus-Helfer mehr
- Ohne festen Modus bleibt alles wie bisher. Kommt gar kein Modus an, sagt die Rückmeldung, wo er fehlt; `vorrat_scan_ergebnis` enthält dazu `modus_fest`. Nicht mehr gebrauchte Scanner lassen sich mit ✕ aus der Liste nehmen

## 2.0.6

### 📷 Scanner über Home Assistant
- Neues Event `vorrat_scan`: Ein Scanner an Home Assistant (ESP32 mit ESPHome, USB-Scanner) bucht direkt – Modus `aus` (leer/verbraucht), `ein` (aufgefüllt) oder `liste` (auf die Einkaufsliste), optional mit `menge`
- Nach jedem Scan antwortet die App mit dem Event `vorrat_scan_ergebnis` (Status, Produkt, neuer Bestand, fertiger Satz für eine Ansage, dazu ein kurzer Satz `meldung_kurz` wie „Milch, jetzt 3“ fürs Einscannen am Stück) – z. B. für eine Sprachausgabe oder eine LED am Scanner
- Mehrere Zeilen eines Produkts (anderes MHD, anderer Lagerort): gebucht wird dieselbe Zeile wie beim Scan in der App – zuerst Zeilen mit Bestand, Eingefrorenes, Eingekochtes und Gefrierfach nur, wenn sonst nichts da ist, dann die mit dem frühesten MHD. Bestand und Mindestmenge gelten fürs ganze Produkt
- Unbekannte Barcodes legen nichts an, sondern werden als „unbekannt“ gemeldet (mit dem Namen aus Open Food Facts, falls bekannt)
- `ein` hakt einen fest verknüpften Eintrag auf der Einkaufsliste gleich ab; Freitext-Einträge bleiben stehen
- Doppel-Lesungen (gleicher Code, gleicher Modus innerhalb von 2 Sekunden) zählen nur einmal
- Die App verbindet sich nach einem Neustart von Home Assistant von selbst wieder; Verbindungsstatus und letzter Scan stehen in den Einstellungen
- Anleitung in der README: Scanner ohne Löten (M5Stack Atom Lite + Atomic QRCode2 Base, im Alltag erprobt) und Beispiel-Automationen für Modus per Fernbedienung, Einscannen am Stück und Ansagen

### 🛒 Unter Mindestmenge automatisch auf die Einkaufsliste
- Neue Einstellung: Fällt ein Produkt beim Ausbuchen (Scan oder ➖ in der App) unter seine Mindestmenge, kommt es mit der fehlenden Menge auf die Liste – wenn es nicht schon auf einer Liste steht
- Ziel-Liste für Scans und automatische Einträge wählbar (Standard: die älteste Liste)
- „⚡ Auto“, Scan und die neue Einstellung nutzen dieselbe Logik (Mindestmenge je Produkt über alle MHD-Zeilen)

### 📷 Einkaufsliste per Scan
- **Leere Packung scannen → steht auf der Liste:** Neuer 📷-Knopf bei „Artikel hinzufügen“. Das Produkt kommt verknüpft auf die Liste – mit der Menge, die bis zur Mindestmenge fehlt, sonst eine Packung. Steht es schon drauf, kommt es nicht doppelt. Ein unbekannter Barcode trägt den Namen aus Open Food Facts ins Eingabefeld ein
- **Im Laden scannen → abgehakt:** Neuer Knopf „📷 Abhaken“ bei „Zu kaufen“. Jeder Scan hakt eine Packung ab: Stehen 3 Milch auf der Liste, bleiben nach dem ersten Scan 2 offen. Eingebucht wird zu Hause wie gewohnt mit „📦 Alle buchen“
- Steht das gescannte Produkt nicht auf der Liste, fragt die App nach und trägt es auf Wunsch als gekauft ein
- Ein Freitext-Eintrag mit genau gleichem Namen wird beim Abhaken mit dem gescannten Produkt verknüpft, damit „📦 Alle buchen“ es dorthin bucht
- Der Scanner an Home Assistant (Modus `liste`) nutzt dieselbe Mengen-Logik

### 🐛 Fehlerbehebungen
- Scan in der App: Liegt ein Produkt auch in einem als Gefrierfach markierten Lagerort, landet eine frisch gescannte Packung nicht mehr dort, sondern in der frischen Zeile – wie schon bei Eingefrorenem und Eingekochtem

🙏 Den Scanner über Home Assistant und das automatische Nachkaufen hat [@Wambo86](https://github.com/Wambo86) beigesteuert – danke!

## 2.0.5

### 🛒 Einkaufsliste kennt ihr Produkt
- Einträge auf der Einkaufsliste merken sich jetzt das zugehörige Produkt: über 🛒 in der Übersicht und über „Unter Mindestmenge hinzufügen“ angelegte Einträge sind direkt verknüpft
- Beim Abhaken mit „in Bestand buchen“, beim Nachbuchen und bei „Alle buchen“ wird in genau dieses Produkt gebucht
- Bestehende Einträge werden beim Start einmalig mit dem Produkt gleichen Namens verknüpft (gleiche Einheit bevorzugt)
- Freitext-Einträge ohne Produkt bleiben möglich; wird ein Produkt gelöscht, bleibt sein Listeneintrag als Freitext stehen

### 📷 Scan-Knopf am Barcode-Feld
- Auf der Produktseite steht neben dem Feld „Barcode (EAN)“ jetzt ein **📷-Knopf**: Barcode scannen statt abtippen und mit „💾 Speichern“ übernehmen – so bekommen vorhandene Produkte schnell ihren Barcode

### 🔗 Vorhandenem Produkt zuordnen statt neu anlegen
- Scan an der Suche: Einen unbekannten Barcode kannst du jetzt mit „🔗 Vorhandenem Produkt zuordnen“ einem Produkt geben, das es schon gibt – z. B. eine andere Mehl-Marke zu „Mehl“. Danach öffnet sich das Produkt
- „Neues Produkt“: Nach dem Scan gibt es dieselbe Auswahl; danach lässt sich die Packung gleich zubuchen wie bei einem bekannten Barcode
- Pro Produkt gibt es weiterhin einen Barcode: Hat das Produkt schon einen anderen, fragt die App vorher, ob er ersetzt werden soll
- Einkaufsliste: Passt ein Eintrag zu keinem Produkt im Vorrat genau, steht darunter „kein passendes Produkt · 🔗 zuordnen“. Beim Einbuchen (✅📦 bzw. 📦) fragt die App, wohin gebucht werden soll – oder legt auf Wunsch wie bisher ein neues Produkt an
- Ist ein Eintrag mit einem Produkt verknüpft, das anders heißt, zeigt die Liste es an (z. B. „→ Milch 3,5 %“), und die Meldung nach dem Buchen nennt es
- „Alle buchen“ warnt vorher, welche Einträge als neue Produkte („Nicht zugeordnet“) angelegt würden

### 🐛 Fehlerbehebungen
- Einkaufsliste: Ein Doppelklick auf ✅📦 konnte die Menge zweimal in den Vorrat buchen
- Einkaufsliste: Beim Buchen in den Bestand wurde das Produkt über einen Teil des Namens gesucht – „Milch“ landete so z. B. bei „Hafermilch“. Ohne Verknüpfung zählt jetzt nur noch der ganze Name (Groß-/Kleinschreibung egal)
- „Alle buchen“: Mehrere erledigte Einträge mit demselben neuen Namen legen nur noch ein Produkt an statt mehrere
- „Zur Einkaufsliste“ (🛒) in der Übersicht: Enthielt der Ingress-Pfad von Home Assistant eine 0, landete der Eintrag nicht auf der gewählten Liste – jetzt wird gezielt nur die Listen-Nummer in der Adresse ersetzt

🙏 Die Einkaufsliste mit Produkt-Verknüpfung hat [@Wambo86](https://github.com/Wambo86) beigesteuert – danke!

## 2.0.4

### 📷 Scan-Knopf an der Suche
- In der Übersicht steht neben dem Suchfeld jetzt ein **📷-Knopf**: Barcode scannen, und das Produkt öffnet sich direkt – mit dem Scanner der Home-Assistant-App, der Handykamera oder per Foto
- Gesucht wird im ganzen Vorrat, auch wenn gerade nach Kategorie oder Lagerort gefiltert ist. Liegt das Produkt an mehreren Orten (z. B. Butter im Kühlschrank und in der Gefriertruhe), zeigt die App eine Auswahl
- Unbekannter Barcode: **➕ Neu anlegen** öffnet „Neues Produkt“ mit dem gescannten Barcode, die Produktdaten kommen gleich aus Open Food Facts
- Ein Handscanner im Suchfeld findet Produkte jetzt ebenfalls unabhängig vom Filter

### 📅 Gleiche Produkte mit unterschiedlichem MHD
- Beim Barcode-Scan eines schon vorhandenen Produkts gibt es jetzt ein Feld **MHD der neuen Packung**. Ist es ein anderes MHD als bisher, legt die App automatisch eine eigene Zeile mit diesem MHD am selben Lagerort an; bei gleichem MHD oder ohne Angabe wird wie bisher zugebucht
- Der Scan zeigt die Gesamtmenge und je MHD die Menge („2 × MHD 11.12.2026 · 3 × MHD 15.01.2027“)
- In der Übersicht steht ein Produkt mit mehreren MHD am selben Lagerort in **einer** Zeile (Teilmengen an einem anderen Lagerort sowie Eingefrorenes und Eingekochtes bleiben eigene Zeilen): Gesamtmenge, darunter je MHD ein Badge wie „2 × 20.10.2027“ (frühestes zuerst). „−“, „+“, Umlagern, „angebrochen“ und Löschen wirken auf die Packung mit dem frühesten MHD (die Löschen-Nachfrage nennt das MHD); ein Klick auf ein Badge öffnet die einzelne Zeile zum Bearbeiten
- Die Mindestmenge gilt je Produkt über alle Zeilen, nicht je MHD-Zeile; Einkaufsliste („Auto“) und Sensor `unter_mindestmenge` nutzen die Gesamtmenge
- Der Hinweis „Barcode doppelt“ erscheint nur noch, wenn ein Produkt mit anderem Namen denselben Barcode hat

### 📄 Rezept-Import
- PDF-Import: Zutaten werden wie beim Web-Import in **Menge, Einheit und Name** zerlegt („500 g Schafskäse“ → 500 · g · Schafskäse) statt alle als „1 Stück“
- Zutaten-Erkennung (PDF, Web, Text): Kommazahlen („1,5 kg“), Spannen („60 bis 100 g“ → 100 g), „ca.“, „eine Prise“, ausgeschriebene Einheiten (Gramm, Milliliter, Teelöffel, Päckchen …), cl/dl in ml und „gehäufte EL“
- Einheiten außerhalb der Auswahl (z. B. Bund, Zehe) bleiben beim Import und beim späteren Bearbeiten des Rezepts erhalten statt auf „Stück“ zu springen
- Rezept bearbeiten: Mengen wie 0,25 oder 0,33 lassen sich speichern (vorher nur Schritte von 0,1)

### 🎨 Lesbarkeit im Erscheinungsbild „Wie Home Assistant“
- Statistik-Kacheln, Mengen-Knöpfe und Infofelder nutzen jetzt die Farben des aktiven Themes statt fester weißer Flächen (behebt das auch im Dunkel-Modus)
- Die App prüft den Kontrast des HA-Themes und korrigiert nur Farben, die sonst nicht lesbar wären – auch bei halbtransparenten oder unvollständigen Themes. Blau, Rot und Grün des HA-Standard-Themes bleiben unverändert
- Platzhalter in Eingabefeldern sind auch auf farbigen Themes zu sehen
- Die Dialoge „Einkaufsliste“ und „Umlagern“ nutzen die Theme-Farbe und haben bei durchscheinenden Themes eine feste Fläche

### 🐛 Fehlerbehebungen
- Handy und Tablet: Die Knöpfe in der Kopfzeile waren zu breit, dadurch ließ sich die ganze Seite seitlich verschieben (Übersicht, Einkauf, Rezepte, Essensplaner). Auf schmalen Bildschirmen zeigen sie jetzt nur das Symbol, und die Menüleiste unten passt wieder ganz auf den Bildschirm („Hinzufügen“ heißt dort jetzt „Neu“)
- PDF-Import: PDFs ohne Zeichenbreiten (z. B. aus Koch-Apps, erzeugt mit dart_pdf) lieferten Buchstabensalat – solche Seiten liest die App jetzt über pdfium
- PDF-Import: Zweispaltige Rezepte werden an der echten Lücke zwischen den Spalten getrennt statt immer in der Seitenmitte; umbrochene Zutaten („2 Zucchini, grob“ + „gewürfelt“) werden wieder zu einer Zeile
- PDF-Import: Ausgedruckte Rezeptseiten (z. B. Chefkoch, REWE, LECKER, kochbar, gutekueche im Browser als PDF gespeichert) – Titel aus der größten Schrift (auch zweizeilig), Kopf- und Fußzeilen jeder Seite, Zeitangaben, Symbole, Tipps, Nährwerte, Bildunterschriften und Seiten-Fußbereiche landen nicht mehr in Zutaten oder Anleitung
- PDF-Import: Einspaltiger Fließtext wird nicht mehr in der Seitenmitte zerschnitten, doppelt gedruckte Zeichen („11..“ statt „1.“) werden entfernt, Aufzählungszeichen und Gruppenüberschriften („Für die Fülle“) fallen aus den Zutaten, „Mehl 300 Gramm“ wird zu „300 Gramm Mehl“
- PDF-Import: Zubereitungsschritte mit „•“ gehen nicht verloren, Zutaten ohne Menge wie „Olivenöl zum Braten und für die Form“ bleiben in der Liste, Wörter wie „und so“ in einer Zutat beenden die Zutatenliste nicht mehr, Titel wie „Name - Rezept | Supermarkt“ werden erkannt, und Dateien mit der Endung „.PDF“ werden angenommen

🙏 Die getrennten MHD, den besseren Rezept-Import und die Lesbarkeit im Erscheinungsbild „Wie Home Assistant“ hat [@redfox1921](https://github.com/redfox1921) beigesteuert – danke!

## 2.0.0

### 📷 Barcode-Scan
- Beim Anlegen eines Produkts: Barcode per Kamera (BarcodeDetector, ZXing als Fallback), Handscanner oder EAN-Eingabe erfassen
- Name, Inhalt, Nährwerte und Bild kommen aus Open Food Facts; der Barcode wird gespeichert
- Bereits bekannter Barcode: Menge zubuchen statt Dublette anlegen – bei Packung/Stück 1, bei g/kg/ml/l ist die Packungsgröße aus Open Food Facts vorbelegt und änderbar
- In der Companion-App wird deren nativer Barcode-Scanner genutzt, auch ohne HTTPS
- Im Browser ohne HTTPS (lokale `http://`-Adresse) wird der Barcode per Foto gelesen, weil Browser dort die Live-Kamera sperren
- Neues Feld **Barcode (EAN)** im Produktformular: Ein Scan füllt es, auf der Produktseite lässt sich der Barcode auch nachträglich eintragen oder ändern. Hat ein anderes Produkt denselben Barcode, gibt es einen Hinweis
- Die Suche in der Übersicht findet Produkte auch über den Barcode, auch mit Handscanner. Bleibt genau ein Treffer, öffnet Enter direkt das Produkt
- 🙏 Den Barcode-Scan hat [@redfox1921](https://github.com/redfox1921) beigesteuert – danke!

### 🗺️ Roadmap
- Neu: In der [ROADMAP.md](https://github.com/jenser1/ha-vorrat-addon/blob/main/ROADMAP.md) steht, woran wir arbeiten und was als Nächstes kommt – Wünsche gern als Issue

### 🐛 Fehlerbehebungen
- Open Food Facts: Packungsgrößen mit Tausenderpunkt wie „1.000 g“ wurden als 1 g gelesen
- Open Food Facts: Lieferte der Server statt eines Bildes eine Fehlerseite, landete sie als Produktbild – jetzt wird geprüft, ob es wirklich ein Bild ist

## 1.8.3

### 👥 Portionen-Umrechner
- Auf der Rezeptseite steht über den Zutaten jetzt **„👥 Für [−] 4 [+] Portionen“** – einfach auf 2, 3 oder 10 Portionen stellen (oder die Zahl eintippen), alle Mengen werden sofort umgerechnet
- Gut lesbare Mengen: **188 g** statt 187,5 g, **1½ Eier**, **¾ Packung**, **2¼ EL** – fährt man mit der Maus über eine Menge, steht die Originalmenge daneben
- Der **Vorrat-Abgleich** rechnet mit: Für 10 Portionen reichen 4 Eier eben nicht mehr (⚠️)
- **„Fehlende Zutaten hinzufügen“**, **„🍳 Gekocht“**, **„📅 Zum Essensplan“** und die Zutatenliste im **Kochmodus** übernehmen die gewählte Portionenzahl
- **↺ Original** stellt die Mengen des Rezepts wieder her. Die Portionen bleiben beim Neuladen der Seite erhalten, das Rezept selbst wird nicht verändert
- Vom Essensplaner aus (🍳) ist der Umrechner gleich auf die geplante Personenzahl gestellt

### 🎨 Neues Erscheinungsbild
- In den Einstellungen gibt es zwei neue Erscheinungsbilder:
  - **🏠 Wie Home Assistant** – die App übernimmt live das Theme, das du in Home Assistant gewählt hast: Farben, Hell/Dunkel, Kartenrundung und sogar den Dashboard-Hintergrund. Wechselst du in HA das Theme, passt sich die App sofort an. Außerhalb von HA richtet sie sich nach Hell/Dunkel des Geräts
  - **🔮 Glas** – Farbverlauf im Hintergrund, durchscheinende Karten mit Weichzeichner und Überschriften mit Trennlinie, im Stil moderner HA-Dashboards. Funktioniert mit allen 6 Farben
- Dialoge und der Kochmodus bleiben dabei immer gut lesbar (feste Fläche statt durchscheinend)
- Die markierte Seite in der Seitenleiste erscheint jetzt in deiner gewählten Farbe

### 📷 Rezeptfotos
- Rezepte können ein **Foto** haben: im Rezeptformular hochladen (JPG, PNG, GIF, WebP bis 5 MB), ersetzen oder entfernen
- Beim **Web-Import** wird das Foto der Rezeptseite gleich mit angeboten („Foto der Webseite übernehmen“)
- Die Rezeptkarten zeigen das Foto groß statt des Symbols, die Rezeptseite oben als Titelbild

### 🐛 Fehlerbehebungen
- Einkaufsliste: Stück, Packungen, Dosen usw. werden auf **ganze** aufgerundet – statt „3,5 Eier“ also 4 (g/kg/ml/l bleiben genau)
- Einstellungen: Die Kacheln für Sprache und Währung waren im Dunkel-Modus weiß – jetzt in den Farben des Themes

💾 Die Datenbank wird beim Start automatisch ergänzt (Spalte für das Rezeptfoto) – vorhandene Rezepte bleiben unverändert.

## 1.8.2

### 🗓️ Rezepte nach Saison & Anlass
- Im Rezept-Formular lassen sich jetzt **Jahreszeiten und Anlässe** anhaken – mehrere auf einmal: 🌷 Frühling, ☀️ Sommer, 🍂 Herbst, ❄️ Winter, 🐣 Ostern, 🎄 Weihnachten, 🎆 Silvester, 🎭 Fasching, 🎃 Halloween, 🍖 Grillen, 🎂 Geburtstag
- **Eigene Anlässe** einfach dazuschreiben (z. B. „Party“, mehrere mit Komma). Einmal benutzt, stehen sie bei allen Rezepten zur Auswahl
- Die Anlässe erscheinen als Schildchen auf den **Rezeptkarten** und auf der **Rezeptseite**

### 🐛 Fehlerbehebungen
- **Kästchen zum Anhaken zeigen wieder einen Haken** – z. B. „🛒 Fehlende Zutaten zur Einkaufsliste“ im Essensplaner und „Bild entfernen“ auf der Produktseite. Auch im Dunkel-Modus, in der gewählten Farbe
- Rezeptseite, **„Fehlende Zutaten hinzufügen“**: Die Auswahl „➕ Neue Liste „Einkauf“ erstellen“ hat in Wirklichkeit auf die älteste vorhandene Liste geschrieben. Jetzt stehen dort nur deine Listen (die neueste ist vorausgewählt) – wie nach „🍳 Gekocht“. „➕ Neue Liste „Einkauf““ erscheint nur noch, wenn es noch gar keine Liste gibt
- Essensplaner ohne Einkaufsliste: Der Hinweis sagt jetzt richtig, dass beim Speichern automatisch die Liste „Einkauf“ angelegt wird

### 📱 Kleinigkeiten
- README: Ein **🎬 kurzes Video** zeigt die App in 30 Sekunden

💾 Die Datenbank wird beim Start automatisch ergänzt (Spalte für Saison & Anlass) – vorhandene Rezepte bleiben unverändert.

## 1.8.1

### 🍳 „Gekocht“ – Zutaten aus dem Vorrat abbuchen
- Neuer Knopf **„🍳 Gekocht“** auf der Rezeptseite: Ein Dialog fragt die Portionen ab und zeigt vorab, was aus welchem Produkt abgebucht wird. Einzelne Zutaten lassen sich abwählen (z. B. wenn du ein anderes Öl genommen hast)
- Abgebucht wird mit demselben Abgleich wie auf der Rezeptseite (g ↔ kg, ml ↔ l, Packung über den Packungsinhalt, gemerkte 🔗-Zuordnungen)
- Packungsware bleibt ganz: 250 g aus „3 Packung à 1 kg“ ergibt **2 Packung + 1 angebrochene (75 %)**. Zuerst wird die angebrochene Packung verbraucht, dann die mit dem frühesten MHD
- Zu wenig da → alles Vorhandene wird abgebucht, der Rest gilt als fehlend
- Fehlt etwas oder ist es nur ähnlich (❓), wird nichts abgebucht. Danach kannst du die fehlenden Zutaten gezielt **auf die Einkaufsliste setzen** – nichts passiert automatisch
- Nicht umrechenbare Einheiten (z. B. 400 g ↔ Dose ohne Inhalt) erscheinen unter **„Manuell prüfen“**, mit Tipp zum Packungsinhalt. Prise, Msp. und Leitungswasser werden nie abgebucht
- **↩️ Rückgängig** direkt in der Ergebniskarte. Produkte, die du inzwischen geändert hast, bleiben dabei unangetastet
- Am Rezept: **„🍳 3× gekocht · zuletzt vor 5 Tagen“** – auch auf den Rezeptkarten, dazu die neue Sortierung **„Zuletzt gekocht“**
- Auch am Ende des **Kochmodus** und im **Essensplaner** (🍳 am geplanten Rezept, mit dessen Personenzahl)

### ⚖️ Löffelmaße
- **EL/TL** werden jetzt umgerechnet (1 EL ≈ 15 ml bzw. 15 g, 1 TL ≈ 5 ml bzw. 5 g), je nachdem, ob das Produkt in ml oder g geführt wird. „2 EL Öl“ zeigt also z. B. „Öl: 750 ml da“ statt nur „vorhanden“. Gilt für Rezeptseite, Einkaufsliste und Abbuchen
- „Esslöffel“/„Teelöffel“ werden als EL/TL erkannt

### 📱 Kleinigkeiten
- Die Vorratsverwaltung erscheint jetzt auch bei Benutzern **ohne Admin-Rechte** in der Seitenleiste (`panel_admin: false`) – z. B. für die ganze Familie
- Rezeptseite auf dem Handy: Die Knöpfe oben zeigen nur noch das Symbol, damit die Leiste nicht über den Rand läuft
- README zeigt die Änderungen der **aktuellen und der vorherigen Version** direkt an, ältere stehen weiter in der CHANGELOG.md

### 🛠️ Entwicklung
- Neu: **CLAUDE.md** – Anleitung für die Weiterentwicklung mit Claude Code (Befehle, Testmuster, Architektur, Release-Ablauf)
- Persönliche Angaben gehören in eine eigene `CLAUDE.local.md`; sie ist per `.gitignore` ausgeschlossen und wird nie hochgeladen

💾 Die Datenbank wird beim Start automatisch ergänzt (Koch-Zähler und „zuletzt gekocht“) – vorhandene Daten bleiben unverändert.

## 1.8.0

### ⚖️ Packungsinhalt
- Neues Feld **„Inhalt pro Packung/Dose/Stück"** (z. B. 500 g, 1 l) – freiwillig
- Übersicht zeigt z. B. **„3 Packung · à 500 g · 1,5 kg"**, bei angebrochenen Packungen zusätzlich **„1 offen: noch 700 g"**
- Der „Angebrochen"-Regler zeigt den Rest auch in Gramm bzw. ml
- Open Food Facts trägt den Packungsinhalt automatisch ein und zeigt die Packungsgröße schon in den Suchtreffern

### 🍳 Rezept-Abgleich mit echten Mengen
- Rechnet g ↔ kg, ml ↔ l und Packungen (über den Packungsinhalt) um und zählt alle Lagerorte eines Produkts zusammen
- Erkennt Schreibweisen: Zwiebel/Zwiebeln, Hackfleisch/Gehacktes, „Mehl (Type 405)", Weizenmehl → Mehl
- Status je Zutat: ✅ genug da · ⚠️ zu wenig · 🛒 fehlt · ❓ unsicher (nur ähnlicher Name, z. B. Kokosmilch ↔ Milch) · ➖ nicht geprüft (z. B. Leitungswasser)
- **🔗 Zuordnung merken**: eine Zutat einmal einem Vorratsprodukt zuordnen – gilt dann für alle Rezepte (oder „nicht prüfen")
- Braucht ein Rezept dasselbe Produkt mehrmals (z. B. Butter für Teig und Füllung), wird der Bedarf zusammengezählt
- „Fehlende Zutaten hinzufügen" – auch im Essensplaner – schreibt die echte Fehlmenge auf die Einkaufsliste, bei Packungsware als ganze Packungen
- „Verwendet in Rezepten" auf der Produktseite nutzt denselben Abgleich

### ✏️ Bearbeiten an einem Platz
- Klick auf den Produktnamen öffnet die Produktseite – dort stehen **alle Angaben in einem Formular** (Name, Menge, Inhalt, Lagerort, Kategorie, MHD, Gebinde, Einfrieren/Einkochen, Bild, Nährwerte, Notiz) mit einem Speichern-Knopf
- **„Speichern & zur Übersicht"** springt zurück zur Zeile des Produkts – mit dem vorher gewählten Filter
- Rückfrage, bevor ungespeicherte Änderungen verloren gehen
- Der ✏️-Knopf in der Übersicht und die getrennten Formulare (Bild/Nährwerte/Notiz, Tiefkühl-Karte) entfallen

### 📱 Handy & Kleinigkeiten
- Rezeptseite auf Handy/Tablet untereinander – die Zutatenliste wird nicht mehr abgeschnitten
- Kopfleiste der Produktseite am Handy kompakt (nur Symbole)
- Mengen mit mehreren Nachkommastellen (z. B. 2,75) lassen sich speichern; eine frei eingetragene Herkunft bleibt beim Speichern erhalten
- README: Nutzung über die **Home-Assistant-App** genau beschrieben, Menüpfade für Home Assistant 2026.2 („Apps" statt „Add-ons") aktualisiert
- Neu: diese **CHANGELOG.md** – Home Assistant zeigt sie beim Update an
- Security-Policy auf 1.8.x aktualisiert

💾 Die Datenbank wird beim Start automatisch ergänzt (Packungsinhalt und Zutaten-Zuordnungen) – vorhandene Daten bleiben unverändert.

## 1.7.1
- 🔒 **Sicherheit**: Web-Import und Bild-Download prüfen jetzt jede Adresse – auch Weiterleitungen – und verweigern interne Ziele. Home-Assistant-Supervisor, andere Add-ons und Geräte im Heimnetz sind über den Import nicht mehr erreichbar (SSRF-Schutz); Seitenabruf auf 5 MB begrenzt
- 🔒 notify-Dienstname wird streng geprüft, Nachrichtenvorlage ohne Format-String-Auswertung, Session-Cookie mit `SameSite=Lax` + `HttpOnly`, Eingabelängen begrenzt
- 🎨 **Neues Logo**: Add-on-Icon im Store und in der HA-Seitenleiste, Logo auf der Infoseite und in der README, Favicon, Homescreen-Icons für iPhone und Android; PWA-Manifest funktioniert jetzt auch hinter Ingress (relative Pfade)
- 👤 Maintainer-Angaben in `repository.json` und im Container-Image; Security-Policy auf 1.7.x aktualisiert

## 1.7.0
- ⏲️ **Küchen-Timer**: überall startbar (⏲️-Knopf unten rechts) mit Presets oder freien Minuten; im Kochmodus zusätzlich Schnellwahl aus den Rezeptzeiten. Läuft im Add-on – Seitenwechsel oder Tab schließen egal. Piepton/Vibration im Browser, +1 Min, Stopp
- 🏠 **Home-Assistant-Anbindung**: beim Ablauf Event `vorrat_kochtimer_fertig` + neuer Sensor `sensor.vorrat_kochtimer` (idle/läuft/fertig, überlebt HA-Neustarts). Optional direkte Handy-Push – notify-Dienst wird aus der jeweiligen HA-Installation gelistet, Nachrichtentext mit Platzhaltern
- 🔔 **Test-Button** in den Einstellungen (Event + Sensor + Push sofort auslösen) und README-Beispiele für „Handy klingeln lassen" und Sprachansage
- 🩹 HA-Aufrufe prüfen jetzt den HTTP-Status und loggen Fehler; Timer-Start/-Ablauf im Add-on-Log sichtbar

## 1.6.6
- ⏱️ **Zeitangaben** pro Rezept: Vorbereitung, Kochen/Backen und Gesamt (in Minuten). Beim Web-Import automatisch aus der Seite übernommen (schema.org `prepTime`/`cookTime`/`totalTime`, auch ISO-Format), beim Text-Import aus Zeilen wie „Zubereitungszeit: 30 min" erkannt, manuell eintragbar – angezeigt auf der Rezeptseite und im Kochmodus

## 1.6.5
- 📋 **Text-Import**: Rezept aus freiem Text einfügen (Instagram-/Facebook-Caption, WhatsApp, Koch-App) – wird automatisch in Titel, Zutaten und Schritte zerlegt; editierbare Vorschau. Direkt neben dem Web-Import auf der Import-Seite
- 📝 README: Sektion „Speicherbedarf & Datenverbrauch" ergänzt; doppelte Sensor-Liste entfernt

## 1.6.4
- 👨‍🍳 **Kochmodus**: Rezept im Vollbild Schritt für Schritt kochen – große Schrift, Fortschrittsbalken, „◀ Zurück / Weiter ▶", einblendbare Zutaten, Tastatur (← → / Esc); der Bildschirm bleibt an (Wake Lock, bei HTTPS/Nabu Casa)
- 🐛 **Web-Import repariert**: Seiten wie Chefkoch lieferten teils Brotli-komprimierte Antworten, die nicht dekodiert werden konnten → „Kein Rezept gefunden". Brotli wird nicht mehr angefragt; Import funktioniert wieder

## 1.6.3
- 🥫 **Einkochen**: Gegenstück zum Einfrieren – im Produktformular eine Auswahl „Konservierung" (Keine / ❄️ Eingefroren / 🥫 Eingekocht) mit passender Haltbarkeit (Marmelade 2 Jahre, Kompott/Gemüse 1 Jahr …)
- 🏷️ **Behälter & Kennzeichnung**: „Aufbewahrt in" (Gefrierbeutel, Weckglas …) und eine kurze Kennzeichnung (z. B. `A3`) zum Wiedererkennen – als Pille in Übersicht und auf der Produktseite
- 📊 Neuer Sensor `sensor.vorrat_eingekocht`

## 1.6.2
- 🔒 **Sicherheit**: CSRF-Schutz für alle Formulare; zufälliger, persistenter SECRET_KEY (kein fester Default); Open-Food-Facts-Bilddownload auf 5 MB begrenzt (gestreamt)
- 🧊 **Tiefkühl automatisch**: Produkte in einem als ❄️-Gefrierfach markierten Lagerort bekommen das Frost-Symbol automatisch – auch bereits vorhandene
- 🧩 **Ein Formular**: Anlegen, Bearbeiten und Einfrieren zusammengefasst – im Produktformular ein ❄️-Schalter „Eingefroren"; der separate Einfrieren-Dialog entfällt
- 🩹 **Fixes**: ❄️-Markierung bleibt beim Umbenennen eines Lagerorts erhalten; „Verbrauchen bis" lässt sich leeren; keine Server-Fehler mehr bei ungültiger Mengeneingabe

## 1.6.1
- ❄️ **Einfrieren-Dialog**: Reste/Garten-Ernte als Tiefkühl-Produkt anlegen (Portionen, Herkunft, Einfrierdatum)
- ⏱️ **„Verbrauchen bis" automatisch** aus Einfrierdatum + Richtwert (Standard 1 Jahr, je Art anpassbar) – zählt in die MHD-Warnungen
- 🏷️ **Herkunft** (Garten/Reste/Selbstgemacht/Eingekauft) mit Filter in der Übersicht + ❄️-Kennzeichnung
- 📍 **Lagerorte als Gefrierfach** (❄️) markierbar (Einstellungen → Verwaltung); im Einfrieren-Dialog nur diese zur Auswahl
- 🧊 **Tiefkühl-Karte** auf der Produktseite (Einfrierdatum, Verbrauchen bis, Herkunft)
- 📊 Neuer Sensor `sensor.vorrat_tiefkuehl`

## 1.6.0
- 🔎 **Produkt-Detailseite** – öffnet sich per Klick auf den Produktnamen in der Übersicht
- 🖼️ **Produktbild** hochladen (auch direkt per Handy-Kamera) und **Nährwerte** (kcal, Eiweiß, Fett, KH) hinterlegen
- 🌐 **Open Food Facts**: nach dem Produkt suchen (kein Barcode nötig) → Bild und Nährwerte automatisch übernehmen
- 📝 **Notizfeld** pro Produkt + Übersicht „🍳 Verwendet in Rezepten"
- 📦 **Angebrochen-Balken**: farbiger Schieberegler für den Füllstand der offenen Packung
  (orange, unter 15 % rot) – unter 15 % wird automatisch 1 Einheit abgezogen und die Packung geschlossen
- 🔒 Sicherheit: Flask auf 3.1.3 aktualisiert

## 1.5.9
- 🔍 **Live-Suche** in der Übersicht (filtert Produkte sofort beim Tippen)
- ↕️ **Sortierung** nach Name, MHD (Ablaufdatum) oder Menge – bleibt erhalten
- 🗂️ **Verwaltung** in den Einstellungen: Lagerorte, Kategorien & Einheiten
  umbenennen (führt Dubletten zusammen), löschen (nur ungenutzte) und neu anlegen
- 📍 Produktformular schlägt vorhandene Lagerorte/Kategorien/Einheiten vor (keine Tippfehler)
- 🎨 Status als farbiger **Balken links** (statt kompletter Umrandung) – einheitlich mit Rezepten
- 🎨 Gebinde-Stepper sauber ausgerichtet, alle +/- Buttons in gleicher Form
- 🌙 Dark-Mode: Hinweis-Boxen, Kategorie-Tags und Stepper-Symbole überarbeitet (lesbar)
- 📱 Mobile: größere Touch-Flächen, volle Suchfeld-Breite, kompaktere Verwaltung

## 1.5.8
- 🩹 Stabilität: Server verarbeitet mehrere Anfragen gleichzeitig (`threaded`)
  – ein langsamer Kalender-Aufruf legt nicht mehr das ganze Add-on lahm (503-Fix)
- 🩹 SIGTERM wird sauber abgefangen → sauberer Stop/Neustart (kein Exit-Code 143)
- ⚡ Essensplaner lädt deutlich schneller: Kalender-Abgleich nur noch, wenn nötig
- ⏱️ Kürzere Timeouts für HA-Kalender-Aufrufe (schnelles Scheitern bei Netzproblemen)

## 1.5.7
- 👥 **Personenzahl** pro geplanter Mahlzeit (automatisch aus den Rezept-Portionen)
- 🛒 Im Essensplaner direkt **fehlende Zutaten zur Einkaufsliste** hinzufügen
  – Menge auf die Personenzahl umgerechnet, Auswahl welche Liste
- 📅 **„Zum Essensplan"-Button** auf jeder Rezeptseite (Datum/Mahlzeit/Personen)

## 1.5.6
- 📅 **Essensplaner** – Wochenansicht mit Frühstück / Mittag / Abend
- 🔗 Pro Mahlzeit: vorhandenes Rezept **oder** eigener Freitext
- 🗓️ **HA-Kalender-Anbindung** (Zwei-Wege): geplante Mahlzeiten landen automatisch
  im gewählten Home-Assistant-Kalender
- ↩️ Im HA-Kalender gelöschte Mahlzeiten verschwinden auch aus dem Planer
- 🛡️ Schutz vor Fehllöschungen (nur >90 s synchronisierte Einträge werden abgeglichen)
- ⚙️ Einstellungen: Ziel-Kalender auswählen (automatische Erkennung)
- 📊 Dashboard-Beispiel: `sensor.vorrat_einkaufsliste` ergänzt

## 1.5.5
- ✅ **Lidl-Import funktioniert jetzt vollständig** – Zutaten UND Anleitung werden geladen
  (Schema.org-JSON mit Steuerzeichen wird jetzt korrekt geparst, `strict=False`)
- ✅ **Kaufland-Zubereitung wird jetzt geladen** – Schritt-Text aus Microdata (`content`-Attribut)
  und `cooking-description` ausgelesen
- 🌐 Kaufland-Zutaten: korrekte Mengen/Einheiten aus der Zutaten-Tabelle
- 🧺 Zutaten-Parser erkennt nachgestellte Mengen (`Frühlingszwiebeln 3 St.`, `Salz Prise`)
- 🔤 Einheiten-Normalisierung: `St`/`Stk` → `Stück`, `Pkg` → `Packung`
- 🌐 Schema.org Parser unterstützt `HowToSection`, verschachtelte Anleitungen und `@graph`-Format
- 🐛 Fix: `fallback_extrahieren()` wird jetzt korrekt aufgerufen wenn Schema.org leer zurückgibt

## 1.5.4
- 🔍 Lagerort-Filter in der Übersicht (kombinierbar mit Kategorie-Filter)
- 🔒 Filter bleibt erhalten bei: +/- Menge, Bearbeiten, Löschen, Angebrochen, Umlagern
- 📍 Umlagerung: Mengenfeld ergänzt (Teilumlagerung möglich)
- 🐛 Fix: Chip-onclick im Umlagern-Modal (Apostroph-Sicherheit)
- 🐛 Fix: Mobile Aktionen-Buttons umbrechen statt zu überlaufen

## 1.5.3
- 📱 Mobile Optimierung: Karten-Layout für Handy/Tablet (HA Companion App)
- 📍 Umlagerung: Produkte zwischen Lagerorten verschieben (z.B. Keller → Küche)
- 📍 Teilumlagerung: nur einen Teil der Menge umlagern
- 🐛 Fix: Zur-Einkaufsliste-Button funktioniert wieder korrekt

## 1.5.2
- 🐛 Doppelte Funktionsdefinitionen entfernt (get_settings, t, fmt_currency)
- 🐛 Rezept-Einkauf: fehlende Menge wurde falsch berechnet
- 🐛 Web-Import: Internal Server Error behoben (fehlende Parser-Logik)
- 🔒 XSS-Fix: Produktnamen in JavaScript korrekt escaped
- 🔒 Sicherheitsupdate: requests 2.32.3 → 2.33.0 (CVE: .netrc credentials leak)

## 1.5.1
- 🔒 Sicherheitsupdate: requests 2.32.3, flask 3.1.1
- 📋 SECURITY.md hinzugefügt

## 1.5.0
- 📦 Gebinde-Funktion (Kisten, Pakete, etc.)
- Zwei Stepper pro Produkt: Kiste und Einzelstück
- Gebinde-Auswahl beim Zur-Einkaufsliste-Hinzufügen
- 🔧 Code-Review und Bereinigung

## 1.4.0
- 🎨 Hell/Dunkel-Modus & 6 Farbthemen in den Einstellungen
- 📦 Angebrochen-Status mit orangem Rahmen
- 🟠 Farbränder für MHD-Warnung, abgelaufen und Mindestmenge
- 🛒 Produkte direkt aus Übersicht zur Einkaufsliste hinzufügen
- ↓ Nullbestände automatisch ans Ende sortiert
- 🌐 Quell-URL beim Web-Import gespeichert

## 1.3.0
- 🛒 Produkte direkt aus der Übersicht zur Einkaufsliste hinzufügen
- ↓ Nullbestände automatisch ans Ende sortiert
- ✅ Kompatibilität mit HACS Add-on Store
- 🌐 Quell-URL wird beim Web-Import gespeichert (Link zum Originalrezept)

## 1.2.2
- Quell-URL wird beim Web-Import gespeichert
- 🌐 Originalrezept öffnen Link im Rezept-Detail

## 1.2.1
- Drag & Drop Sortierung in Einkaufslisten repariert

## 1.2.0
- Dashboard-Sensoren für HA (abgelaufen, bald ablaufend, unter Mindestmenge)
- Einzelpreis × Menge Berechnung in Einkaufslisten
- Alle erledigten Artikel auf einmal in Vorrat buchen

## 1.1.0
- Mehrsprachigkeit (DE/EN/FR/ES)
- Mehrere Währungen (€/CHF/£/$)
- Einstellungen-Seite
- Mobil-optimiertes Design mit Bottom-Navigation
- PWA-Unterstützung

## 1.0.0
- Initiale Version
- Vorratsverwaltung mit MHD-Warnungen
- Mehrere Einkaufslisten mit Preisen
- Rezepte mit PDF- und Web-Import
