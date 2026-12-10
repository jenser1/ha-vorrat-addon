# 🗺️ Roadmap – woran wir arbeiten

Die Vorratsverwaltung wird laufend erweitert und verbessert. Hier steht, was schon da ist, was wir als
Nächstes angehen – in dieser Reihenfolge – und welche Ideen wir im Blick haben. Die Liste ist **keine feste
Zusage**: Reihenfolge und Umfang können sich ändern, je nachdem, was sich im Alltag bewährt und was ihr euch
wünscht.

💬 **Deine Meinung zählt:** Was davon würdest du am meisten nutzen? Fehlt etwas?
👉 **[Issue erstellen](https://github.com/jenser1/ha-vorrat-addon/issues/new)** – gern mit dem Label `enhancement`.

**Legende:** ✅ umgesetzt · 🔜 geplant, in dieser Reihenfolge · 💡 vielleicht später

*Stand: Dezember 2026*

---

## ✅ Schon da

### Neu in Version 2.0.4

- **Scan-Knopf an der Suche** – in der Übersicht mit dem Handy scannen und direkt beim Produkt landen; ein
  unbekannter Barcode lässt sich gleich als neues Produkt anlegen
- **Gleiche Produkte mit verschiedenem MHD** – beim Scan das MHD der neuen Packung angeben, jede Packung behält
  ihr eigenes Datum
- **Besserer Rezept-Import aus PDFs** – erkennt auch ausgedruckte Rezeptseiten und zerlegt die Zutaten in Menge,
  Einheit und Name
- **Lesbarkeit** – das Erscheinungsbild „Wie Home Assistant“ bleibt auch bei ungewöhnlichen Themes gut lesbar
- **Handy-Ansicht** – Kopfzeile und Menüleiste passen auch auf schmale Bildschirme

MHD, Rezept-Import und Lesbarkeit sind Beiträge von [@redfox1921](https://github.com/redfox1921) – danke!

### Seit Version 2.0.0: Barcode-Scan

- **Barcode scannen beim Anlegen** – mit dem Scanner der Home-Assistant-App, der Handykamera, per Foto
  oder mit einem Handscanner (Beitrag von [@redfox1921](https://github.com/redfox1921) – danke!)
- **Automatisch ausgefüllt** – Name, Packungsinhalt, Nährwerte und Bild kommen aus Open Food Facts
- **Keine Dubletten** – ein schon bekannter Barcode bucht die Menge zu, statt das Produkt doppelt anzulegen
- **Barcode am Produkt** – wird gespeichert und lässt sich auf der Produktseite nachtragen oder ändern
- **Suche per Barcode** – die Suche in der Übersicht findet Produkte auch über ihren Barcode

---

## 🔜 Als Nächstes – in dieser Reihenfolge

### 📷 Barcode-Scan ausbauen

1. **Scan-Knopf am Barcode-Feld** – vorhandene Produkte auf der Produktseite schnell mit ihrem Barcode versehen
2. **Unbekannten Barcode einem vorhandenen Produkt zuordnen** – z. B. eine andere Mehl-Marke zu „Mehl“,
   statt ein neues Produkt anzulegen
3. **Ausbuchen per Scan** – umschaltbar zwischen Einbuchen, Ausbuchen und „auf die Einkaufsliste“
4. **Scan-Station** – eine eigene Seite fürs Küchen-Tablet mit Handscanner: Jeder Scan bucht sofort, ohne Klick
5. **Einkaufsliste per Scan** – leere Packung scannen → steht auf der Liste; im Laden scannen → abgehakt und
   eingebucht
6. **Mehrere Barcodes pro Produkt** – z. B. verschiedene Marken für dasselbe Produkt

### 🏠 Scanner direkt an Home Assistant

7. **Scannen ganz ohne Handy** – für Bastler:
   - ESP32 mit Scanner-Modul (ESPHome), z. B. fest in der Küche oder an der Vorratskammer
   - USB-Scanner direkt am Home-Assistant-Server
   - Rückmeldung an Home Assistant – z. B. Piepton oder Anzeige, ob der Scan geklappt hat und was gebucht wurde

### 🔧 Pflege

8. **Übersetzungen & Sicherheit** – Scan-Texte auf Englisch, Französisch und Spanisch; Produktbilder beim
   Scan nur noch direkt von Open Food Facts laden; den Scanner der Home-Assistant-App bei jedem größeren
   HA-Update prüfen

### 🧊 Zum Schluss: Eingefrorenes & Eingekochtes – Behälter mit QR-Code

9. **Nie wieder rätseln, was in der Dose im Gefrierschrank steckt:**
   - **Behälter mit festem Code** – Dosen und Gläser bekommen einen QR-Code: als Aufkleber aus der App oder
     den Code, den manche Hersteller schon in den Deckel drucken
   - **Scannen zeigt den Inhalt** – was drin ist, seit wann und bis wann es hält; mit einem Tipp ausbuchen
   - **Wiederverwendbar** – der Code bleibt auf dem Behälter, beim nächsten Befüllen wird der Inhalt in der
     App einfach neu zugeordnet
   - **Etiketten für Gefrierbeutel** – mit Name, Datum und Code zum Ausdrucken
   - **Behälter-Übersicht** – welche Dosen und Gläser sind voll, welche frei?
   - **Vielleicht NFC** – NFC-Aufkleber lassen sich über die Home-Assistant-App beliebig oft neu beschreiben

---

## 💡 Vielleicht später

- **Haltbarkeit aus dem Code lesen** – manche Frischwaren tragen das Datum direkt im Barcode
- **Schnellere Abfragen** – einmal abgefragte Produktdaten von Open Food Facts zwischenspeichern
