from flask import Flask, render_template, request, redirect, url_for, flash, g, session, send_from_directory, abort, jsonify
from flask_sqlalchemy import SQLAlchemy
from datetime import date, datetime, timedelta
import os, re, pdfplumber, tempfile, json, requests, sqlite3, threading, time, sys, signal, secrets, hmac
import ipaddress, socket, unicodedata, math, shutil
from functools import lru_cache
from urllib.parse import urlparse, urljoin
from bs4 import BeautifulSoup
from translations import TRANSLATIONS, CURRENCIES, LANGUAGES, get_translation, format_currency

app = Flask(__name__)

DB_PATH = os.environ.get("DB_PATH", "/tmp/vorrat.db")

def _secret_key_laden():
    """SECRET_KEY aus der Umgebung, sonst persistenter Zufallsschlüssel neben der DB.
    Kein hartkodierter Default – sonst wären Session-Cookies mit bekanntem Schlüssel signiert.
    Persistent, damit Sessions (und CSRF-Token) einen Neustart überleben."""
    k = (os.environ.get("SECRET_KEY") or "").strip()
    if k:
        return k
    pfad = os.path.join(os.path.dirname(DB_PATH) or ".", ".secret_key")
    try:
        if os.path.exists(pfad):
            with open(pfad) as f:
                vorhanden = f.read().strip()
            if vorhanden:
                return vorhanden
        os.makedirs(os.path.dirname(pfad) or ".", exist_ok=True)
        neu = secrets.token_urlsafe(48)
        with open(pfad, "w") as f:
            f.write(neu)
        try:
            os.chmod(pfad, 0o600)
        except OSError:
            pass
        return neu
    except OSError:
        return secrets.token_urlsafe(48)  # Notfall: pro Start neu

app.secret_key = _secret_key_laden()
app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{DB_PATH}"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # 10 MB Upload-Limit
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"  # zweite Verteidigungslinie neben dem CSRF-Token

# Produktbilder neben der DB ablegen (im Add-on /share/vorratsverwaltung/bilder)
BILDER_DIR = os.path.join(os.path.dirname(DB_PATH) or ".", "bilder")
os.makedirs(BILDER_DIR, exist_ok=True)
ERLAUBTE_BILD_EXT = {"jpg", "jpeg", "png", "gif", "webp"}
MAX_BILD_BYTES = 5 * 1024 * 1024  # Obergrenze für heruntergeladene Bilder (Open Food Facts)

db = SQLAlchemy(app)

# ── CSRF-Schutz ────────────────────────────────────────────────────────────────
# Token pro Session. Wird per after_request automatisch in jedes POST-Formular
# injiziert – so kann kein Formular vergessen werden (auch künftige nicht).

def csrf_token():
    if "_csrf" not in session:
        session["_csrf"] = secrets.token_urlsafe(32)
    return session["_csrf"]

app.jinja_env.globals["csrf_token"] = csrf_token

@app.before_request
def csrf_pruefen():
    if request.method not in ("POST", "PUT", "PATCH", "DELETE"):
        return
    erwartet = session.get("_csrf", "")
    gesendet = request.form.get("_csrf") or request.headers.get("X-CSRF-Token", "")
    if not erwartet or not gesendet or not hmac.compare_digest(str(erwartet), str(gesendet)):
        abort(400, description="CSRF-Token ungültig oder abgelaufen – bitte die Seite neu laden.")

_FORM_POST_RE = re.compile(rb'(<form\b[^>]*\bmethod\s*=\s*["\']post["\'][^>]*>)', re.I)

@app.after_request
def csrf_injizieren(resp):
    """Hängt jedem POST-Formular ein verstecktes CSRF-Feld an."""
    if resp.direct_passthrough or not (resp.content_type or "").startswith("text/html"):
        return resp
    try:
        feld = b'<input type="hidden" name="_csrf" value="' + csrf_token().encode() + b'">'
        body, n = _FORM_POST_RE.subn(lambda m: m.group(1) + feld, resp.get_data())
        if n:
            resp.set_data(body)
    except Exception:
        pass
    return resp

# ── Modelle ────────────────────────────────────────────────────────────────────

class Produkt(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    menge = db.Column(db.Float, default=1)
    einheit = db.Column(db.String(20), default="Stück")
    mindestmenge = db.Column(db.Float, default=1)
    lagerort = db.Column(db.String(50), default="")
    kategorie = db.Column(db.String(50), default="Sonstiges")
    mhd = db.Column(db.Date, nullable=True)
    erstellt = db.Column(db.DateTime, default=datetime.utcnow)
    notiz = db.Column(db.Text, default="")
    bild = db.Column(db.String(200), default="")          # Dateiname in /share/.../bilder
    barcode = db.Column(db.String(50), default="")        # erster Barcode, siehe ProduktBarcode
    kcal = db.Column(db.Float, nullable=True)              # Nährwerte je 100 g/ml
    eiweiss = db.Column(db.Float, nullable=True)
    fett = db.Column(db.Float, nullable=True)
    kohlenhydrate = db.Column(db.Float, nullable=True)
    inhalt = db.Column(db.Float, nullable=True)            # Inhalt je Einheit, z.B. 500 (g) je Packung
    inhalt_einheit = db.Column(db.String(10), default="")  # g | kg | ml | l | Stück
    # Preis und Geschäft gelten fürs ganze Produkt (alle Zeilen) – nur über kaufdaten_setzen() schreiben
    preis = db.Column(db.Float, nullable=True)             # je Einheit (bei g also je g, angezeigt je kg)
    liste_id = db.Column(db.Integer, nullable=True)        # Geschäft = Einkaufsliste, None = Ziel-Liste (Einstellungen)

class ProduktBarcode(db.Model):
    """Barcodes eines Produkts (verschiedene Marken, Packungsgrößen). Sie gelten für das ganze Produkt, also
    alle seine Zeilen (MHD, Lagerorte): Jede Zeile hat eine eigene Kopie, damit beim Löschen oder Umbenennen
    einer Zeile nichts verloren geht. Nur über barcodes_von() / barcodes_setzen() lesen und schreiben.
    Produkt.barcode ist immer der erste davon (für ältere Versionen der App)."""
    id = db.Column(db.Integer, primary_key=True)
    produkt_id = db.Column(db.Integer, nullable=False, index=True)
    code = db.Column(db.String(50), nullable=False, index=True)
    bezeichnung = db.Column(db.String(60), default="")   # z. B. „Marke B, 6er-Pack“
    menge = db.Column(db.Float, nullable=True)           # so viel bucht ein Scan (Einheit des Produkts); None = automatisch

class GrocyZuordnung(db.Model):
    """Aus Grocy übernommene Produkte – damit ein zweiter Import nichts doppelt anlegt oder zubucht.
    Name + Einheit zusätzlich zur ID: Die Zeile kann gelöscht sein, das Produkt (andere MHD) aber noch da."""
    id = db.Column(db.Integer, primary_key=True)
    grocy_id = db.Column(db.Integer, nullable=False, index=True)
    grocy_erstellt = db.Column(db.String(30), default="")  # unterscheidet gleiche IDs verschiedener Grocy-Instanzen
    produkt_id = db.Column(db.Integer, nullable=False)
    name = db.Column(db.String(100), default="")
    einheit = db.Column(db.String(20), default="")
    importiert = db.Column(db.DateTime, default=datetime.now)

class HaTodoZuordnung(db.Model):
    """Abgleich mit To-do-Listen in Home Assistant: welcher App-Eintrag welchem HA-Eintrag (uid in der
    To-do-Liste entity_id) entspricht und welcher Stand zuletzt abgeglichen wurde (für den 3-Wege-Vergleich:
    was hat sich seitdem in der App, was in HA geändert). Eintrag weg = in der App gelöscht, uid weg = in HA
    gelöscht."""
    id = db.Column(db.Integer, primary_key=True)
    eintrag_id = db.Column(db.Integer, nullable=False, unique=True)
    entity_id = db.Column(db.String(100), default="")
    uid = db.Column(db.String(100), nullable=False)
    erledigt_stand = db.Column(db.Boolean, default=False)
    text_stand = db.Column(db.String(200), default="")

class EinkaufsListe(db.Model):
    """Eine benannte Einkaufsliste (z.B. 'Edeka', 'Aldi')."""
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    erstellt = db.Column(db.DateTime, default=datetime.utcnow)
    ha_todo_entity = db.Column(db.String(100), default="")  # abgeglichene To-do-Liste in HA, ""/NULL = keine
    items = db.relationship("Einkaufsliste", backref="liste", lazy=True, cascade="all, delete-orphan")

class Einkaufsliste(db.Model):
    """Ein Artikel in einer Einkaufsliste."""
    id = db.Column(db.Integer, primary_key=True)
    liste_id = db.Column(db.Integer, db.ForeignKey("einkaufs_liste.id"), nullable=True)
    name = db.Column(db.String(100), nullable=False)
    menge = db.Column(db.Float, default=1)
    einheit = db.Column(db.String(20), default="Stück")
    einzelpreis = db.Column(db.Float, nullable=True)  # Preis pro Einheit
    erledigt = db.Column(db.Boolean, default=False)
    in_bestand = db.Column(db.Boolean, default=False)
    position = db.Column(db.Integer, default=0)
    hinzugefuegt = db.Column(db.DateTime, default=datetime.utcnow)
    # Verknüpftes Produkt (None = Freitext-Eintrag). Bewusst ohne ForeignKey: wird ein Produkt
    # gelöscht, setzt produkt_loeschen() den Wert zurück, der Eintrag bleibt als Freitext erhalten.
    produkt_id = db.Column(db.Integer, nullable=True)

    @property
    def gesamtpreis(self):
        """Einzelpreis × Menge."""
        if self.einzelpreis is not None:
            return round(self.einzelpreis * self.menge, 2)
        return None


class Rezept(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    beschreibung = db.Column(db.Text, default="")
    anleitung = db.Column(db.Text, default="")
    portionen = db.Column(db.Integer, default=4)
    kategorie = db.Column(db.String(50), default="Sonstiges")
    quell_url = db.Column(db.String(500), default="")
    vorbereitungszeit = db.Column(db.Integer)  # Minuten, optional (prepTime)
    kochzeit = db.Column(db.Integer)           # Minuten, optional (cookTime)
    gesamtzeit = db.Column(db.Integer)         # Minuten, optional (totalTime)
    erstellt = db.Column(db.DateTime, default=datetime.utcnow)
    zuletzt_gekocht = db.Column(db.Date, nullable=True)  # zuletzt „🍳 Gekocht“ gedrückt
    koch_zaehler = db.Column(db.Integer, default=0)      # wie oft gekocht
    anlaesse = db.Column(db.Text, default="")            # Saison & Anlass, kommagetrennt, z.B. "Herbst,Weihnachten"
    bild = db.Column(db.String(200), default="")         # Foto: Dateiname in /share/.../bilder (rezept_<id>.<ext>)
    zutaten = db.relationship("RezeptZutat", backref="rezept", lazy=True, cascade="all, delete-orphan")

    @property
    def anlass_liste(self):
        """Markierte Jahreszeiten/Anlässe als Liste."""
        return [a for a in (self.anlaesse or "").split(",") if a]

    @property
    def bild_version(self):
        """Änderungszeit des Fotos – hängt an der Bild-URL, damit ein neues Foto nicht aus dem Cache kommt."""
        try:
            return int(os.path.getmtime(os.path.join(BILDER_DIR, self.bild))) if self.bild else 0
        except OSError:
            return 0

class RezeptZutat(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    rezept_id = db.Column(db.Integer, db.ForeignKey("rezept.id"), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    menge = db.Column(db.Float, default=1)
    einheit = db.Column(db.String(20), default="Stueck")

class ZutatZuordnung(db.Model):
    """Gemerkte Zuordnung Rezept-Zutat → Vorratsprodukt (gilt für alle Rezepte).
    produkt_name "" = Zutat nicht aus dem Vorrat prüfen (z.B. Wasser)."""
    id = db.Column(db.Integer, primary_key=True)
    begriff = db.Column(db.String(100), unique=True, nullable=False)  # normalisiert, z.B. "hackfleisch"
    produkt_name = db.Column(db.String(100), default="")

class Einstellungen(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sprache = db.Column(db.String(5), default="de")
    waehrung = db.Column(db.String(5), default="EUR")
    theme = db.Column(db.String(20), default="light")
    farbe = db.Column(db.String(20), default="blau")
    kalender_entity = db.Column(db.String(100), default="")
    timer_notify = db.Column(db.String(100), default="")   # notify-Dienst der Installation, "" = keiner
    timer_text = db.Column(db.String(200), default="")      # Nachrichten-Vorlage, "" = Standard
    mindest_auto_liste = db.Column(db.Boolean, default=False)  # unter Mindestmenge → automatisch auf die Liste
    scan_liste_id = db.Column(db.Integer, nullable=True)       # Ziel-Liste für Scans/Automatik, None = älteste
    ha_todo_einbuchen = db.Column(db.Boolean, default=False)    # in HA abgehakt → verknüpftes Produkt einbuchen
    scan_modus_hand = db.Column(db.String(10), default="")      # Scan-Station: fester Modus Handscanner, "" = Kachel
    scan_modus_kamera = db.Column(db.String(10), default="")    # Scan-Station: fester Modus Kamera/Handy, "" = Kachel
    ki_task_entity = db.Column(db.String(100), default="")      # ai_task.* für den Foto-Import, "" = bevorzugter KI-Dienst

class ScanQuelle(db.Model):
    """Ein Scanner über Home Assistant – erkannt an der quelle im Event vorrat_scan (z. B. „Küche“) oder am
    Gerätenamen eines ESPHome-Scanners (Event esphome.barcode_scanned, dann esphome=True); wird beim ersten
    Scan von selbst angelegt. modus = fester Modus für jeden Scan dieses Scanners, "" = wie gesendet."""
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)
    modus = db.Column(db.String(10), default="")
    zuletzt = db.Column(db.DateTime, nullable=True)
    esphome = db.Column(db.Boolean, default=False)

class Stammdaten(db.Model):
    """Verwaltbare Listen: Lagerorte, Kategorien, Einheiten (typ + name)."""
    id = db.Column(db.Integer, primary_key=True)
    typ = db.Column(db.String(20), nullable=False)   # lagerort | kategorie | einheit
    name = db.Column(db.String(100), nullable=False)
    __table_args__ = (db.UniqueConstraint("typ", "name", name="uq_stammdaten"),)

class Essensplan(db.Model):
    """Geplante Mahlzeit an einem Tag (Frühstück/Mittag/Abend)."""
    id = db.Column(db.Integer, primary_key=True)
    datum = db.Column(db.Date, nullable=False)
    mahlzeit = db.Column(db.String(20), nullable=False)  # fruehstueck, mittag, abend
    rezept_id = db.Column(db.Integer, db.ForeignKey("rezept.id", ondelete="SET NULL"), nullable=True)
    freitext = db.Column(db.String(200), default="")
    personen = db.Column(db.Integer, nullable=True)  # geplante Personenzahl
    erstellt = db.Column(db.DateTime, default=datetime.utcnow)
    cal_synced_at = db.Column(db.DateTime, nullable=True)  # zuletzt in HA-Kalender geschrieben
    rezept = db.relationship("Rezept", lazy=True)
    __table_args__ = (db.UniqueConstraint("datum", "mahlzeit", name="uq_essensplan_slot"),)

# ── PDF Extraktion ────────────────────────────────────────────────────────────

_BUCHSTABE = re.compile(r"[A-Za-zÄÖÜäöüß]")
# Hier endet das Rezept (Tipps, Nährwerte, Notizen, Fußbereich von Rezeptseiten-Ausdrucken)
_PDF_ENDE = re.compile(r"^(tipps der community|nährwert|chefkoch check|notizen|zusammengefasst von"
                       r"|rezept online aufrufen|werbung$|newsletter|folge uns|kommentieren|kommentare"
                       r"|weitere rezepte|ähnliche rezepte|passende rezepte|beliebte rezepte|das könnte"
                       r"|mehr zum thema|copyright|autor$|impressum|sitemap|rezept-empfehlung|über mich)", re.I)
# Diese Wörter beginnen eine neue Zutat, keine Fortsetzung der vorigen Zeile
_PDF_NEUE_ZUTAT = re.compile(r"^(?:(?:etwas|evtl|eventuell|nach belieben|ein|eine|einige|wenig|reichlich"
                             r"|frisch gemahlen\w*)\b|n\.\s?b\.)", re.I)
# Einzelne Zeilen ohne Rezeptinhalt (Seitenkopf, Zeiten, Nährwerte, Werbung)
_PDF_MUELL = re.compile(
    r"kcal|kJ|Eiweiß|Kohlenhydrate|Nährwert|http|www\.|"
    r"Rezepte$|Rezeptkategor|Zurück zu|filiale\.|kaufland\.|"
    r"QR-Code|Einkaufsliste\.$|Smartphone|Tablet|"
    r"\d{2}\.\d{2}\.\d{4}|Rezept \|| - Rezept|^\d+ von \d+|^Seite \d+(\s*(von|/)(\s*\d+)?)?$|^Notizen:?$|"
    r"Zubereitungszeit|Arbeitszeit|Gesamtzeit|Ruhezeit|^Backzeit|Schwierigkeit|Rezeptautor|"
    r"^Für \d+ Portion|^©|^(\d+\s*(Min|Std)\.?\s*)+$|Angaben pro|Foto:|Copyright|"
    r"^([\d,.()]+\s*(g|mg|kcal|kj)?\s*)+$",
    re.I)

def pdf_text_bereinigen(text):
    if not text:
        return ""
    text = re.sub(r"-\n([a-zäöüß])", r"\1", text)
    text = re.sub(r"[\ue000-\uf8ff]", "", text)     # Symbol-Schriften (Icons) aus Webseiten-Ausdrucken
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r"[ \t]+,", ",", text)            # "Zucchini , grob" → "Zucchini, grob"
    text = re.sub(r",(?=[^\s\d])", ", ", text)      # "Oregano,frisch" → "Oregano, frisch" (1,5 bleibt)
    # "400 mlGemüsebrühe" → "400 ml Gemüsebrühe"
    text = re.sub(rf"(\d\s?(?:{EINHEIT_RE}))(?=[A-ZÄÖÜ][a-zäöüß])", r"\1 ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return "\n".join(z.strip() for z in text.splitlines()).strip()

def pdf_breiten_fehlen(seite):
    """Manche PDF-Erzeuger (z. B. dart_pdf) schreiben keine Zeichenbreiten. pdfminer nimmt dann für
    jedes Zeichen 1 em an: Wörter überlappen und ihre Buchstaben geraten durcheinander."""
    zeichen = [c for c in seite.chars if c.get("size")]
    if len(zeichen) < 20:
        return False
    gleich = sum(abs((c["x1"] - c["x0"]) - c["size"]) < 0.02 * c["size"] for c in zeichen)
    return gleich > 0.9 * len(zeichen)

def pdfium_woerter_und_text(pdf_seite):
    """Wörter (mit Koordinaten wie bei pdfplumber) und Text einer Seite über pdfium, das die echten
    Glyphenbreiten aus der eingebetteten Schrift liest."""
    tp = pdf_seite.get_textpage()
    try:
        hoehe = pdf_seite.get_height()
        anzahl = tp.count_chars()
        voll = tp.get_text_range()
        # Zeichenindex = Textindex; nur Zeichen außerhalb der BMP würden das verschieben
        einzeln = len(voll) != anzahl
        woerter, akt = [], None
        for i in range(anzahl):
            zeichen = tp.get_text_range(i, 1) if einzeln else voll[i]
            if not zeichen or zeichen.isspace():
                akt = None
                continue
            links, unten, rechts, oben = tp.get_charbox(i, loose=True)
            if akt and (links < akt["x1"] - 1 or abs((hoehe - oben) - akt["top"]) > 2):
                akt = None
            if akt is None:
                akt = {"text": "", "x0": links, "x1": rechts, "top": hoehe - oben, "bottom": hoehe - unten}
                woerter.append(akt)
            akt["text"] += zeichen
            akt["x1"] = max(akt["x1"], rechts)
        return woerter, voll.replace("\r\n", "\n").replace("\r", "\n")
    finally:
        tp.close()

def pdf_spalten_grenze(woerter, breite):
    """Mitte der breitesten senkrechten Lücke zwischen zwei Spalten oder None. Einzelne breite
    Wörter (z. B. im Titel) dürfen die Lücke kreuzen."""
    # Je x-Position zählen, wie viele Wörter links enden bzw. rechts beginnen (Präfixsummen statt
    # für jedes x alle Wörter zu durchlaufen). Obergrenze: eine PDF mit absurd breiter Seite soll
    # keine riesigen Listen anlegen (A0 hat ~2400 pt).
    breite = min(breite, 5000)
    groesse = int(breite) + 2
    endet, beginnt = [0] * groesse, [0] * groesse
    for w in woerter:
        endet[min(max(math.ceil(w["x1"]), 0), groesse - 1)] += 1     # x1 <= x
        beginnt[min(max(math.floor(w["x0"]), 0), groesse - 1)] += 1  # x0 >= x
    links_bis, summe = [], 0
    for n in endet:
        summe += n
        links_bis.append(summe)
    rechts_ab, summe = [0] * groesse, 0
    for x in range(groesse - 1, -1, -1):
        summe += beginnt[x]
        rechts_ab[x] = summe

    xs = range(int(breite * 0.15), int(breite * 0.85))
    quer = {x: len(woerter) - links_bis[x] - rechts_ab[x]
            for x in xs if min(links_bis[x], rechts_ab[x]) >= 5}
    # Die echte Lücke wird von den wenigsten Wörtern gekreuzt (nur Titel o. Ä.)
    if not quer or min(quer.values()) > max(2, len(woerter) * 0.05):
        return None
    # Etwas Spielraum, sonst zerfällt die Lücke an einzelnen Wörtern (Nährwertzeile, Fußzeile)
    wenigste = min(quer.values()) + 2
    laeufe, start = [], None
    for x in xs:
        frei = quer.get(x, wenigste + 1) <= wenigste
        if frei and start is None:
            start = x
        elif not frei and start is not None:
            laeufe.append((start, x - 1))
            start = None
    if start is not None:
        laeufe.append((start, xs[-1]))
    laeufe = [l for l in laeufe if l[1] - l[0] >= 8]   # schmale Lücken sind nur Wortabstände
    if not laeufe:
        return None
    a, b = max(laeufe, key=lambda l: l[1] - l[0])
    return (a + b) // 2

def pdf_titel_nach_schrift(seite):
    """Erste Zeile in der größten Schrift der Seite, wenn sie deutlich größer als der Rest ist."""
    woerter = [w for w in seite.extract_words(x_tolerance=3, y_tolerance=3, extra_attrs=["size"])
               if "http" not in w["text"]]
    textwoerter = [w for w in woerter if _BUCHSTABE.search(w["text"])]
    if len(textwoerter) < 5:
        return ""
    groessen = sorted(w["size"] for w in textwoerter)
    groesste = groessen[-1]
    if groesste < 1.3 * groessen[len(groessen) // 2]:
        return ""
    gross = sorted((w for w in woerter if w["size"] >= groesste - 0.5), key=lambda w: (w["top"], w["x0"]))
    # Erste Zeile plus direkt folgende Zeilen gleicher Größe (umbrochener Titel)
    zeilen, unten = [], None
    for w in gross:
        if zeilen and abs(w["top"] - zeilen[-1][0]["top"]) < groesste * 0.6:
            zeilen[-1].append(w)
        elif unten is None or w["top"] - unten < groesste * 1.8:
            zeilen.append([w])
        else:
            break
        unten = w["top"]
    titel = " ".join(" ".join(w["text"] for w in sorted(z, key=lambda w: w["x0"])) for z in zeilen)
    titel = re.sub(r"\s*-\s*$", "", titel).strip()
    return titel if 2 < len(titel) < 100 else ""

def pdf_spalten_extrahieren(seite, woerter=None, text=None):
    """Trennt zweispaltige PDFs anhand von Wort-Koordinaten. Ohne woerter/text liest pdfplumber.
    Einspaltig → (text, "")."""
    def einspaltig():
        return (text if text is not None else seite.extract_text() or ""), ""

    if woerter is None:
        woerter = seite.extract_words(x_tolerance=3, y_tolerance=3)
    grenze = pdf_spalten_grenze(woerter, seite.width) if woerter else None
    if grenze is None:
        return einspaltig()

    # Zeilen, die die Lücke kreuzen (Titel, Untertitel), bleiben ganz auf ihrer Startseite
    zeilen = {}
    for w in woerter:
        zeilen.setdefault(round(w["top"] / 3), []).append(w)
    links_woerter, rechts_woerter = [], []
    for zeile in zeilen.values():
        if any(w["x0"] < grenze < w["x1"] for w in zeile):
            (links_woerter if min(w["x0"] for w in zeile) < grenze else rechts_woerter).extend(zeile)
        else:
            links_woerter.extend(w for w in zeile if w["x1"] <= grenze)
            rechts_woerter.extend(w for w in zeile if w["x0"] >= grenze)
    # Eine echte zweite Spalte steht auf mehreren Zeilen – nicht nur der Rest einer langen Zeile
    # einer einspaltigen Seite, der zufällig hinter der gefundenen Lücke beginnt
    if len(rechts_woerter) < 5 or len({round(w["top"] / 3) for w in rechts_woerter}) < 3:
        return einspaltig()

    # Spalten nach Y-Koordinate gruppieren (Zeilen rekonstruieren)
    def woerter_zu_text(wlist):
        if not wlist:
            return ""
        wlist = sorted(wlist, key=lambda w: (round(w["top"] / 5) * 5, w["x0"]))
        zeilen = []
        aktuelle_y = None
        aktuelle_zeile = []
        for w in wlist:
            y = round(w["top"] / 5) * 5
            if aktuelle_y is None or abs(y - aktuelle_y) > 8:
                if aktuelle_zeile:
                    zeilen.append(" ".join(aktuelle_zeile))
                aktuelle_zeile = [w["text"]]
                aktuelle_y = y
            else:
                aktuelle_zeile.append(w["text"])
        if aktuelle_zeile:
            zeilen.append(" ".join(aktuelle_zeile))
        return "\n".join(zeilen)

    return woerter_zu_text(links_woerter), woerter_zu_text(rechts_woerter)

# Eindeutige Überschriften; die übrigen Stichwörter ("und so", "method", …) zählen nur als knappe Zeile
_PDF_KERN_UEBERSCHRIFT = ("zutaten", "ingredients", "zubereitung", "anleitung", "zubereiten",
                          "preparation", "instructions", "so wird")

def _pdf_ist_ueberschrift(zl, keys):
    """Abschnitts-Überschrift: Zeile beginnt mit dem Stichwort als ganzem Wort und ist kurz
    (nicht "… am Vortag zubereiten.", nicht "Und so viel Petersilie, wie man mag")."""
    if len(zl) > 40:
        return False
    for k in keys:
        if re.match(rf"{re.escape(k)}(?![\w-])", zl):
            return (k in _PDF_KERN_UEBERSCHRIFT
                    or (len(zl.split()) <= 4 and not re.search(r"[\d,]", zl)))
    return False

def _pdf_ist_fliesstext(z):
    """Satz aus dem Artikel rund ums Rezept statt einer Zutat ("Olivenöl zum Braten und für die Form" bleibt)."""
    w = len(z.split())
    return w > 10 or (w > 5 and z[-1] in ".?!:") or (w > 2 and z[-1] in ".?!" and not re.search(r"\d", z))

def _pdf_ist_fortsetzung(z, vorige):
    """Umbruch einer Zutat: "2 Zucchini, grob" + "gewürfelt", "1 EL Tomatenmark" + "3-fach konzentriert",
    "Brauner Zucker" + "(gestrichen)"."""
    if z.startswith("("):
        return True
    if not (z[0].islower() or re.match(r"^\d+-fach\b", z)) or _PDF_NEUE_ZUTAT.match(z):
        return False
    return ("," in vorige or bool(re.match(r"^\d", vorige)) or bool(re.search(r"\b(oder|und)$", vorige))
            or z.lower() == "optional")

def _pdf_abschnitt_aus_text(text):
    """Zutaten- und Anleitungszeilen eines Textblocks, getrennt an den Überschriften."""
    zutaten_z, anleitung_z, modus = [], [], None
    for zeile in text.splitlines():
        roh = zeile.strip()
        zl = roh.lower()
        if _PDF_ENDE.match(zl):
            modus = None
        elif _pdf_ist_ueberschrift(zl, _ZUTATEN_HEADER):
            modus = "zutaten"
        elif _pdf_ist_ueberschrift(zl, _SCHRITT_HEADER):
            modus = "anleitung"
        elif roh and modus == "zutaten":
            # Aufzählung weg; Gruppenüberschriften ("Für die Fülle") und Fließtext sind keine Zutat
            z = bullet_weg(roh)
            if not z or re.match(r"^für (den|die|das)\b[^\d]*:?$", z, re.I) or _pdf_ist_fliesstext(z):
                continue
            if zutaten_z and _pdf_ist_fortsetzung(z, zutaten_z[-1]):
                zutaten_z[-1] += " " + z
            else:
                zutaten_z.append(z)
        elif roh and modus == "anleitung":
            # Zutaten-Kurzliste je Schritt ("• 1,5 kg Grünkohl • 400 ml Brühe") gehört nicht in den Text
            if " • " in roh or re.match(r"^•\s*[\d½¼¾⅓⅔]", roh):
                continue
            roh = re.sub(r"^[•●▪◦]\s*", "", roh)  # Schritt als Aufzählung: nur das Zeichen weg
            # Schrittnummer aus der Randspalte, die ans Zeilenende gerutscht ist ("… beim 1")
            anleitung_z.append(re.sub(r"\s\d$", "", roh) if len(roh.split()) >= 4 else roh)
    return zutaten_z, anleitung_z

def _pdf_erste_titelzeile(*texte):
    """Erste kurze Zeile, die kein Seitenkopf, keine URL und kein Datum ist."""
    for text in texte:
        for z in text.splitlines():
            z = z.strip()
            # Nur Seitenkopf-Zeilen ausschließen; " - Rezept | Seite" entfernt die Titelbereinigung
            if (z and len(z) < 100 and not re.match(r"^\d+$", z) and "http" not in z and "/" not in z
                    and not re.search(r"^\d+ von \d+|\d{2}\.\d{2}\.\d{4}|www\.", z)):
                return z
    return ""

def pdf_abschnitte_erkennen(links_text, rechts_text, gesamt_text, titel="", kopfzeilen=frozenset()):
    """Erkennt Titel, Zutaten und Anleitung aus getrennten Spalten. kopfzeilen: Zeilen, die auf
    mehreren Seiten gleich vorkommen (Kopf-/Fußzeilen von Webseiten-Ausdrucken)."""
    abschnitte = {"titel": titel or _pdf_erste_titelzeile(links_text, rechts_text, gesamt_text),
                  "zutaten": "", "anleitung": ""}

    def enthaelt(text, keys):
        return any(k in text.lower() for k in keys)

    # Bei zweispaltigem Layout: linke Spalte = Zutaten, rechte = Anleitung
    if links_text and rechts_text:
        if enthaelt(links_text, _ZUTATEN_HEADER):
            abschnitte["zutaten"] = "\n".join(_pdf_abschnitt_aus_text(links_text)[0])
        if enthaelt(rechts_text, _SCHRITT_HEADER):
            abschnitte["anleitung"] = "\n".join(_pdf_abschnitt_aus_text(rechts_text)[1])
        # Manchmal auch andersrum
        if not abschnitte["zutaten"] and enthaelt(rechts_text, _ZUTATEN_HEADER):
            abschnitte["zutaten"] = "\n".join(_pdf_abschnitt_aus_text(rechts_text)[0])
        if not abschnitte["anleitung"] and enthaelt(links_text, _SCHRITT_HEADER):
            abschnitte["anleitung"] = "\n".join(_pdf_abschnitt_aus_text(links_text)[1])
        # Zutaten links gefunden, rechts steht die Anleitung aber ohne Überschrift
        if abschnitte["zutaten"] and not abschnitte["anleitung"]:
            rest = []
            for zeile in rechts_text.splitlines():
                if _PDF_ENDE.match(zeile.lower().strip()):
                    break
                rest.append(zeile)
            abschnitte["anleitung"] = "\n".join(rest)

    # Fallback: einspaltig
    if not abschnitte["zutaten"] and not abschnitte["anleitung"]:
        z, a = _pdf_abschnitt_aus_text(gesamt_text)
        abschnitte["zutaten"] = "\n".join(z)
        abschnitte["anleitung"] = "\n".join(a)

    def zeilen_bereinigen(text):
        # Zeilen ohne Buchstaben (Schrittnummern, Aufzählungspunkte) und Kopfzeilen jeder Seite fallen weg
        return "\n".join(z for z in text.splitlines()
                         if _BUCHSTABE.search(z) and not _PDF_MUELL.search(z)
                         and z.strip() not in kopfzeilen).strip()

    abschnitte["zutaten"] = zeilen_bereinigen(abschnitte["zutaten"])
    abschnitte["anleitung"] = zeilen_bereinigen(abschnitte["anleitung"])

    # Zutaten aus allen Seiten zusammenführen:
    # Manche PDFs (z.B. Kaufland) haben letzte Zutaten auf Seite 2 links
    if links_text and rechts_text and abschnitte["zutaten"]:
        vorhandene = abschnitte["zutaten"].lower()
        anleitung_klein = abschnitte["anleitung"].lower()
        neue = []
        for z in (z.strip() for z in links_text.splitlines()):
            # Keine Schritte ("1 Limette heiß abspülen …") und keine Zutaten-Kurzlisten der Schritte
            if not z or _PDF_MUELL.search(z) or " • " in z or z.lower() in anleitung_klein:
                continue
            if ((re.match(rf"^\d+\s*(?:{EINHEIT_RE})?\.?\s+\S", z, re.I)
                    or re.match(r"^(Salz|Pfeffer|Öl|Butter|Wasser|Zucker|Mehl)$", z, re.I))
                    and z.lower() not in vorhandene):
                neue.append(z)
        if neue:
            abschnitte["zutaten"] += "\n" + "\n".join(neue)

    # Titel aufräumen: " - Rezept | Supermarkt" und "Seite Rezept: …" entfernen
    if abschnitte["titel"]:
        t = re.sub(r"\s*-\s*Rezept.*$", "", abschnitte["titel"], flags=re.I).strip()
        t = re.sub(r"\s*\|.*$", "", t).strip()
        abschnitte["titel"] = re.sub(r"^(?:[\w-]+\s+){0,2}Rezept:\s*", "", t, flags=re.I).strip()

    return abschnitte

def pdf_seitenrand(text, n=3):
    """Die ersten und letzten n Zeilen eines Seitentexts – nur dort stehen Kopf- und Fußzeilen."""
    zeilen = [z.strip() for z in text.splitlines() if len(z.strip()) > 3]
    return set(zeilen[:n] + zeilen[-n:])

def pdf_text_extrahieren(pfad):
    """Extrahiert Text aus einer PDF mit Spalten-Unterstützung."""
    from collections import Counter
    links_gesamt = []
    rechts_gesamt = []
    alle_texte = []
    raender = []   # je Seite: die Zeilen am oberen und unteren Rand (je Spalte)

    pdfium_doc = None
    titel = ""
    try:
        with pdfplumber.open(pfad) as doc:
            for i, seite in enumerate(doc.pages):
                woerter = seitentext = None
                if pdf_breiten_fehlen(seite):
                    import pypdfium2   # kommt mit pdfplumber, nur für solche PDFs nötig
                    if pdfium_doc is None:
                        pdfium_doc = pypdfium2.PdfDocument(pfad)
                    woerter, seitentext = pdfium_woerter_und_text(pdfium_doc[i])
                else:
                    # Doppelt gedruckte Zeichen (unechter Fettdruck: "11.." statt "1.") entfernen
                    seite = seite.dedupe_chars()
                    if not titel and i < 2:   # Seite 1 kann fast leer sein (nur Kopfzeile)
                        titel = pdf_titel_nach_schrift(seite)
                links, rechts = pdf_spalten_extrahieren(seite, woerter, seitentext)
                if rechts:
                    l, r = pdf_text_bereinigen(links), pdf_text_bereinigen(rechts)
                    links_gesamt.append(l)
                    rechts_gesamt.append(r)
                    alle_texte.append(pdf_text_bereinigen(links + "\n" + rechts))
                    raender.append(pdf_seitenrand(l) | pdf_seitenrand(r))
                else:
                    text = pdf_text_bereinigen(links)
                    alle_texte.append(text)
                    links_gesamt.append(text)
                    raender.append(pdf_seitenrand(text))
    finally:
        if pdfium_doc is not None:
            pdfium_doc.close()

    links_text = "\n\n".join(t for t in links_gesamt if t)
    rechts_text = "\n\n".join(t for t in rechts_gesamt if t)
    gesamt = "\n\n".join(t for t in alle_texte if t)

    # Zeilen, die auf mehreren Seiten gleich oben oder unten stehen, sind Kopf- oder Fußzeilen.
    # Nur der Seitenrand zählt: dieselbe Zutat in zwei Gruppen ("125 g Butter") bleibt erhalten.
    zaehler = Counter(z for rand in raender for z in rand)
    kopfzeilen = frozenset(z for z, n in zaehler.items() if n >= 2)

    abschnitte = pdf_abschnitte_erkennen(links_text, rechts_text, gesamt, titel, kopfzeilen)
    return gesamt, abschnitte

# ── Ingress Middleware ─────────────────────────────────────────────────────────

class ReverseProxied:
    """Middleware für HA Ingress – setzt SCRIPT_NAME aus X-Ingress-Path Header."""
    def __init__(self, app):
        self.app = app

    def __call__(self, environ, start_response):
        script_name = environ.get("HTTP_X_INGRESS_PATH", "")
        if script_name:
            environ["SCRIPT_NAME"] = script_name
            path = environ.get("PATH_INFO", "")
            if path.startswith(script_name):
                environ["PATH_INFO"] = path[len(script_name):]
        return self.app(environ, start_response)

app.wsgi_app = ReverseProxied(app.wsgi_app)

# ── Einstellungen Helfer ─────────────────────────────────────────────────────────

@app.before_request
def load_settings():
    try:
        s = Einstellungen.query.first()
        g.lang = s.sprache if s else "de"
        g.waehrung = s.waehrung if s else "EUR"
    except:
        g.lang = "de"
        g.waehrung = "EUR"

# Erscheinungsbild: Hell, Dunkel, live wie das HA-Theme, Glas-Look – und die Farbthemen
THEMES = ("light", "dark", "ha", "glas")
FARBEN = ("blau", "gruen", "lila", "orange", "rot", "teal")

@app.context_processor
def inject_globals():
    lang = getattr(g, 'lang', 'de')
    waehrung = getattr(g, 'waehrung', 'EUR')
    trans = TRANSLATIONS.get(lang, TRANSLATIONS['de'])
    try:
        s = Einstellungen.query.first()
        theme = s.theme if s and s.theme in THEMES else "light"
        farbe = s.farbe if s and s.farbe in FARBEN else "blau"
    except:
        theme = "light"
        farbe = "blau"
    return {
        't': trans,
        'lang': lang,
        'waehrung': waehrung,
        'waehrung_symbol': CURRENCIES.get(waehrung, CURRENCIES['EUR'])['symbol'],
        'fmt_currency': fmt_currency,
        'alle_sprachen': LANGUAGES,
        'alle_waehrungen': CURRENCIES,
        'theme': theme,
        'farbe': farbe,
    }

def get_settings():
    """Gibt aktuelle Einstellungen zurück (oder Defaults)."""
    s = Einstellungen.query.first()
    if not s:
        s = Einstellungen(sprache="de", waehrung="EUR", theme="light", farbe="blau")
        db.session.add(s)
        db.session.commit()
    return s

def t(key):
    """Übersetzung für aktuellen Request."""
    lang = getattr(g, 'lang', 'de')
    return TRANSLATIONS.get(lang, TRANSLATIONS['de']).get(key, key)

def fmt_currency(amount):
    """Formatiert Betrag mit aktueller Währung."""
    currency = getattr(g, 'waehrung', 'EUR')
    return format_currency(amount, currency)

# ── Hilfsfunktionen ────────────────────────────────────────────────────────────

def mhd_status(mhd):
    if not mhd:
        return "ok"
    heute = date.today()
    diff = (mhd - heute).days
    if diff < 0:
        return "abgelaufen"
    elif diff <= 3:
        return "kritisch"
    elif diff <= 7:
        return "warnung"
    return "ok"

@app.template_filter("seit")
def seit_text(d):
    """Vergangenes Datum lesbar: 'heute', 'gestern', 'vor 5 Tagen', 'vor 3 Wochen', 'vor 2 Monaten'."""
    if not d:
        return ""
    tage = (date.today() - d).days
    if tage <= 0:
        return "heute"
    if tage == 1:
        return "gestern"
    if tage < 14:
        return f"vor {tage} Tagen"
    if tage < 60:
        return f"vor {tage // 7} Wochen"
    if tage < 365:
        return f"vor {tage // 30} Monaten"
    if tage < 730:
        return "vor über einem Jahr"
    return f"vor {tage // 365} Jahren"

def monate_addieren(d, n):
    """Datum + n Monate (ohne externe Lib). Begrenzt den Tag aufs Monatsende."""
    monat = d.month - 1 + int(n)
    jahr = d.year + monat // 12
    monat = monat % 12 + 1
    if monat == 12:
        naechster = date(jahr + 1, 1, 1)
    else:
        naechster = date(jahr, monat + 1, 1)
    letzter_tag = (naechster - timedelta(days=1)).day
    return date(jahr, monat, min(d.day, letzter_tag))

# Richtwerte Gefrier-Haltbarkeit in Monaten (Standard 12 = 1 Jahr)
EINFRIER_RICHTWERT = {
    "Gemüse": 12, "Obst": 12, "Fleisch": 6, "Fisch": 3,
    "Gekochtes/Reste": 3, "Backwaren": 3, "Kräuter": 12, "Sonstiges": 12,
}
# Richtwerte Einkoch-Haltbarkeit in Monaten (Standard 12 = 1 Jahr)
EINKOCH_RICHTWERT = {
    "Marmelade/Gelee": 24, "Kompott/Obst": 12, "Gemüse": 12, "Suppe/Eintopf": 12,
    "Sauce/Pesto": 12, "Fleisch/Wurst": 12, "Sonstiges": 12,
}
HERKUNFT_OPTIONEN = ["Garten", "Reste", "Selbstgemacht", "Eingekauft"]

# ── Mengen, Packungsinhalt & Vorrat-Abgleich ───────────────────────────────────

# Auswahl für "Inhalt pro Einheit" (z.B. 1 Packung à 500 g)
INHALT_EINHEITEN = ["g", "kg", "ml", "l", "Stück"]

# Vergleichs-Basis: Masse → g, Volumen → ml, Anzahl → Stück (Faktor = Basis je Einheit)
_EINHEIT_BASIS = {
    "mg": ("g", 0.001), "g": ("g", 1.0), "gr": ("g", 1.0), "gramm": ("g", 1.0),
    "kg": ("g", 1000.0), "kilo": ("g", 1000.0), "kilogramm": ("g", 1000.0), "pfund": ("g", 500.0),
    "ml": ("ml", 1.0), "milliliter": ("ml", 1.0), "cl": ("ml", 10.0), "dl": ("ml", 100.0),
    "l": ("ml", 1000.0), "ltr": ("ml", 1000.0), "liter": ("ml", 1000.0),
    "stück": ("stück", 1.0), "stueck": ("stück", 1.0), "stk": ("stück", 1.0), "st": ("stück", 1.0),
}
# Gleichbedeutende Schreibweisen von Behältern (Mehrzahl, Abkürzungen)
_EINHEIT_ALIAS = {
    "pkg": "packung", "pck": "packung", "pckg": "packung", "pack": "packung", "päckchen": "packung",
    "packungen": "packung", "paket": "packung", "dosen": "dose", "flaschen": "flasche",
    "gläser": "glas", "tüten": "tüte", "scheiben": "scheibe", "zehen": "zehe",
    "esslöffel": "el", "essl": "el", "teelöffel": "tl", "teel": "tl",
}
# Kleine Mengen (Löffel, Gewürze): kein Mengenvergleich – vorhanden, sobald etwas da ist
_EINHEIT_KLEIN = {"el", "tl", "prise", "prisen", "msp", "messerspitze", "spritzer", "schuss",
                  "etwas", "nach geschmack", "handvoll", "tropfen", "tbsp", "tsp"}
# Löffelmaße (Näherung): werden in ml bzw. g umgerechnet, je nachdem, wie das Produkt gezählt
# wird (Öl in ml, Zucker in g) – dann mit echtem Mengenvergleich und Abbuchen.
# Ohne passendes Produkt bleiben sie „kleine Menge“.
_LOEFFEL = {"el": 15.0, "tbsp": 15.0, "tl": 5.0, "tsp": 5.0}

def einheit_schluessel(e):
    """Einheit vereinheitlicht für Vergleiche: 'Pkg.' → 'packung', 'Stück' → 'stück'."""
    e = unicodedata.normalize("NFC", str(e or "")).strip().rstrip(".").strip().lower()
    return _EINHEIT_ALIAS.get(e, e)

def einheit_basis(e):
    """(Basis, Faktor) für Masse/Volumen/Anzahl – z.B. 'kg' → ('g', 1000.0); sonst None."""
    return _EINHEIT_BASIS.get(einheit_schluessel(e))

def ist_masseinheit(e):
    """g, kg, ml, l … – dafür ergibt ein 'Inhalt pro Einheit' keinen Sinn."""
    b = einheit_basis(e)
    return bool(b) and b[0] in ("g", "ml")

@app.template_filter("zahl")
def zahl_de(x, stellen=1):
    """Zahl mit deutschem Komma, ohne überflüssige Nullen: 1.5 → '1,5', 2.0 → '2'."""
    try:
        r = round(float(x), stellen)
    except (TypeError, ValueError):
        return ""
    if r == int(r):
        return str(int(r))
    return f"{r:.{stellen}f}".rstrip("0").rstrip(".").replace(".", ",")

# Brüche für Stück, Löffel, Packungen … (umgerechnete Rezeptmengen): 1,5 Eier → '1½'
_BRUECHE = ((0.0, ""), (0.25, "¼"), (1 / 3, "⅓"), (0.5, "½"), (2 / 3, "⅔"), (0.75, "¾"), (1.0, ""))

@app.template_filter("menge")
def menge_anzeige(wert, einheit=""):
    """Rezeptmenge küchentauglich: g/ml ab 100 ganzzahlig (187,5 g → '188'), kg/l mit Komma,
    alles andere als Bruch (0,75 Packung → '¾', 2,25 Eier → '2¼'). 0 → '' (z.B. 'nach Geschmack')."""
    try:
        w = float(wert)
    except (TypeError, ValueError):
        return ""
    if not 0 < w < 1e9:  # auch nan/inf
        return ""
    b = einheit_basis(einheit)
    if b and b[0] in ("g", "ml"):
        if b[1] == 1.0:
            return str(int(math.floor(w + 0.5))) if w >= 100 else zahl_de(w, 1)
        return zahl_de(w, 2)
    if w >= 10:  # 12⅔ Stück wäre albern – ab 10 auf halbe runden
        w = math.floor(w * 2 + 0.5) / 2
    ganz = int(math.floor(w))
    rest = w - ganz
    wert_bruch, bruch = min(_BRUECHE, key=lambda x: abs(x[0] - rest))
    if wert_bruch == 1.0:
        ganz += 1
    if not ganz and not bruch:
        bruch = "¼"  # winzige Menge (0,1 Prise) – nicht als 0 zeigen
    return f"{ganz or ''}{bruch}"

@app.template_filter("preis")
def preis_text(x):
    """Preis mit Komma und mindestens 2 Stellen; kleine Preise (je g) genauer: 2.5 → '2,50', 0.0024 → '0,0024'."""
    if x is None:
        return ""
    text = f"{x:.2f}" if abs(x) >= 1 else f"{x:.6f}".rstrip("0")
    ganz, _, rest = text.partition(".")
    return f"{ganz},{rest.ljust(2, '0')}"

@app.template_filter("preis_je")
def preis_je(einheit):
    """Wofür der Preis am Produkt eingegeben wird: bei g/kg je kg, bei ml/l je l, sonst je Einheit."""
    return {"g": "kg", "ml": "l"}[einheit_basis(einheit)[0]] if ist_masseinheit(einheit) else (einheit or "Stück")

def preis_faktor(einheit):
    """Preis je kg/l = Preis je Einheit × Faktor (g → 1000, kg → 1, Packung → 1)."""
    return 1000 / einheit_basis(einheit)[1] if ist_masseinheit(einheit) else 1.0

@app.template_filter("produktpreis")
def produktpreis(p):
    """Preis des Produkts so, wie er eingegeben wird (je kg/l bzw. je Einheit), ohne Währung; '' = keiner."""
    return preis_text(round(p.preis * preis_faktor(p.einheit), 4)) if p and p.preis is not None else ""

@app.template_filter("betrag")
def betrag_text(x):
    """Geldbetrag mit Tausenderpunkt: 1234.5 → '1.234,50'."""
    return f"{x or 0:,.2f}".translate(str.maketrans(",.", ".,"))

def produkt_wert(p):
    """Gesamtpreis einer Produktzeile (Menge × Preis, auf Cent gerundet, damit Summen aufgehen); None = kein Preis.
    Eine angebrochene Packung zählt voll."""
    return round(max(0.0, p.menge or 0) * p.preis, 2) if p.preis is not None else None

def basis_text(wert, basis, label=None):
    """Menge lesbar: (1500, 'g') → '1,5 kg', (250, 'ml') → '250 ml', (3, 'packung', 'Packung') → '3 Packung'."""
    wert = max(0.0, float(wert or 0))
    if basis == "g":
        return f"{zahl_de(wert / 1000, 2)} kg" if wert >= 1000 else f"{zahl_de(wert, 0 if wert >= 10 else 1)} g"
    if basis == "ml":
        return f"{zahl_de(wert / 1000, 2)} l" if wert >= 1000 else f"{zahl_de(wert, 0 if wert >= 10 else 1)} ml"
    if basis == "stück":
        return f"{zahl_de(wert)} Stück"
    return f"{zahl_de(wert)} {label or basis}"

def inhalt_aus_formular(form, einheit):
    """(inhalt, inhalt_einheit) aus dem Produktformular. Bei g/kg/ml/l nicht nötig → (None, '')."""
    if ist_masseinheit(einheit):
        return None, ""
    roh = (form.get("inhalt") or "").strip().replace(",", ".")
    try:
        wert = float(roh)
    except ValueError:
        return None, ""
    if not (0 < wert < 1_000_000):  # schließt auch nan/inf aus
        return None, ""
    ie = (form.get("inhalt_einheit") or "g").strip()
    if ie not in INHALT_EINHEITEN:
        ie = "g"
    if ie == "Stück" and einheit_schluessel(einheit) == "stück":
        return None, ""  # "1 Stück à 1 Stück" ergibt keinen Sinn
    return round(wert, 3), ie

def produkt_bestaende(p, anbruch_prozent=None):
    """Bestand eines Produkt-Eintrags je Vergleichs-Einheit, z.B. 3 Packung à 500 g →
    {'packung': 3.0, 'g': 1500.0}. Ist eine Packung angebrochen (anbruch_prozent = Füllstand),
    zählt sie nur mit ihrem Rest. Auch Nullbestände liefern ihre Einheiten (mit 0)."""
    menge = max(0.0, float(p.menge or 0))
    if anbruch_prozent is not None and menge >= 1:
        menge = menge - 1 + max(0.0, min(100.0, float(anbruch_prozent))) / 100.0
    erg = {}
    eb = einheit_basis(p.einheit)
    if eb:
        erg[eb[0]] = menge * eb[1]
    else:
        erg[einheit_schluessel(p.einheit) or "stück"] = menge
    if p.inhalt and p.inhalt > 0:
        ib = einheit_basis(p.inhalt_einheit)
        if ib and ib[0] not in erg:
            erg[ib[0]] = menge * p.inhalt * ib[1]
    return erg

def produkt_inhalt_infos(p, anbruch_prozent=None):
    """Anzeige-Texte zum Packungsinhalt: ('à 500 g', '1,5 kg' gesamt, 'noch 300 g' in der offenen
    Packung). Leere Texte, wenn kein Inhalt gepflegt ist."""
    if not p.inhalt or p.inhalt <= 0 or ist_masseinheit(p.einheit):
        return "", "", ""
    ib = einheit_basis(p.inhalt_einheit)
    if not ib:
        return "", "", ""
    inhalt = f"à {zahl_de(p.inhalt, 2)} {p.inhalt_einheit}"
    gesamt = basis_text(produkt_bestaende(p, anbruch_prozent).get(ib[0], 0), ib[0])
    offen = ""
    if anbruch_prozent is not None and (p.menge or 0) >= 1:
        rest = p.inhalt * ib[1] * max(0.0, min(100.0, float(anbruch_prozent))) / 100.0
        offen = "noch " + basis_text(rest, ib[0])
    return inhalt, gesamt, offen

def anbruch_prozente():
    """{produkt_id: Füllstand in %} aller angebrochenen Produkte (Raw-SQL-Spalten)."""
    try:
        with db.engine.connect() as conn:
            rows = conn.execute(db.text(
                "SELECT id, angebrochen_prozent FROM produkt WHERE angebrochen=1")).fetchall()
        return {r[0]: (100.0 if r[1] is None else float(r[1])) for r in rows}
    except Exception:
        return {}

def _norm_text(t):
    """Klein, NFC, ß → ss – Grundlage für alle Namensvergleiche."""
    return unicodedata.normalize("NFC", str(t or "")).lower().replace("ß", "ss")

# Wörter ohne Aussagekraft für den Namensvergleich (Zustand, Größe, Farbe, Füllwörter)
_ZUTAT_FUELLWOERTER = {_norm_text(w) for w in """
    und oder mit ohne von vom zum zur für aus nach belieben etwas ca evtl eventuell optional bio tk
    der die das den dem ein eine einer
    frisch frische frischer frisches gehackt gehackte gehackter gerieben geriebene geriebener
    gemahlen gemahlene gemahlener getrocknet getrocknete getrockneter geschält geschälte
    gewürfelt gewürfelte tiefgekühlt tiefgekühlte passiert passierte geschmolzen geschmolzene
    groß große großer kleine kleiner klein mittelgroß mittelgroße
    rot rote roter grün grüne grüner gelb gelbe gelber weiß weiße weißer schwarz schwarze schwarzer
    fein feine feiner grob grobe grober reif reife weich weiche
    kalt kalte kaltes warm warme warmes heiß heiße heißes lauwarm lauwarme lauwarmes zimmerwarm zimmerwarme
    stück stücke scheibe scheiben prise el tl msp dose dosen packung päckchen becher glas bund zehe zehen
    braten kochen garnieren bestreuen servieren""".split()}

# Regionale Varianten und unregelmäßige Formen – je Gruppe gleichbedeutend
_ZUTAT_SYNONYME = [
    ("hackfleisch", "gehacktes", "hack"), ("möhre", "karotte", "mohrrübe"), ("ei", "eier"),
    ("apfel", "äpfel"), ("brötchen", "semmel", "schrippe"), ("lauch", "porree"),
    ("quark", "topfen"), ("kartoffel", "erdapfel"), ("tomate", "paradeiser"),
    ("blumenkohl", "karfiol"), ("aprikose", "marille"), ("pflaume", "zwetschge", "zwetschke"),
    ("weißkohl", "weißkraut"), ("rotkohl", "rotkraut", "blaukraut"), ("puderzucker", "staubzucker"),
    ("paprika", "paprikaschote"), ("knoblauch", "knoblauchzehe"),
    ("frühlingszwiebel", "lauchzwiebel"), ("speisestärke", "maisstärke"),
]
# Kurze Grundwörter, die trotzdem als Wortende zählen (Olivenöl → Öl)
_KURZE_GRUNDWOERTER = {"öl"}
# Neutrale Vorsilben: "Weizen|mehl" ist Mehl, "Schlag|sahne" ist Sahne → sicherer Treffer.
# Andere Zusammensetzungen (Kokos|milch, Erdnuss|butter) gelten nur als "unsicher".
_NEUTRALE_VORSILBEN = {_norm_text(w) for w in """
    rinder rind schweine schwein kalbs kalb lamm puten hähnchen hühner huhn geflügel wild
    weizen dinkel roggen vollkorn voll fett mager halbfett fettarm schlag koch sprüh
    oliven raps sonnenblumen speise pflanzen meer jod haushalts kristall rohr fein
    gemüse fleisch tiefkühl dosen kirsch cherry strauch rispen salat brat back""".split()}

def _stamm_roh(w):
    """Sehr einfache Mehrzahl-/Endungs-Kürzung: Zwiebeln → zwiebel, Tomaten/Tomate → tomat."""
    for suf in ("en", "er", "n", "e", "s"):
        if w.endswith(suf) and len(w) - len(suf) >= 4:
            return w[:-len(suf)]
    return w

_SYN_KANON, _SYN_VARIANTEN = {}, {}
for _gruppe in _ZUTAT_SYNONYME:
    _st = [_stamm_roh(_norm_text(w)) for w in _gruppe]
    for _s in _st:
        _SYN_KANON[_s] = _st[0]
    _SYN_VARIANTEN[_st[0]] = set(_st)

def _stamm(w):
    s = _stamm_roh(w)
    return _SYN_KANON.get(s, s)

def _zutat_woerter(text):
    """Aussagekräftige Wörter eines Zutaten-/Produktnamens – ohne Klammern und Zusätze nach Komma:
    'Mehl (Type 405)' → ['mehl'], 'Paprika, rot' → ['paprika']."""
    t = re.sub(r"\([^)]*\)", " ", _norm_text(text)).split(",")[0]
    return [w for w in re.findall(r"[a-zäöü]+", t) if w not in _ZUTAT_FUELLWOERTER and len(w) >= 2]

@lru_cache(maxsize=4096)
def _staemme(text):
    return tuple(_stamm(w) for w in _zutat_woerter(text))

# Immer vorhanden (Leitungswasser) – wird nicht als fehlend gemeldet
_IMMER_DA = {_stamm(w) for w in ("wasser", "leitungswasser", "eiswasser")}

def zutat_begriff(name):
    """Schlüssel für gemerkte Zuordnungen: 'Hackfleisch, gemischt' → 'hackfleisch'."""
    w = _zutat_woerter(name)
    return (" ".join(w) if w else _norm_text(name).strip())[:100]

def _wort_score(a, b):
    """3 = gleich/Synonym, 2 = gleiches Grundwort mit neutraler Vorsilbe (Schlag|sahne ↔ Sahne),
    1 = anderes zusammengesetztes Wort (Kokos|milch ↔ Milch) – nur ein unsicherer Vorschlag."""
    if a == b:
        return 3
    best = 0
    for x in _SYN_VARIANTEN.get(a, (a,)):
        for y in _SYN_VARIANTEN.get(b, (b,)):
            if x == y:
                return 3
            kurz, lang = (x, y) if len(x) <= len(y) else (y, x)
            if (len(kurz) >= 4 or kurz in _KURZE_GRUNDWOERTER) and lang.endswith(kurz):
                best = max(best, 2 if lang[:-len(kurz)] in _NEUTRALE_VORSILBEN else 1)
    return best

def _name_score(zutat_staemme, produkt_staemme):
    """Bester Treffer über alle Wortpaare (3/2 sicher, 1 unsicher). Auch 1, wenn das Produkt die
    Zutat am Wortanfang enthält (Tomaten → Tomatenmark) – das ist meist etwas anderes."""
    best = 0
    for a in zutat_staemme:
        for b in produkt_staemme:
            s = _wort_score(a, b)
            if not s and len(a) >= 4 and a in b:
                s = 1
            if s > best:
                best = s
    return best

def _produkt_index(produkte):
    """Produkte nach Namen gruppiert (gleicher Name an mehreren Lagerorten = eine Gruppe)."""
    index = {}
    for p in produkte:
        name = (p.name or "").strip()
        if not name:
            continue
        g = index.setdefault(_norm_text(name), {"name": name, "zeilen": [], "staemme": _staemme(name)})
        g["zeilen"].append(p)
    return index

def zuordnungen_laden():
    return {z.begriff: (z.produkt_name or "") for z in ZutatZuordnung.query.all()}

def produkt_fuer_zutat(zutat_name, index, zuordnungen):
    """Passende Produktgruppe zu einer Zutat → (gruppe | None, art).
    art: 'zuordnung' (gemerkt), 'auto' (sicherer Namenstreffer), 'unsicher' (nur ähnlich –
    z.B. Kokosmilch ↔ Milch), 'ignoriert' (gemerkt: nicht prüfen), 'immer' (Leitungswasser)
    oder '' (nichts gefunden)."""
    begriff = zutat_begriff(zutat_name)
    if begriff in zuordnungen:
        ziel = zuordnungen[begriff].strip()
        if not ziel:
            return None, "ignoriert"
        return index.get(_norm_text(ziel)) or {"name": ziel, "zeilen": [], "staemme": ()}, "zuordnung"
    staemme = _staemme(zutat_name)
    if not staemme:
        return None, ""
    if all(s in _IMMER_DA for s in staemme):
        return None, "immer"
    beste, beste_rang = None, None
    for key in sorted(index):
        g = index[key]
        score = _name_score(staemme, g["staemme"])
        if not score:
            continue
        hat_bestand = any((p.menge or 0) > 0 for p in g["zeilen"])
        rang = (score, hat_bestand, -len(g["name"]))
        if beste_rang is None or rang > beste_rang:
            beste, beste_rang = g, rang
    if not beste:
        return None, ""
    return beste, ("auto" if beste_rang[0] >= 2 else "unsicher")

def zutat_bedarf(z, faktor=1.0):
    """(Vergleichs-Einheit, Menge darin, kleine_menge?) einer Rezept-Zutat."""
    menge = max(0.0, float(z.menge or 0)) * faktor
    k = einheit_schluessel(z.einheit)
    if k in _EINHEIT_KLEIN:
        return k, menge, True
    b = _EINHEIT_BASIS.get(k)
    if b:
        return b[0], menge * b[1], False
    return (k or "stück"), menge, False

def _einheit_label(zeilen, schl):
    """Anzeigename eines Behälter-Schlüssels ('packung' → 'Packung') aus den Produktzeilen."""
    for p in zeilen:
        if einheit_schluessel(p.einheit) == schl:
            return p.einheit
    return None

def _menge_text(zeilen, schl, wert, label, anbruch):
    """Bestand für die Anzeige. Behälter ohne Inhalt: '2 Packung + 1 angebrochene' statt
    '2,4 Packung' – vom offenen Rest kennt man dann nur den Füllstand."""
    if schl in ("g", "ml", "stück"):
        return basis_text(wert, schl, label)
    label = label or schl
    passend = [p for p in zeilen if (einheit_schluessel(p.einheit) or "stück") == schl]
    menge = sum(max(0.0, float(p.menge or 0)) for p in passend)
    offen = sum(1 for p in passend if p.id in anbruch and (p.menge or 0) >= 1)
    if not offen:
        return f"{zahl_de(menge)} {label}"
    voll = menge - offen
    if voll <= 1e-9:
        return f"{offen} angebrochene {label}"
    return f"{zahl_de(voll)} {label} + {offen} angebrochene"

def einkauf_runden(menge, einheit):
    """Menge für die Einkaufsliste: g/kg/ml/l genau (2 Stellen), Stück/Packung/Dose … ganz aufgerundet –
    umgerechnete Rezepte ergeben sonst 3,5 Eier."""
    b = einheit_basis(einheit)
    if b and b[0] in ("g", "ml"):
        return round(menge, 2) or 1
    return max(1, math.ceil(menge - 1e-6))

def _einkauf_menge(zeilen, schl, fehl):
    """Fehlmenge in der Einheit des Produkts → (Name, Menge, Einheit); Packungen/Dosen aufgerundet.
    Zeilen mit Packungsinhalt zuerst – gekauft werden ganze Packungen."""
    for p in sorted(zeilen, key=lambda p: not (p.inhalt and p.inhalt > 0)):
        eb = einheit_basis(p.einheit)
        if eb and eb[0] == schl:
            return p.name.strip(), einkauf_runden(fehl / eb[1], p.einheit), p.einheit
        if not eb and (einheit_schluessel(p.einheit) or "stück") == schl:
            return p.name.strip(), max(1, math.ceil(fehl - 1e-6)), p.einheit or "Stück"
        if p.inhalt and p.inhalt > 0:
            ib = einheit_basis(p.inhalt_einheit)
            if ib and ib[0] == schl:
                return p.name.strip(), max(1, math.ceil(fehl / (p.inhalt * ib[1]) - 1e-6)), p.einheit
    return None

def rezept_abgleich(rezept, faktor=1.0, produkte=None):
    """Vergleicht die Zutaten eines Rezepts mit dem Vorrat.
    Rechnet Einheiten um (g/kg, ml/l, Packung → Inhalt), zählt alle Lagerorte eines Produkts
    zusammen und summiert den Bedarf, wenn mehrere Zutaten dasselbe Produkt brauchen
    (Butter für Teig + Füllung). Liefert je Zutat ein dict mit status ok|wenig|fehlt|da|ignoriert,
    Anzeigetexten und 'einkauf' = (Name, Menge, Einheit) für die Einkaufsliste oder None."""
    if produkte is None:
        produkte = Produkt.query.all()
    index = _produkt_index(produkte)
    zuordnungen = zuordnungen_laden()
    anbruch = anbruch_prozente()

    eintraege = []
    for z in rezept.zutaten:
        gruppe, art = produkt_fuer_zutat(z.name, index, zuordnungen)
        schl, bedarf, klein = zutat_bedarf(z, faktor)
        zeilen = gruppe["zeilen"] if gruppe else []
        bestand = {}
        for p in zeilen:
            for k, v in produkt_bestaende(p, anbruch.get(p.id)).items():
                bestand[k] = bestand.get(k, 0.0) + v
        if klein and schl in _LOEFFEL:
            # Löffelmaß in die Einheit des Produkts: 2 EL Öl → 30 ml, 1 TL Zucker → 5 g
            basis = "ml" if "ml" in bestand else ("g" if "g" in bestand else None)
            if basis:
                schl, bedarf, klein = basis, bedarf * _LOEFFEL[schl], False
        eintraege.append({"zutat": z, "gruppe": gruppe, "art": art, "schl": schl,
                          "bedarf": bedarf, "klein": klein, "zeilen": zeilen, "bestand": bestand})

    # Mehrere Zutaten → dasselbe Produkt: Bedarf zusammenzählen (nur sichere Treffer)
    summe = {}
    for e in eintraege:
        if e["zeilen"] and not e["klein"] and e["schl"] in e["bestand"] and e["art"] != "unsicher":
            k = (_norm_text(e["gruppe"]["name"]), e["schl"])
            summe[k] = summe.get(k, 0.0) + e["bedarf"]

    ergebnis = []
    gruppen_einkauf = {}  # je fehlendem Produkt genau ein Einkaufsposten (am ersten Eintrag)
    for e in eintraege:
        z, zeilen, bestand, schl, art = e["zutat"], e["zeilen"], e["bestand"], e["schl"], e["art"]
        name = e["gruppe"]["name"] if e["gruppe"] else ""
        hat_etwas = any(v > 1e-9 for v in bestand.values())
        status, text, hinweis, einkauf = "fehlt", "", "", None
        rezept_posten = (z.name.strip(), einkauf_runden(max(0.0, float(z.menge or 0)) * faktor, z.einheit),
                         z.einheit or "Stück")
        if art in ("ignoriert", "immer"):
            status = "ignoriert"
            text = "wird nicht geprüft" if art == "ignoriert" else "aus der Leitung"
        elif not zeilen:
            text = f"{name}: nicht mehr im Vorrat" if name else "nicht im Vorrat"
            einkauf = rezept_posten
        else:
            if not e["klein"] and schl in bestand:
                label = _einheit_label(zeilen, schl)
                noetig = e["bedarf"] if art == "unsicher" else summe[(_norm_text(name), schl)]
                da = bestand[schl]
                menge_txt = _menge_text(zeilen, schl, da, label, anbruch)
                if da >= noetig - 1e-6:
                    status = "ok"
                elif da > 1e-9:
                    status = "wenig"
                if noetig > e["bedarf"] + 1e-6:
                    hinweis = f"mit anderen Zutaten zusammen {basis_text(noetig, schl, label)} nötig"
            else:
                # Kleine Menge (EL, Prise) oder Einheiten nicht vergleichbar (400 g ↔ Dose ohne Inhalt)
                p0 = zeilen[0]
                eb0 = einheit_basis(p0.einheit)
                k0 = eb0[0] if eb0 else (einheit_schluessel(p0.einheit) or "stück")
                menge_txt = _menge_text(zeilen, k0, bestand.get(k0, 0), p0.einheit, anbruch)
                if hat_etwas:
                    status = "da"
                if not e["klein"] and schl in ("g", "ml") and not eb0 and not (p0.inhalt and p0.inhalt > 0):
                    hinweis = f"Tipp: beim Produkt „Inhalt pro {p0.einheit}“ eintragen"
            if status == "fehlt":
                text = f"{name}: aufgebraucht"
            elif e["klein"]:
                text = f"{name}: vorhanden"
            elif status == "wenig":
                text = f"{name}: nur {menge_txt} da"
            else:
                text = f"{name}: {menge_txt} da"
            if art == "unsicher":
                # Nur ähnlicher Name (Kokosmilch ↔ Milch): nicht darauf verlassen → einkaufen
                status = "unsicher"
                text = f"vielleicht {name}? ({menge_txt + ' da' if hat_etwas else 'aufgebraucht'})"
                hinweis = "Passt das? Mit 🔗 bestätigen oder anderes Produkt wählen"
                einkauf = rezept_posten
            elif status in ("fehlt", "wenig"):
                gk = _norm_text(name)
                ge = gruppen_einkauf.setdefault(gk, {"index": len(ergebnis), "name": name,
                                                     "zeilen": zeilen, "fehl": None})
                if not e["klein"] and schl in bestand and ge["fehl"] is None:
                    ge["fehl"] = (schl, summe[(gk, schl)] - bestand[schl])
        mit_bestand = sum(1 for p in zeilen if (p.menge or 0) > 0)
        if mit_bestand > 1 and art != "unsicher":
            hinweis = (hinweis + " · " if hinweis else "") + f"an {mit_bestand} Lagerorten"
        if art in ("zuordnung", "unsicher"):
            auswahl = name  # unsicher: Vorschlag vorausgewählt → Speichern bestätigt ihn
        elif art == "ignoriert":
            auswahl = "__ignorieren__"
        else:
            auswahl = "__auto__"
        ergebnis.append({
            "zutat": z,
            "menge": max(0.0, float(z.menge or 0)) * faktor,  # nach Portionen umgerechnet
            "vorrat": zeilen[0] if zeilen else None,
            "vorhanden": status in ("ok", "da", "ignoriert"),
            "status": status,
            "text": text,
            "hinweis": hinweis,
            "produkt_id": zeilen[0].id if zeilen else None,
            "begriff": zutat_begriff(z.name),
            "zugeordnet": art in ("zuordnung", "ignoriert"),
            "auswahl": auswahl,
            "einkauf": einkauf,
            # Rohdaten fürs Abbuchen (koch_abbuchung)
            "art": art, "produkt_name": name, "zeilen": zeilen,
            "schl": schl, "bedarf": e["bedarf"], "klein": e["klein"],
        })
    # Fehlende Produkte: Fehlmenge in Produkt-Einheit (Packungen aufgerundet), sonst 1 Einheit
    for ge in gruppen_einkauf.values():
        einkauf = _einkauf_menge(ge["zeilen"], *ge["fehl"]) if ge["fehl"] else None
        if not einkauf:
            p0 = ge["zeilen"][0]
            einkauf = (ge["name"], 1, p0.einheit or "Stück")
        ergebnis[ge["index"]]["einkauf"] = einkauf
    return ergebnis

def rezepte_mit_produkt(p):
    """Rezepte, deren Zutaten (laut Abgleich) dieses Produkt verwenden."""
    index = _produkt_index(Produkt.query.all())
    zuordnungen = zuordnungen_laden()
    mein_key = _norm_text((p.name or "").strip())
    meine = index.get(mein_key)
    if not meine:
        return []
    treffer = []
    for r in Rezept.query.order_by(Rezept.name).all():
        for z in r.zutaten:
            # Schnellfilter: nur Zutaten, die überhaupt zu diesem Produkt passen könnten
            if zutat_begriff(z.name) not in zuordnungen and not _name_score(_staemme(z.name), meine["staemme"]):
                continue
            g, art = produkt_fuer_zutat(z.name, index, zuordnungen)
            if g and art in ("auto", "zuordnung") and _norm_text(g["name"]) == mein_key:
                treffer.append(r)
                break
    return treffer

def posten_zusammenfassen(posten):
    """Gleiche Einkaufsposten (Name + Einheit) zusammenzählen: [(Name, Menge, Einheit), …]."""
    erg = {}
    for name, menge, einheit in posten:
        k = (name.lower(), (einheit or "").lower())
        if k in erg:
            erg[k][1] = round(erg[k][1] + menge, 2)
        else:
            erg[k] = [name, menge, einheit]
    return [tuple(v) for v in erg.values()]

# ── „🍳 Gekocht“: Zutaten aus dem Vorrat abbuchen ──────────────────────────────

def _einheit_groesse(p, schl):
    """Wie viel der Vergleichs-Einheit schl in EINER Einheit des Produkts steckt:
    1 kg → 1000 (g), 1 Packung à 500 g → 500 (g), 1 Packung → 1 (packung). None = nicht umrechenbar."""
    eb = einheit_basis(p.einheit)
    if eb:
        if eb[0] == schl:
            return eb[1]
    elif (einheit_schluessel(p.einheit) or "stück") == schl:
        return 1.0
    if p.inhalt and p.inhalt > 0:
        ib = einheit_basis(p.inhalt_einheit)
        if ib and ib[0] == schl:
            return p.inhalt * ib[1]
    return None

def _zeile_einheiten(s):
    """Bestand eines Zeilen-Stands in Produkt-Einheiten – wie produkt_bestaende():
    eine angebrochene Packung zählt nur mit ihrem Rest."""
    if s["offen"] and s["menge"] >= 1:
        return s["menge"] - 1 + s["prozent"] / 100.0
    return s["menge"]

def _zeile_neu(s, einheiten, teilbar):
    """Neuer Bestand (in Produkt-Einheiten) → (menge, angebrochen, prozent) wie in der Datenbank.
    Packung/Dose/Stück bleiben ganz, der Rest steckt in der angebrochenen Packung
    (3 Packung − ¼ → 2 Packung + 1 angebrochene mit 75 %); g/kg/ml/l werden einfach weniger."""
    if einheiten <= 1e-6:
        return 0.0, False, 100
    if teilbar:
        if s["offen"]:  # Anbruch-Markierung behalten, solange die Rechnung aufgeht
            menge = einheiten + 1 - s["prozent"] / 100.0
            if menge >= 1:
                return round(menge, 3), True, s["prozent"]
        return round(einheiten, 3), False, 100
    voll = math.floor(einheiten + 1e-6)
    prozent = int(round((einheiten - voll) * 100))
    if prozent <= 0:
        return float(voll), False, 100
    if prozent >= 100:  # weniger als 1 % entnommen – die Packung ist trotzdem offen
        return float(voll + 1), True, (s["prozent"] if s["offen"] else 99)
    return float(voll + 1), True, prozent

def _nicht_umrechenbar_text(z, zeilen):
    """Warum eine Zutat nicht automatisch abgebucht wird – mit Tipp, wenn der Packungsinhalt fehlt."""
    p0 = zeilen[0]
    k = einheit_schluessel(z.einheit)
    basis = "g" if k in _LOEFFEL else (einheit_basis(z.einheit) or ("",))[0]
    if basis in ("g", "ml") and not ist_masseinheit(p0.einheit) and not (p0.inhalt and p0.inhalt > 0):
        return f"bei „{p0.name.strip()}“ fehlt „Inhalt pro {p0.einheit or 'Stück'}“"
    return f"{z.einheit or 'Stück'} ↔ {p0.einheit or 'Stück'} nicht umrechenbar"

def koch_abbuchung(rezept, faktor=1.0, ohne=frozenset()):
    """Plant „🍳 Gekocht“: was wird aus dem Vorrat abgebucht? Grundlage ist rezept_abgleich() –
    dieselbe Produktzuordnung und Einheiten-Umrechnung wie auf der Rezeptseite. Schreibt nichts.
    ohne = IDs der Rezept-Zutaten, die in der Vorschau abgewählt wurden.
    Liefert {posten, aenderungen, einkauf}:
      posten: je Zutat ein dict (nur einfache Werte) mit status
              abbuchen | teilweise | fehlt | pruefen | klein | ignoriert | abgewaehlt
      aenderungen: {produkt_id: (menge, angebrochen, prozent)} – neuer Stand
      einkauf: [(Name, Menge, Einheit)] für Fehlendes und den Rest bei „zu wenig“
    Reihenfolge je Produkt: erst die angebrochene Packung, dann frühestes MHD."""
    produkte = Produkt.query.all()
    anbruch = anbruch_prozente()
    stand = {}  # Arbeitsstand je Produktzeile – mehrere Zutaten können dasselbe Produkt brauchen

    def zeile(p):
        if p.id not in stand:
            stand[p.id] = {"menge": max(0.0, float(p.menge or 0)), "offen": p.id in anbruch,
                           "prozent": anbruch.get(p.id, 100.0)}
        return stand[p.id]

    def rang(p):
        return (p.id not in anbruch, p.mhd is None, p.mhd or date.max, p.id)

    posten, fehl, fehl_zeilen, leer_gruppen, einkauf = [], {}, {}, {}, []
    for a in rezept_abgleich(rezept, faktor, produkte=produkte):
        z, zeilen, schl, name = a["zutat"], a["zeilen"], a["schl"], a["produkt_name"]
        gk = _norm_text(name)
        e = {"id": z.id, "name": z.name, "produkt": name, "produkt_id": a["produkt_id"], "orte": [],
             "menge_text": f"{menge_anzeige(a['menge'], z.einheit)} {z.einheit or ''}".strip(),
             "status": "", "text": "", "genommen_text": "", "fehl_text": "", "noch_text": "", "loeffel_text": ""}
        posten.append(e)
        if a["art"] in ("ignoriert", "immer"):
            e.update(status="ignoriert", text=a["text"])
            continue
        if not zeilen:
            e.update(status="fehlt", text=a["text"])
            einkauf.append(a["einkauf"])
            continue
        if a["art"] == "unsicher":
            e.update(status="fehlt", text=f"nur ähnlich: {name}? – mit 🔗 zuordnen")
            einkauf.append(a["einkauf"])
            continue
        nutzbar = [(p, g) for p, g in ((p, _einheit_groesse(p, schl)) for p in zeilen) if g]
        if a["klein"] or not nutzbar or a["bedarf"] <= 1e-9:
            if a["status"] == "fehlt":  # nichts mehr da
                e.update(status="fehlt", text=f"{name}: aufgebraucht")
                leer_gruppen.setdefault(gk, zeilen)
            elif a["bedarf"] <= 1e-9 or (a["klein"] and einheit_schluessel(z.einheit) not in _LOEFFEL):
                e.update(status="klein", text="kleine Menge – nicht abgebucht")
            else:
                e.update(status="pruefen", text=_nicht_umrechenbar_text(z, zeilen))
            continue
        if z.id in ohne:
            e.update(status="abgewaehlt", text="abgewählt – nicht abgebucht")
            continue
        if einheit_schluessel(z.einheit) in _LOEFFEL:
            e["loeffel_text"] = "≈ " + basis_text(a["bedarf"], schl)
        rest = a["bedarf"]
        for p, groesse in sorted(nutzbar, key=lambda pg: rang(pg[0])):
            if rest <= 1e-9:
                break
            s = zeile(p)
            einheiten = _zeile_einheiten(s)
            if einheiten * groesse <= 1e-9:
                continue
            nimm = min(einheiten * groesse, rest)
            s["menge"], s["offen"], s["prozent"] = _zeile_neu(s, einheiten - nimm / groesse,
                                                              ist_masseinheit(p.einheit))
            rest -= nimm
            if p.lagerort and p.lagerort not in e["orte"]:
                e["orte"].append(p.lagerort)
        label = _einheit_label(zeilen, schl)
        genommen = a["bedarf"] - rest
        e["genommen_text"] = basis_text(genommen, schl, label)
        e["_rest"] = (zeilen, schl, label)
        if rest <= 1e-6:
            e["status"] = "abbuchen"
            continue
        e["fehl_text"] = basis_text(rest, schl, label)
        e["status"] = "teilweise" if genommen > 1e-9 else "fehlt"
        if e["status"] == "fehlt":
            e["text"] = f"{name}: aufgebraucht"
        fehl[(gk, schl)] = fehl.get((gk, schl), 0.0) + rest
        fehl_zeilen[gk] = zeilen

    # Was danach noch da ist (nach allen Zutaten, die dasselbe Produkt brauchen)
    for e in posten:
        zeilen, schl, label = e.pop("_rest", (None, None, None))
        if not zeilen:
            continue
        if schl in ("g", "ml", "stück"):
            gesamt = sum(_zeile_einheiten(zeile(p)) * (_einheit_groesse(p, schl) or 0) for p in zeilen)
            e["noch_text"] = "noch " + basis_text(gesamt, schl, label)
        else:  # Behälter: ganze Packungen + angebrochene zeigen
            voll, offen = 0.0, []
            for p in zeilen:
                if (einheit_schluessel(p.einheit) or "stück") != schl:
                    continue
                s = zeile(p)
                if s["offen"] and s["menge"] >= 1:
                    voll += s["menge"] - 1
                    offen.append(s["prozent"])
                else:
                    voll += s["menge"]
            e["noch_text"] = f"noch {zahl_de(voll, 2)} {label or schl}"
            if len(offen) == 1:
                e["noch_text"] += f" + 1 angebrochene ({int(round(offen[0]))} %)"
            elif offen:
                e["noch_text"] += f" + {len(offen)} angebrochene"

    # Einkauf: Fehlmenge in Produkt-Einheit (Packungen aufgerundet), sonst 1 Einheit
    for (gk, schl), menge in fehl.items():
        p0 = fehl_zeilen[gk][0]
        einkauf.append(_einkauf_menge(fehl_zeilen[gk], schl, menge)
                       or (p0.name.strip(), 1, p0.einheit or "Stück"))
    for gk, zeilen in leer_gruppen.items():
        if gk not in fehl_zeilen:
            einkauf.append((zeilen[0].name.strip(), 1, zeilen[0].einheit or "Stück"))

    aenderungen = {}
    for p in produkte:
        s = stand.get(p.id)
        if not s:
            continue
        neu = (s["menge"], 1 if s["offen"] else 0, int(round(s["prozent"])))
        alt = (max(0.0, float(p.menge or 0)), 1 if p.id in anbruch else 0, int(round(anbruch.get(p.id, 100.0))))
        if neu != alt:
            aenderungen[p.id] = neu
    return {"posten": posten, "aenderungen": aenderungen, "einkauf": posten_zusammenfassen(einkauf)}

def koch_abbuchung_speichern(rezept, plan):
    """Schreibt die geplanten Bestände und zählt das Rezept als gekocht (ein Commit).
    Liefert die Daten fürs Rückgängigmachen: {produkte: {id: (vorher, nachher)}, rezept: (vorher, nachher)}."""
    produkte = {}
    for pid, nachher in plan["aenderungen"].items():
        row = db.session.execute(db.text(
            "SELECT menge, angebrochen, angebrochen_prozent FROM produkt WHERE id=:id"), {"id": pid}).fetchone()
        if not row:
            continue
        vorher = (float(row[0] or 0), int(row[1] or 0), row[2])
        db.session.execute(db.text(
            "UPDATE produkt SET menge=:m, angebrochen=:a, angebrochen_prozent=:p WHERE id=:id"),
            {"m": nachher[0], "a": nachher[1], "p": nachher[2], "id": pid})
        produkte[pid] = (vorher, nachher)
    r_vorher = (rezept.zuletzt_gekocht, rezept.koch_zaehler or 0)
    rezept.zuletzt_gekocht = date.today()
    rezept.koch_zaehler = (rezept.koch_zaehler or 0) + 1
    db.session.commit()
    return {"produkte": produkte, "rezept": (r_vorher, (rezept.zuletzt_gekocht, rezept.koch_zaehler))}

def koch_abbuchung_zuruecknehmen(rezept, undo):
    """Macht „Gekocht“ rückgängig – aber nur bei Produkten, die seitdem nicht anders geändert
    wurden (sonst würde eine spätere Änderung überschrieben). Liefert die Zahl übersprungener Produkte."""
    uebersprungen = 0
    for pid, (vorher, nachher) in undo["produkte"].items():
        row = db.session.execute(db.text(
            "SELECT menge, angebrochen, angebrochen_prozent FROM produkt WHERE id=:id"), {"id": pid}).fetchone()
        if (not row or abs(float(row[0] or 0) - nachher[0]) > 1e-6 or int(row[1] or 0) != nachher[1]
                or (nachher[1] and row[2] != nachher[2])):
            uebersprungen += 1
            continue
        db.session.execute(db.text(
            "UPDATE produkt SET menge=:m, angebrochen=:a, angebrochen_prozent=:p WHERE id=:id"),
            {"m": vorher[0], "a": vorher[1], "p": vorher[2], "id": pid})
    r_vorher, r_nachher = undo["rezept"]
    if (rezept.zuletzt_gekocht, rezept.koch_zaehler or 0) == r_nachher:
        rezept.zuletzt_gekocht, rezept.koch_zaehler = r_vorher
    db.session.commit()
    return uebersprungen

# Ergebnisse von „Gekocht“ für die Anzeige danach (Einkauf, Rückgängig) – nur im Speicher;
# nach einem Neustart der App ist die Ergebnis-Karte weg, der Vorrat bleibt natürlich gebucht.
_KOCH_ERGEBNISSE = {}
_KOCH_LOCK = threading.Lock()

def koch_ergebnis_merken(daten):
    token = secrets.token_urlsafe(9)
    with _KOCH_LOCK:
        _KOCH_ERGEBNISSE[token] = daten
        while len(_KOCH_ERGEBNISSE) > 30:
            _KOCH_ERGEBNISSE.pop(next(iter(_KOCH_ERGEBNISSE)))
    return token

def koch_ergebnis(token, rezept_id, entnehmen=False):
    with _KOCH_LOCK:
        erg = _KOCH_ERGEBNISSE.get(token or "")
        if not erg or erg["rezept_id"] != rezept_id:
            return None
        if entnehmen:
            _KOCH_ERGEBNISSE.pop(token, None)
        return erg

# ── Routen: Übersicht ──────────────────────────────────────────────────────────

def _gruppen_schluessel(p):
    """Gleiches Produkt mit anderem MHD liegt als eigene Zeile vor – zusammengehörig sind Name + Einheit
    (für Mindestmenge und Gesamtmenge, über alle Lagerorte)."""
    return ((p.name or "").strip().lower(), p.einheit or "")

def _zeilen_schluessel(p):
    """Zeilen, die die Übersicht zu einer zusammenfasst: gleiches Produkt am selben Lagerort mit gleicher
    Konservierung. Teilmengen an einem anderen Lagerort (Umlagern) und Eingefrorenes/Eingekochtes
    bleiben eigene Zeilen wie bisher. Braucht p.ist_eingefroren / p.ist_eingekocht (index())."""
    return _gruppen_schluessel(p) + ((p.lagerort or "").strip(), bool(getattr(p, "ist_eingefroren", False)),
                                     bool(getattr(p, "ist_eingekocht", False)))

def konserv_art():
    """{id: 'eingefroren' | 'eingekocht'} der markierten Produkte (die Spalten gibt es nur per Raw-SQL)."""
    try:
        with db.engine.connect() as conn:
            rows = conn.execute(db.text("SELECT id, eingefroren, eingekocht FROM produkt")).fetchall()
    except Exception:
        return {}
    return {r[0]: ("eingekocht" if r[2] else "eingefroren") for r in rows if r[1] or r[2]}

def gruppen_summen(produkte):
    """{Schlüssel: (Zeilen, Gesamtmenge, größte Mindestmenge)} über alle Zeilen desselben Produkts."""
    gruppen = {}
    for p in produkte:
        z, summe, mind = gruppen.get(_gruppen_schluessel(p), (0, 0.0, 0.0))
        gruppen[_gruppen_schluessel(p)] = (z + 1, summe + (p.menge or 0), max(mind, p.mindestmenge or 0))
    return gruppen

def unter_mindest_gruppen(produkte):
    """Produkte unter Mindestmenge – je Produkt (nicht je MHD-Zeile) verglichen, ein Eintrag je Produkt.
    p.gruppe_menge = Gesamtmenge aller Zeilen."""
    gruppen, gesehen, ergebnis = gruppen_summen(produkte), set(), []
    for p in sorted(produkte, key=lambda q: -(q.mindestmenge or 0)):
        k = _gruppen_schluessel(p)
        if k in gesehen:
            continue
        gesehen.add(k)
        _, summe, mind = gruppen[k]
        if summe < mind:
            p.gruppe_menge = summe
            ergebnis.append(p)
    return ergebnis

def produkt_zeile_kopieren(p, mhd, lagerort):
    """Neue Zeile desselben Produkts mit anderem MHD oder Lagerort (Menge 0) – ohne Commit."""
    neu = Produkt(name=p.name, menge=0, einheit=p.einheit, mindestmenge=0, lagerort=lagerort,
                  kategorie=p.kategorie, mhd=mhd, notiz=p.notiz, barcode=p.barcode, kcal=p.kcal,
                  eiweiss=p.eiweiss, fett=p.fett, kohlenhydrate=p.kohlenhydrate,
                  inhalt=p.inhalt, inhalt_einheit=p.inhalt_einheit, preis=p.preis, liste_id=p.liste_id)
    db.session.add(neu)
    db.session.flush()
    if p.bild:
        try:
            ext = p.bild.rsplit(".", 1)[-1]
            bild = f"produkt_{neu.id}.{ext}"
            shutil.copyfile(os.path.join(BILDER_DIR, p.bild), os.path.join(BILDER_DIR, bild))
            neu.bild = bild
        except OSError:
            pass  # Bild ist optional
    db.session.execute(db.text("UPDATE produkt SET gebinde=(SELECT gebinde FROM produkt WHERE id=:alt) WHERE id=:neu"),
                       {"alt": p.id, "neu": neu.id})
    barcodes_setzen(neu, barcodes_von(neu))
    return neu

def produkt_zeile_fuer_mhd(p, mhd):
    """Neue Zeile desselben Produkts für Packungen mit anderem MHD (Menge 0, wird danach zugebucht)."""
    neu = produkt_zeile_kopieren(p, mhd, p.lagerort)
    db.session.commit()
    return neu

@app.route("/")
def index():
    heute = date.today()
    in_7_tagen = heute + timedelta(days=7)
    produkte = Produkt.query.order_by(Produkt.kategorie, Produkt.name).all()
    # Sortierung – per Session merken, damit sie bei +/-, Filter etc. erhalten bleibt
    sort = request.args.get("sort")
    if sort in ("standard", "name", "menge", "mhd"):
        session["sort"] = sort
    else:
        sort = session.get("sort", "standard")
    # Zeilen desselben Produkts (anderes MHD) stehen nebeneinander, frühestes MHD zuerst
    mhd_rang = lambda p: (p.mhd is None, p.mhd or date.max)
    if sort == "name":
        produkte = sorted(produkte, key=lambda p: (p.menge <= 0, p.name.lower(), *mhd_rang(p)))
    elif sort == "menge":
        produkte = sorted(produkte, key=lambda p: p.menge)
    elif sort == "mhd":
        produkte = sorted(produkte, key=lambda p: (*mhd_rang(p), p.name.lower()))
    else:  # standard: nach Kategorie, Nullbestände ans Ende
        produkte = sorted(produkte, key=lambda p: (p.menge <= 0, p.kategorie, p.name, *mhd_rang(p)))

    abgelaufen = [p for p in produkte if p.mhd and p.mhd < heute]
    bald_ablaufend = [p for p in produkte if p.mhd and heute <= p.mhd <= in_7_tagen]
    unter_mindest = unter_mindest_gruppen(produkte)
    gruppen = gruppen_summen(produkte)  # über alle Zeilen, unabhängig vom Filter
    wert_gesamt = sum(produkt_wert(p) or 0 for p in produkte)
    
    # Kategorien und Lagerorte aus allen Produkten (vor Filter)
    kategorien = sorted(set(p.kategorie for p in produkte))
    lagerorte = sorted(set(p.lagerort for p in produkte if p.lagerort))

    kat_filter = request.args.get("kategorie", "")
    ort_filter = request.args.get("lagerort", "")
    # Filter merken – die Produktseite führt mit "← Übersicht" genau hierher zurück
    session["filter"] = {"kategorie": kat_filter, "lagerort": ort_filter,
                         "herkunft": request.args.get("herkunft", "")}

    if kat_filter:
        produkte = [p for p in produkte if p.kategorie == kat_filter]
    if ort_filter:
        produkte = [p for p in produkte if p.lagerort == ort_filter]

    # angebrochen/gebinde/eingefroren/herkunft direkt per SQL laden
    try:
        _conn = sqlite3.connect(DB_PATH)
        _rows = _conn.execute("SELECT id, angebrochen, gebinde, eingefroren, herkunft, markierung, eingekocht, angebrochen_prozent FROM produkt").fetchall()
        _conn.close()
        _angebrochen_ids = set(r[0] for r in _rows if r[1])
        _gebinde_map = {r[0]: int(r[2] or 0) for r in _rows}
        _eingefroren_ids = set(r[0] for r in _rows if r[3])
        _herkunft_map = {r[0]: (r[4] or "") for r in _rows}
        _markierung_map = {r[0]: (r[5] or "") for r in _rows}
        _eingekocht_ids = set(r[0] for r in _rows if r[6])
        _prozent_map = {r[0]: (100 if r[7] is None else r[7]) for r in _rows}
    except:
        _angebrochen_ids = set()
        _gebinde_map = {}
        _eingefroren_ids = set()
        _herkunft_map = {}
        _markierung_map = {}
        _eingekocht_ids = set()
        _prozent_map = {}

    _frost_orte = frost_lagerorte()
    for p in produkte:
        p.mhd_status = mhd_status(p.mhd)
        p.gruppe_n, summe, mind = gruppen[_gruppen_schluessel(p)]
        p.gruppe_menge_text = zahl_de(round(summe, 3), 3)
        p.unter_min = mind > 0 and summe < mind
        p.ist_angebrochen = p.id in _angebrochen_ids
        p.inhalt_text, p.gesamt_text, p.offen_text = produkt_inhalt_infos(
            p, _prozent_map.get(p.id, 100) if p.ist_angebrochen else None)
        p.gebinde_wert = _gebinde_map.get(p.id, 0)
        p.ist_eingekocht = p.id in _eingekocht_ids
        # eingefroren = manuell markiert ODER ❄️-Gefrierfach-Lagerort (nicht wenn eingekocht)
        p.ist_eingefroren = (not p.ist_eingekocht) and ((p.id in _eingefroren_ids) or bool(p.lagerort and p.lagerort in _frost_orte))
        p.herkunft = _herkunft_map.get(p.id, "")
        p.markierung = _markierung_map.get(p.id, "")

    # Herkunft-Filter (Garten/Reste/…) – auf alle Produkte bezogen
    herkuenfte = sorted({v for v in _herkunft_map.values() if v})
    herkunft_filter = request.args.get("herkunft", "")
    if herkunft_filter:
        produkte = [p for p in produkte if getattr(p, "herkunft", "") == herkunft_filter]

    wert_auswahl = sum(produkt_wert(p) or 0 for p in produkte)
    ohne_preis = len({_gruppen_schluessel(p) for p in produkte if p.preis is None and (p.menge or 0) > 0})

    # Eine Zeile je Produkt und Lagerort: Zeilen mit anderem MHD werden unter der mit dem frühesten MHD
    # zusammengefasst (andere Lagerorte und Eingefrorenes/Eingekochtes bleiben eigene Zeilen)
    nach_produkt = {}
    for p in produkte:
        nach_produkt.setdefault(_zeilen_schluessel(p), []).append(p)
    sichtbar = []
    for p in produkte:
        zeilen = nach_produkt.pop(_zeilen_schluessel(p), None)
        if zeilen is None:
            continue  # Gruppe schon ausgegeben
        zeilen.sort(key=lambda q: (q.menge <= 0, q.mhd is None, q.mhd or date.max, q.id))
        aktiv = [q for q in zeilen if q.menge > 0]
        zeile = zeilen[0]
        zeile.gruppe_n = len(aktiv) if len(aktiv) > 1 else 1
        zeile.zeilen = aktiv
        zeile.anzeige_menge = sum(q.menge for q in aktiv) if aktiv else zeile.menge
        zeile.wert = sum(produkt_wert(q) or 0 for q in aktiv)
        if zeile.gruppe_n > 1 and zeile.inhalt_text:
            ib = einheit_basis(zeile.inhalt_einheit)
            if ib:
                zeile.gesamt_text = basis_text(sum(
                    produkt_bestaende(q, _prozent_map.get(q.id, 100) if q.ist_angebrochen else None).get(ib[0], 0)
                    for q in aktiv), ib[0])
        sichtbar.append(zeile)
    produkte = sichtbar
    codes = barcodes_je_produkt()
    for p in produkte:
        p.barcodes_text = " ".join(codes.get(_gruppen_schluessel(p), []))

    einkauf_count = Einkaufsliste.query.filter_by(erledigt=False).count()
    alle_listen = EinkaufsListe.query.order_by(EinkaufsListe.erstellt.desc()).all()

    return render_template("index.html",
        produkte=produkte,
        abgelaufen=abgelaufen,
        bald_ablaufend=bald_ablaufend,
        unter_mindest=unter_mindest,
        wert_gesamt=wert_gesamt, wert_auswahl=wert_auswahl, ohne_preis=ohne_preis,
        gefiltert=bool(kat_filter or ort_filter or herkunft_filter),
        kategorien=kategorien,
        lagerorte=lagerorte,
        herkuenfte=herkuenfte,
        kat_filter=kat_filter,
        ort_filter=ort_filter,
        herkunft_filter=herkunft_filter,
        sort=sort,
        einkauf_count=einkauf_count,
        alle_listen=alle_listen,
        heute=heute
    )

# ── Routen: Produkte ───────────────────────────────────────────────────────────

def uebersicht_url(produkt_id=None):
    """Übersicht mit dem zuletzt benutzten Filter – auf Wunsch direkt an der Zeile des Produkts."""
    f = session.get("filter") or {}
    url = url_for("index", kategorie=f.get("kategorie") or None, lagerort=f.get("lagerort") or None,
                  herkunft=f.get("herkunft") or None)
    return url + (f"#p{int(produkt_id)}" if produkt_id else "")

def produkt_form_kontext():
    """Auswahllisten und Vorgaben für das Produktformular (_produkt_felder.html) –
    gleich für "Neues Produkt" und das Bearbeiten auf der Produktseite."""
    return dict(lagerorte=stammdaten_liste("lagerort"),
                kategorien=stammdaten_liste("kategorie"),
                einheiten=stammdaten_liste("einheit"),
                inhalt_einheiten=INHALT_EINHEITEN,
                frost_orte=sorted(frost_lagerorte()),
                richtwerte=EINFRIER_RICHTWERT,
                einkoch_richtwerte=EINKOCH_RICHTWERT,
                herkunft_optionen=HERKUNFT_OPTIONEN,
                kauf_listen=EinkaufsListe.query.order_by(EinkaufsListe.name).all(),
                heute=date.today().isoformat(),
                vb_default=monate_addieren(date.today(), 12).isoformat())

def vorhandene_lagerorte():
    """Liste aller bereits verwendeten Lagerorte (für Auswahlvorschläge)."""
    return sorted({p.lagerort for p in Produkt.query.all() if p.lagerort})

# ── Stammdaten (Lagerorte / Kategorien / Einheiten) ─────────────────────────────

STAMM_FELD = {"lagerort": Produkt.lagerort, "kategorie": Produkt.kategorie, "einheit": Produkt.einheit}

def stammdaten_liste(typ):
    """Sortierte Namensliste eines Typs (für Dropdowns/Datalists)."""
    return [s.name for s in Stammdaten.query.filter_by(typ=typ).order_by(Stammdaten.name).all()]

def stammdaten_sicherstellen(typ, name):
    """Legt einen Wert an, falls er noch nicht existiert (z.B. neuer Lagerort beim Speichern)."""
    name = (name or "").strip()
    if name and typ in STAMM_FELD and not Stammdaten.query.filter_by(typ=typ, name=name).first():
        db.session.add(Stammdaten(typ=typ, name=name))

def frost_lagerorte():
    """Namen der als Gefrierfach (Frost) markierten Lagerorte (Raw-SQL, nicht im ORM)."""
    try:
        with db.engine.connect() as conn:
            rows = conn.execute(db.text("SELECT name FROM stammdaten WHERE typ='lagerort' AND ist_frost=1")).fetchall()
        return {r[0] for r in rows}
    except Exception:
        return set()

def lagerort_frost_setzen(name, wert):
    """Frost-Flag eines Lagerorts setzen (Raw-SQL)."""
    name = (name or "").strip()
    if not name:
        return
    with db.engine.connect() as conn:
        conn.execute(db.text("UPDATE stammdaten SET ist_frost=:v WHERE typ='lagerort' AND name=:n"),
                     {"v": 1 if wert else 0, "n": name})
        conn.commit()

def stammdaten_mit_anzahl(typ):
    """Liste {name, anzahl, ist_frost} – anzahl = wie viele Produkte den Wert nutzen."""
    feld = STAMM_FELD[typ]
    frost = frost_lagerorte() if typ == "lagerort" else set()
    out = []
    for s in Stammdaten.query.filter_by(typ=typ).order_by(Stammdaten.name).all():
        out.append({"name": s.name, "anzahl": Produkt.query.filter(feld == s.name).count(),
                    "ist_frost": s.name in frost})
    return out

@app.route("/stammdaten/neu", methods=["POST"])
def stammdaten_neu():
    typ = request.form.get("typ", "")
    name = request.form.get("name", "").strip()
    if typ in STAMM_FELD and name:
        if Stammdaten.query.filter_by(typ=typ, name=name).first():
            flash(f"'{name}' existiert bereits.", "info")
        else:
            db.session.add(Stammdaten(typ=typ, name=name))
            db.session.commit()
            flash(f"'{name}' hinzugefügt.", "success")
    return redirect(url_for("einstellungen") + "#verwaltung")

@app.route("/stammdaten/umbenennen", methods=["POST"])
def stammdaten_umbenennen():
    typ = request.form.get("typ", "")
    alt = request.form.get("alt", "").strip()
    neu = request.form.get("neu", "").strip()
    if typ not in STAMM_FELD or not alt or not neu or alt == neu:
        return redirect(url_for("einstellungen") + "#verwaltung")
    feld = STAMM_FELD[typ]
    # Frost-Markierung merken – der alte Stammdaten-Eintrag wird gleich gelöscht
    war_frost = (typ == "lagerort" and alt in frost_lagerorte())
    # Produkte umstellen (führt Dubletten zusammen)
    anzahl = Produkt.query.filter(feld == alt).update({feld.key: neu}, synchronize_session=False)
    # Stammdaten: alten Eintrag entfernen, neuen sicherstellen
    alt_row = Stammdaten.query.filter_by(typ=typ, name=alt).first()
    if alt_row:
        db.session.delete(alt_row)
    stammdaten_sicherstellen(typ, neu)
    db.session.commit()
    if war_frost:
        lagerort_frost_setzen(neu, True)  # ❄️ darf beim Umbenennen nicht verloren gehen
    flash(f"'{alt}' → '{neu}' ({anzahl} Produkt(e) umgestellt).", "success")
    return redirect(url_for("einstellungen") + "#verwaltung")

@app.route("/stammdaten/loeschen", methods=["POST"])
def stammdaten_loeschen():
    typ = request.form.get("typ", "")
    name = request.form.get("name", "").strip()
    if typ not in STAMM_FELD or not name:
        return redirect(url_for("einstellungen") + "#verwaltung")
    anzahl = Produkt.query.filter(STAMM_FELD[typ] == name).count()
    if anzahl > 0:
        flash(f"'{name}' wird noch von {anzahl} Produkt(en) genutzt – nicht gelöscht.", "danger")
    else:
        row = Stammdaten.query.filter_by(typ=typ, name=name).first()
        if row:
            db.session.delete(row)
            db.session.commit()
        flash(f"'{name}' gelöscht.", "success")
    return redirect(url_for("einstellungen") + "#verwaltung")

@app.route("/stammdaten/frost", methods=["POST"])
def stammdaten_frost():
    """Frost-Markierung (❄️ Gefrierfach) eines Lagerorts umschalten."""
    name = request.form.get("name", "").strip()
    if name:
        lagerort_frost_setzen(name, name not in frost_lagerorte())
    return redirect(url_for("einstellungen") + "#verwaltung")

def konserv_effektives_mhd(form, standard_mhd):
    """Bei Konservierung (eingefroren/eingekocht) ist 'Verbrauchen bis' das MHD."""
    if not (form.get("konservierung") or "").strip():
        return standard_mhd
    vb = (form.get("verbrauchen_bis") or "").strip()
    if not vb:
        return None  # Feld geleert = kein "Verbrauchen bis" (das MHD-Feld ist dann ausgeblendet)
    try:
        return datetime.strptime(vb, "%Y-%m-%d").date()
    except ValueError:
        return standard_mhd

def konservierung_felder_speichern(pid, form):
    """Schreibt Konservierung (eingefroren/eingekocht) + Datum/Herkunft/Behälter/Kennzeichnung (Raw-SQL).
    Methoden schließen sich aus; das Datum landet je nach Methode in einfrier-/einkochdatum."""
    methode = (form.get("konservierung") or "").strip()   # "" | eingefroren | eingekocht
    eingefroren = 1 if methode == "eingefroren" else 0
    eingekocht = 1 if methode == "eingekocht" else 0
    herkunft = behaelter = markierung = ""
    einfrierdatum = einkochdatum = None
    if methode in ("eingefroren", "eingekocht"):
        herkunft = (form.get("herkunft") or "").strip()
        behaelter = (form.get("behaelter") or "").strip()
        markierung = (form.get("markierung") or "").strip()
        d = (form.get("konserv_datum") or "").strip()
        try:
            datum = datetime.strptime(d, "%Y-%m-%d").date() if d else date.today()
        except ValueError:
            datum = date.today()
        if methode == "eingefroren":
            einfrierdatum = datum
        else:
            einkochdatum = datum
    with db.engine.connect() as conn:
        conn.execute(db.text(
            "UPDATE produkt SET eingefroren=:ef, eingekocht=:ek, einfrierdatum=:efd, einkochdatum=:ekd, "
            "herkunft=:h, behaelter=:b, markierung=:m WHERE id=:id"),
            {"ef": eingefroren, "ek": eingekocht,
             "efd": einfrierdatum.isoformat() if einfrierdatum else None,
             "ekd": einkochdatum.isoformat() if einkochdatum else None,
             "h": herkunft, "b": behaelter, "m": markierung, "id": pid})
        conn.commit()

@app.route("/produkt/neu", methods=["GET", "POST"])
def produkt_neu():
    if request.method == "POST":
        mhd_str = request.form.get("mhd")
        try:
            standard_mhd = datetime.strptime(mhd_str, "%Y-%m-%d").date() if mhd_str else None
        except ValueError:
            standard_mhd = None
        p = Produkt(
            name=request.form["name"],
            menge=float(request.form.get("menge", 1) or 1),
            einheit=request.form.get("einheit", "Stück"),
            mindestmenge=float(request.form.get("mindestmenge", 1) or 1),
            lagerort=request.form.get("lagerort", ""),
            kategorie=request.form.get("kategorie", "Sonstiges"),
            mhd=konserv_effektives_mhd(request.form, standard_mhd)
        )
        p.inhalt, p.inhalt_einheit = inhalt_aus_formular(request.form, p.einheit)
        # Barcode (Scan oder von Hand) + Nährwerte aus Open Food Facts mitspeichern
        p.barcode = barcode_aus_formular(request.form)
        for feld in ("kcal", "eiweiss", "fett", "kohlenhydrate"):
            setattr(p, feld, _zahl_oder_none(request.form.get(feld)))
        db.session.add(p)
        db.session.flush()
        # Gibt es das Produkt schon (anderes MHD), kommt der Barcode zu seinen bisherigen dazu
        barcodes_setzen(p, barcodes_von(p) + ([{"code": p.barcode}] if p.barcode else []))
        kaufdaten_aus_formular(p, request.form)
        db.session.commit()
        off_bild_url = (request.form.get("off_bild_url") or "").strip()
        if p.barcode and off_bild_url.startswith("https://"):
            try:
                p.bild = off_bild_speichern(p.id, off_bild_url)
                db.session.commit()
            except Exception:
                pass  # Bild ist optional
        # Neue Werte als Stammdaten sichern (damit sie verwaltbar sind)
        stammdaten_sicherstellen("lagerort", p.lagerort)
        stammdaten_sicherstellen("kategorie", p.kategorie)
        stammdaten_sicherstellen("einheit", p.einheit)
        db.session.commit()
        # Gebinde direkt per SQL speichern
        gebinde_val = int(request.form.get("gebinde", 0) or 0)
        if gebinde_val > 0:
            with db.engine.connect() as conn:
                conn.execute(db.text("UPDATE produkt SET gebinde=:g WHERE id=:id"), {"g": gebinde_val, "id": p.id})
                conn.commit()
        konservierung_felder_speichern(p.id, request.form)
        flash(f"'{p.name}' wurde hinzugefügt.", "success")
        barcode_doppelt_hinweis(p, [barcode_aus_formular(request.form)])
        return redirect(url_for("index"))
    _vorwahl = ""
    if request.args.get("konserv") in ("eingefroren", "eingekocht"):
        _vorwahl = request.args.get("konserv")
    elif request.args.get("frost"):
        _vorwahl = "eingefroren"
    kontext = produkt_form_kontext()
    # Für den Barcode-Scan: Packungsgröße im Browser in die gewählte Einheit umrechnen
    masseinheiten = {e: einheit_basis(e) for e in [*(kontext.get("einheiten") or []), *EINHEITEN]
                     if ist_masseinheit(e)}
    return render_template("produkt_form.html", produkt=None, konserv_vorwahl=_vorwahl,
                           barcode_vorwahl=barcode_aus_formular(request.args),  # Scan in der Übersicht, unbekannt
                           zurueck_url=uebersicht_url(), masseinheiten=masseinheiten, **kontext)

def _zahl_oder_none(wert):
    """Formularzahl ('12,5' / '' / Unsinn) → float oder None."""
    v = (wert or "").strip().replace(",", ".")
    try:
        return float(v) if v else None
    except ValueError:
        return None

def kaufdaten_setzen(p, preis, liste_id, zeilen=None):
    """EINZIGE Stelle, die Preis und Geschäft schreibt: gilt für alle Zeilen des Produkts – ohne Commit."""
    for q in zeilen or gruppe_zeilen(p):
        q.preis, q.liste_id = preis, liste_id

def kaufdaten_aus_formular(p, form):
    """Preis und Geschäft aus dem Produktformular. Der Preis steht dort je kg/l bzw. je Einheit. Leer lassen
    löscht – außer beim Anlegen/Umbenennen auf ein vorhandenes Produkt: Dann gelten dessen Angaben weiter.
    Fehlen die Felder (alter, noch offener Tab), bleibt alles, wie es ist."""
    if "preis" not in form or "kauf_liste_id" not in form:
        return
    andere = [q for q in gruppe_zeilen(p) if q.id != p.id]
    # Weitere Zeilen mit denselben Angaben wie p gehörten schon vorher dazu: Leeren ist dann Absicht
    neu_dabei = [q for q in andere if (q.preis, q.liste_id) != (p.preis, p.liste_id)]
    roh = form.get("preis", "").strip()
    preis = _zahl_oder_none(roh)
    if roh and (preis is None or not (0 <= preis < 1_000_000)):
        flash(f"Der Preis „{roh}“ ist ungültig und wurde nicht übernommen.", "warning")
        preis = p.preis
    elif preis is not None:
        preis = round(preis / preis_faktor(p.einheit), 9)
    liste_id = form.get("kauf_liste_id", type=int)
    if not (liste_id and EinkaufsListe.query.get(liste_id)):
        liste_id = None
    if preis is None:
        preis = next((q.preis for q in neu_dabei if q.preis is not None), None)
    if liste_id is None:
        liste_id = next((q.liste_id for q in neu_dabei if q.liste_id), None)
    kaufdaten_setzen(p, preis, liste_id)

def produkt_bild_naehrwerte_notiz_speichern(p, form, dateien):
    """Bild, Nährwerte und Notiz aus dem Formular der Produktseite übernehmen.
    Nur Felder, die im Formular stehen – ein alter, noch offener Formular-Tab ohne diese
    Felder löscht so nichts."""
    if "notiz" in form:
        p.notiz = (form.get("notiz") or "").strip()
    for feld in ("kcal", "eiweiss", "fett", "kohlenhydrate"):
        if feld in form:
            setattr(p, feld, _zahl_oder_none(form.get(feld)))
    if form.get("bild_entfernen") and p.bild:
        try:
            os.remove(os.path.join(BILDER_DIR, p.bild))
        except OSError:
            pass
        p.bild = ""
    datei = dateien.get("bild")
    if datei and datei.filename:
        ext = datei.filename.rsplit(".", 1)[-1].lower() if "." in datei.filename else ""
        if ext in ERLAUBTE_BILD_EXT:
            os.makedirs(BILDER_DIR, exist_ok=True)
            dateiname = f"produkt_{p.id}.{ext}"
            datei.save(os.path.join(BILDER_DIR, dateiname))
            # vorhandene Bilder mit anderer Endung aufräumen
            for e in ERLAUBTE_BILD_EXT:
                if e != ext:
                    alt = os.path.join(BILDER_DIR, f"produkt_{p.id}.{e}")
                    if os.path.exists(alt):
                        try: os.remove(alt)
                        except OSError: pass
            p.bild = dateiname
        else:
            flash("Bildformat nicht unterstützt (erlaubt: jpg, png, gif, webp).", "danger")

@app.route("/produkt/<int:id>/bearbeiten", methods=["GET", "POST"])
def produkt_bearbeiten(id):
    """Speichert das Bearbeiten-Formular der Produktseite – dort wird ein Produkt an EINEM Platz
    bearbeitet (Klick auf den Namen in der Übersicht). GET: alte Adresse → Produktseite."""
    p = Produkt.query.get_or_404(id)
    if request.method == "GET":
        return redirect(url_for("produkt_detail", id=id) + "#bearbeiten")
    codes_alt = barcodes_von(p)
    barcodes_setzen(p, codes_alt)   # auch die übrigen Zeilen behalten sie, falls diese hier gleich anders heißt
    schluessel_alt = _gruppen_schluessel(p)
    if p.preis is not None and request.form.get("einheit") != p.einheit:
        f = einheit_faktor(request.form.get("einheit"), p.einheit)   # nur falls das Preisfeld im Formular fehlt
        p.preis = p.preis * f if f else None
    p.name = (request.form.get("name") or "").strip() or p.name
    p.menge = max(0.0, _zahl_oder_none(request.form.get("menge")) or 0.0)
    p.einheit = request.form.get("einheit", "Stück")
    p.inhalt, p.inhalt_einheit = inhalt_aus_formular(request.form, p.einheit)
    p.mindestmenge = max(0.0, _zahl_oder_none(request.form.get("mindestmenge")) or 0.0)
    p.lagerort = request.form.get("lagerort", "")
    p.kategorie = request.form.get("kategorie", "Sonstiges")
    mhd_str = request.form.get("mhd")
    try:
        standard_mhd = datetime.strptime(mhd_str, "%Y-%m-%d").date() if mhd_str else None
    except ValueError:
        standard_mhd = None
    p.mhd = konserv_effektives_mhd(request.form, standard_mhd)
    # Ein alter, noch offener Formular-Tab ohne die Barcode-Liste löscht nichts
    codes_neu = barcodes_aus_formular(request.form) if "bc_liste" in request.form else codes_alt
    if _gruppen_schluessel(p) != schluessel_alt:   # umbenannt: heißt jetzt evtl. wie ein vorhandenes Produkt
        codes_neu = codes_neu + [c for q in gruppe_zeilen(p) if q.id != p.id for c in barcodes_von(q)]
    barcodes_setzen(p, codes_neu)
    kaufdaten_aus_formular(p, request.form)
    produkt_bild_naehrwerte_notiz_speichern(p, request.form, request.files)
    db.session.commit()
    # Neue Werte als Stammdaten sichern
    stammdaten_sicherstellen("lagerort", p.lagerort)
    stammdaten_sicherstellen("kategorie", p.kategorie)
    stammdaten_sicherstellen("einheit", p.einheit)
    db.session.commit()
    # Gebinde direkt per SQL speichern
    try:
        gebinde_val = max(0, int(request.form.get("gebinde", 0) or 0))
    except ValueError:
        gebinde_val = 0
    with db.engine.connect() as conn:
        conn.execute(db.text("UPDATE produkt SET gebinde=:g WHERE id=:id"), {"g": gebinde_val, "id": id})
        conn.commit()
    konservierung_felder_speichern(id, request.form)
    flash(f"'{p.name}' wurde gespeichert.", "success")
    bekannt = {barcode_norm(c["code"]) for c in codes_alt}
    barcode_doppelt_hinweis(p, [c["code"] for c in codes_neu if barcode_norm(c["code"]) not in bekannt])
    if request.form.get("danach") == "uebersicht":
        return redirect(uebersicht_url(id))
    return redirect(url_for("produkt_detail", id=id))

@app.route("/produkt/<int:id>/angebrochen", methods=["POST"])
def produkt_angebrochen(id):
    with db.engine.connect() as conn:
        row = conn.execute(db.text("SELECT angebrochen FROM produkt WHERE id=:id"), {"id": id}).fetchone()
        if row:
            if row[0]:
                conn.execute(db.text("UPDATE produkt SET angebrochen=0 WHERE id=:id"), {"id": id})
            else:
                # Beim Anbrechen Füllstand auf 100 % setzen
                conn.execute(db.text("UPDATE produkt SET angebrochen=1, angebrochen_prozent=100 WHERE id=:id"), {"id": id})
            conn.commit()
    kat = request.args.get("kategorie") or None
    ort = request.args.get("lagerort") or None
    return redirect(url_for("index", kategorie=kat, lagerort=ort))

@app.route("/produkt/<int:id>/anbruch", methods=["POST"])
def produkt_anbruch(id):
    """Angebrochen-Balken: anbrechen (start), schließen (stop) oder Füllstand setzen (set).
    Rutscht der Füllstand unter 15 %, gilt die Packung als aufgebraucht:
    1 Einheit wird abgezogen und der Anbruch geschlossen (leuchtet nicht mehr)."""
    p = Produkt.query.get_or_404(id)
    aktion = request.form.get("aktion", "set")
    with db.engine.connect() as conn:
        if aktion == "start":
            conn.execute(db.text("UPDATE produkt SET angebrochen=1, angebrochen_prozent=100 WHERE id=:id"), {"id": id})
        elif aktion == "stop":
            conn.execute(db.text("UPDATE produkt SET angebrochen=0 WHERE id=:id"), {"id": id})
        else:  # set (Schieberegler)
            try:
                proz = int(round(float(request.form.get("prozent", 100))))
            except (TypeError, ValueError):
                proz = 100
            proz = max(0, min(100, proz))
            if proz < 15:
                neue_menge = max(0, (p.menge or 0) - 1)
                conn.execute(db.text(
                    "UPDATE produkt SET menge=:m, angebrochen=0, angebrochen_prozent=100 WHERE id=:id"),
                    {"m": neue_menge, "id": id})
                flash(f"Angebrochene Packung aufgebraucht – 1 {p.einheit or 'Stück'} abgezogen.", "info")
            else:
                conn.execute(db.text(
                    "UPDATE produkt SET angebrochen=1, angebrochen_prozent=:p WHERE id=:id"),
                    {"p": proz, "id": id})
        conn.commit()
    return redirect(url_for("produkt_detail", id=id))

@app.route("/produkt/<int:id>/loeschen", methods=["POST"])
def produkt_loeschen(id):
    p = Produkt.query.get_or_404(id)
    name = p.name
    # Listeneinträge bleiben als Freitext stehen (beim Buchen greift dann wieder der Namensvergleich)
    Einkaufsliste.query.filter_by(produkt_id=id).update({"produkt_id": None})
    barcodes_setzen(p, barcodes_von(p))   # die übrigen Zeilen (MHD, Lagerorte) behalten die Barcodes
    ProduktBarcode.query.filter_by(produkt_id=id).delete()
    db.session.delete(p)
    db.session.commit()
    flash(f"'{name}' wurde gelöscht.", "info")
    return redirect(uebersicht_url())  # zuletzt benutzter Filter (aus Übersicht oder Produktseite)

def render_produkt_detail(id, **extra):
    """Baut die Produkt-Detailseite (auch für OFF-Suchergebnisse wiederverwendet)."""
    p = Produkt.query.get_or_404(id)
    einkauf_count = Einkaufsliste.query.filter_by(erledigt=False).count()
    # angebrochen/gebinde/anbruch-% direkt per SQL (wie in der Übersicht)
    try:
        with db.engine.connect() as conn:
            row = conn.execute(db.text("SELECT angebrochen, gebinde, angebrochen_prozent, eingefroren, einfrierdatum, herkunft, behaelter, markierung, eingekocht, einkochdatum FROM produkt WHERE id=:id"), {"id": id}).fetchone()
        p.ist_angebrochen = bool(row[0]) if row else False
        p.gebinde_wert = int(row[1] or 0) if row else 0
        p.anbruch_prozent = int(row[2]) if (row and row[2] is not None) else 100
        p.ist_eingekocht = bool(row[8]) if row else False
        p.ist_eingefroren = (not p.ist_eingekocht) and ((bool(row[3]) if row else False) or bool(p.lagerort and p.lagerort in frost_lagerorte()))
        p.einfrierdatum = None
        if row and row[4]:
            try:
                p.einfrierdatum = datetime.strptime(str(row[4])[:10], "%Y-%m-%d").date()
            except ValueError:
                p.einfrierdatum = None
        p.einkochdatum = None
        if row and row[9]:
            try:
                p.einkochdatum = datetime.strptime(str(row[9])[:10], "%Y-%m-%d").date()
            except ValueError:
                p.einkochdatum = None
        p.konserv_datum = p.einkochdatum if p.ist_eingekocht else p.einfrierdatum
        p.herkunft = (row[5] or "") if row else ""
        p.behaelter = (row[6] or "") if row else ""
        p.markierung = (row[7] or "") if row else ""
    except Exception:
        p.ist_angebrochen = False
        p.gebinde_wert = 0
        p.anbruch_prozent = 100
        p.ist_eingefroren = False
        p.ist_eingekocht = False
        p.einfrierdatum = None
        p.einkochdatum = None
        p.konserv_datum = None
        p.herkunft = ""
        p.behaelter = ""
        p.markierung = ""
    p.status = mhd_status(p.mhd)
    p.tage_bis_mhd = (p.mhd - date.today()).days if p.mhd else None
    # Auswahl "Konservierung" im Bearbeiten-Formular (eingekocht hat Vorrang;
    # Frost auch aus einem ❄️-Lagerort abgeleitet – wie in der Übersicht)
    p.konserv_methode = "eingekocht" if p.ist_eingekocht else ("eingefroren" if p.ist_eingefroren else "")
    p.inhalt_text, p.gesamt_text, p.offen_text = produkt_inhalt_infos(
        p, p.anbruch_prozent if p.ist_angebrochen else None)
    p.wert = produkt_wert(p)
    p.wert_alle = sum(produkt_wert(q) or 0 for q in gruppe_zeilen(p))   # über alle MHD und Lagerorte
    p.kauf_liste = EinkaufsListe.query.get(p.liste_id) if p.liste_id else None
    p.barcodes = [dict(c, menge_text=zahl_de(c["menge"], 3) if c["menge"] else "") for c in barcodes_von(p)]
    ib = einheit_basis(p.inhalt_einheit) if p.inhalt_text else None
    # Inhalt einer ganzen Packung in Basis-Einheit – für die Live-Anzeige am Anbruch-Regler
    p.inhalt_basis = (p.inhalt * ib[1], ib[0]) if ib else None
    # Verwendet in Rezepten – gleicher Abgleich wie auf der Rezeptseite (inkl. Zuordnungen)
    rezepte_mit = rezepte_mit_produkt(p)
    listen = EinkaufsListe.query.order_by(EinkaufsListe.erstellt.desc()).all()
    return render_template("produkt_detail.html", p=p, einkauf_count=einkauf_count,
                           rezepte_mit=rezepte_mit, listen=listen,
                           zurueck_url=uebersicht_url(id), konserv_vorwahl="",
                           **produkt_form_kontext(), **extra)

@app.route("/produkt/<int:id>")
def produkt_detail(id):
    """Produktseite: Überblick, schnelle Aktionen und das Bearbeiten-Formular – alles an einem Platz."""
    return render_produkt_detail(id)

@app.route("/produkt/<int:id>/bild")
def produkt_bild(id):
    p = Produkt.query.get_or_404(id)
    if p.bild and os.path.exists(os.path.join(BILDER_DIR, p.bild)):
        return send_from_directory(BILDER_DIR, p.bild)
    from flask import abort
    abort(404)

# ── Rezeptfotos ──────────────────────────────────────────────────────────────

def bild_endung(daten):
    """Bildtyp an den ersten Bytes erkennen – nicht an Dateiname oder Server-Angabe.
    → 'jpg' | 'png' | 'gif' | 'webp' | None (kein unterstütztes Bild)."""
    if daten.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if daten.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if daten[:6] in (b"GIF87a", b"GIF89a"):
        return "gif"
    if daten[:4] == b"RIFF" and daten[8:12] == b"WEBP":
        return "webp"
    return None

def bild_herunterladen(url):
    """Bild einer fremden Seite laden: SSRF-geschützt (jede Weiterleitung geprüft), höchstens
    MAX_BILD_BYTES. → Bytes oder None."""
    try:
        resp = _get_sicher(url, timeout=(4, 12))
    except Exception:
        return None
    try:
        resp.raise_for_status()
        angekuendigt = resp.headers.get("Content-Length", "")
        if angekuendigt.isdigit() and int(angekuendigt) > MAX_BILD_BYTES:
            return None
        teile, groesse = [], 0
        for stueck in resp.iter_content(64 * 1024):
            groesse += len(stueck)
            if groesse > MAX_BILD_BYTES:
                return None
            teile.append(stueck)
        return b"".join(teile)
    except Exception:
        return None
    finally:
        resp.close()

def rezept_bild_loeschen(r):
    """Foto-Datei(en) eines Rezepts entfernen (alle Endungen)."""
    for e in ERLAUBTE_BILD_EXT:
        pfad = os.path.join(BILDER_DIR, f"rezept_{r.id}.{e}")
        if os.path.exists(pfad):
            try:
                os.remove(pfad)
            except OSError:
                pass
    r.bild = ""

def rezept_bild_speichern(r, daten):
    """Bild-Bytes als Rezeptfoto speichern (ersetzt ein altes). False, wenn es kein Bild ist."""
    ext = bild_endung(daten or b"")
    if not ext:
        return False
    rezept_bild_loeschen(r)
    os.makedirs(BILDER_DIR, exist_ok=True)
    dateiname = f"rezept_{r.id}.{ext}"
    with open(os.path.join(BILDER_DIR, dateiname), "wb") as f:
        f.write(daten)
    r.bild = dateiname
    return True

def rezept_bild_aus_formular(r, form, dateien):
    """Foto aus dem Rezeptformular: hochgeladene Datei vor der Bild-Adresse vom Web-Import;
    „Foto entfernen“ löscht. Braucht r.id (nach flush)."""
    if form.get("bild_entfernen"):
        rezept_bild_loeschen(r)
    datei = dateien.get("bild")
    if datei and datei.filename:
        daten = datei.read(MAX_BILD_BYTES + 1)
        if len(daten) > MAX_BILD_BYTES or not rezept_bild_speichern(r, daten):
            flash("Foto nicht übernommen – erlaubt sind JPG, PNG, GIF und WebP bis 5 MB.", "warning")
        return
    url = (form.get("bild_url") or "").strip()
    if url.startswith(("http://", "https://")) and len(url) <= 2000:
        if not rezept_bild_speichern(r, bild_herunterladen(url)):
            flash("Das Foto der Webseite ließ sich nicht laden – du kannst beim Bearbeiten eins hochladen.", "warning")

@app.route("/rezept/<int:id>/bild")
def rezept_bild(id):
    r = Rezept.query.get_or_404(id)
    if r.bild and os.path.exists(os.path.join(BILDER_DIR, r.bild)):
        return send_from_directory(BILDER_DIR, r.bild)
    abort(404)

def _off_zahl(roh, einheit):
    """Zahl aus 'quantity': '1,5' → 1.5; bei g/ml ist '1.000' ein Tausenderpunkt (bei kg/l nicht)."""
    if "." in roh and "," in roh:
        dezimal = "," if roh.rfind(",") > roh.rfind(".") else "."
        roh = roh.replace("." if dezimal == "," else ",", "").replace(dezimal, ".")
    elif einheit in ("g", "gr", "ml") and re.fullmatch(r"[1-9]\d{0,2}[.,]\d{3}", roh):
        roh = re.sub(r"[.,]", "", roh)
    else:
        roh = roh.replace(",", ".")
    try:
        return float(roh)
    except ValueError:
        return None

def _off_stueckzahl(t, treffer):
    """Anzahl Einzelpackungen um die Mengenangabe: '6 x 330 ml', '330 ml x 6', '6 Dosen à 330 ml', '6er'."""
    einheiten = r"(?:kg|gr|g|ml|cl|dl|l)\b"
    # Wort vor dem Trenner braucht ein Leerzeichen: sonst zählt das 'a' in '2 Pizza 350 g' als 'à'
    m = (re.search(rf"(\d+)\s*(?:(?!{einheiten})[a-zäöü.]+\s+)?(?:x|×|\*|à|a|je|@)\s*$", t[:treffer.start()])
         or re.match(rf"\s*(?:x|×|\*)\s*(\d+)\b(?!\s*{einheiten})", t[treffer.end():])
         or re.search(r"\b(\d+)er\b", t))
    anzahl = int(m.group(1)) if m else 1
    return anzahl if 1 <= anzahl <= 1000 else 1

def off_inhalt_parsen(text, gesamt=False):
    """Packungsinhalt aus der Open-Food-Facts-Angabe 'quantity': '500 g' → (500.0, 'g'),
    '1,5 l' → (1.5, 'l'), '75 cl' → (750.0, 'ml'); bei '6 x 1,5 l' zählt die Einzelpackung,
    mit gesamt=True die ganze Packung (9 l)."""
    t = _norm_text(text)
    m = re.search(r"(\d+(?:[.,]\d+)*)\s*(kg|gr|g|ml|cl|dl|l)\b", t)
    if not m:
        return None
    einheit = m.group(2)
    wert = _off_zahl(m.group(1), einheit)
    if wert is None:
        return None
    if einheit == "gr":
        einheit = "g"
    elif einheit in ("cl", "dl"):
        wert, einheit = wert * (10 if einheit == "cl" else 100), "ml"
    if gesamt:
        wert *= _off_stueckzahl(t, m)
    if not (0 < wert < 1_000_000):
        return None
    return round(wert, 3), einheit

def openfoodfacts_abrufen(barcode):
    """Holt Name, Bild-URL, Packungsinhalt und Nährwerte (je 100 g) von Open Food Facts."""
    barcode = re.sub(r"\D", "", barcode or "")
    if not barcode:
        return None, "Bitte einen gültigen Barcode (nur Ziffern) eingeben."
    try:
        r = requests.get(
            f"https://world.openfoodfacts.org/api/v2/product/{barcode}.json",
            params={"fields": "product_name,product_name_de,brands,image_front_url,image_url,quantity,nutriments"},
            headers={"User-Agent": "HA-Vorratsverwaltung (github.com/jenser1/ha-vorrat-addon)"},
            timeout=(4, 10))
        r.raise_for_status()
        data = r.json()
    except Exception as e:
        return None, f"Open Food Facts nicht erreichbar: {e}"
    if data.get("status") != 1 or not data.get("product"):
        return None, f"Barcode {barcode} nicht in Open Food Facts gefunden."
    prod = data["product"]
    nutr = prod.get("nutriments", {})

    def _n(key):
        v = nutr.get(key)
        try:
            return round(float(v), 1) if v not in (None, "") else None
        except (ValueError, TypeError):
            return None
    return {
        "barcode": barcode,
        "name": prod.get("product_name_de") or prod.get("product_name") or "",
        "marke": (prod.get("brands") or "").split(",")[0].strip(),
        "bild_url": prod.get("image_front_url") or prod.get("image_url") or "",
        "inhalt": off_inhalt_parsen(prod.get("quantity")),
        "inhalt_gesamt": off_inhalt_parsen(prod.get("quantity"), gesamt=True),
        "kcal": _n("energy-kcal_100g"),
        "eiweiss": _n("proteins_100g"),
        "fett": _n("fat_100g"),
        "kohlenhydrate": _n("carbohydrates_100g"),
    }, None

def openfoodfacts_suche(begriff):
    """Sucht Produkte per Name in Open Food Facts; gibt Trefferliste zurück.
    Nutzt den stabilen Such-Dienst (search.openfoodfacts.org), Legacy als Fallback."""
    begriff = (begriff or "").strip()
    if not begriff:
        return [], "Bitte einen Suchbegriff eingeben."
    UA = {"User-Agent": "HA-Vorratsverwaltung (github.com/jenser1/ha-vorrat-addon)"}
    felder = "code,product_name,product_name_de,brands,quantity,image_front_url,image_front_thumb_url,image_url,nutriments"

    produkte = None
    letzter_fehler = ""
    # 1. Neuer, stabiler Such-Dienst
    try:
        r = requests.get("https://search.openfoodfacts.org/search",
                         params={"q": begriff, "page_size": 8, "fields": felder},
                         headers=UA, timeout=(4, 12))
        r.raise_for_status()
        produkte = r.json().get("hits", [])
    except Exception as e:
        letzter_fehler = str(e)
    # 2. Fallback: Legacy-Suche
    if produkte is None:
        try:
            r = requests.get("https://world.openfoodfacts.org/cgi/search.pl",
                             params={"search_terms": begriff, "search_simple": 1, "action": "process",
                                     "json": 1, "page_size": 8, "fields": felder},
                             headers=UA, timeout=(4, 12))
            r.raise_for_status()
            produkte = r.json().get("products", [])
        except Exception as e:
            return [], f"Open Food Facts nicht erreichbar: {letzter_fehler or e}"

    treffer = []
    for prod in produkte:
        code = prod.get("code")
        name = prod.get("product_name_de") or prod.get("product_name") or ""
        if not code or not name:
            continue
        kcal = (prod.get("nutriments") or {}).get("energy-kcal_100g")
        marke_roh = prod.get("brands") or ""
        if isinstance(marke_roh, list):
            marke = marke_roh[0].strip() if marke_roh else ""
        else:
            marke = marke_roh.split(",")[0].strip()
        treffer.append({
            "code": code,
            "name": name,
            "marke": marke,
            "menge": str(prod.get("quantity") or "").strip()[:30],
            "bild": prod.get("image_front_thumb_url") or prod.get("image_front_url") or prod.get("image_url") or "",
            "kcal": kcal,
        })
        if len(treffer) >= 6:
            break
    if not treffer:
        return [], f"Keine Treffer für '{begriff}'."
    return treffer, None

def off_bild_speichern(pid, bild_url):
    """Lädt ein Open-Food-Facts-Bild und speichert es als Produktbild; gibt den Dateinamen zurück.
    Wirft, wenn der Download scheitert oder die Datei kein unterstütztes Bild ist."""
    inhalt = bild_herunterladen(bild_url)
    ext = bild_endung(inhalt or b"")
    if not ext:
        raise ValueError("Kein gültiges Bild")
    os.makedirs(BILDER_DIR, exist_ok=True)
    dateiname = f"produkt_{pid}.{ext}"
    with open(os.path.join(BILDER_DIR, dateiname), "wb") as f:
        f.write(inhalt)
    for e in ERLAUBTE_BILD_EXT:
        if e != ext:
            alt = os.path.join(BILDER_DIR, f"produkt_{pid}.{e}")
            if os.path.exists(alt):
                try: os.remove(alt)
                except OSError: pass
    return dateiname

def barcode_varianten(code):
    """UPC-A (12 Stellen) und EAN-13 mit führender Null sind derselbe Artikel."""
    if len(code) == 12:
        return [code, "0" + code]
    if len(code) == 13 and code.startswith("0"):
        return [code, code[1:]]
    return [code]

def barcode_aus_formular(form):
    """Barcode-Feld des Produktformulars: nur Ziffern, höchstens 50 Zeichen."""
    return re.sub(r"\D", "", form.get("barcode") or "")[:50]

def barcode_norm(code):
    """Vergleichsform: UPC-A und EAN-13 mit führender Null sind gleich (siehe barcode_varianten)."""
    return code[1:] if len(code) == 13 and code.startswith("0") else code

def barcodes_aus_formular(form):
    """Barcode-Liste der Produktseite (bc_code/bc_text/bc_menge je Zeile) → [{code, bezeichnung, menge}].
    Zeilen ohne Barcode zählen nicht; eine ungültige Menge wird gemeldet und weggelassen."""
    texte, mengen, liste = form.getlist("bc_text"), form.getlist("bc_menge"), []
    for i, roh in enumerate(form.getlist("bc_code")):
        code = re.sub(r"\D", "", roh or "")[:50]
        if not code:
            continue
        menge_text = (mengen[i] if i < len(mengen) else "").strip()
        menge = _zahl_oder_none(menge_text)
        if menge_text and (menge is None or not (0 < menge < 1_000_000)):
            flash(f"Die Menge je Scan „{menge_text}“ beim Barcode {code} ist ungültig und wurde nicht übernommen.",
                  "warning")
            menge = None
        liste.append({"code": code, "bezeichnung": (texte[i] if i < len(texte) else "").strip()[:60], "menge": menge})
    return liste

def _barcodes_ohne_doppelte(liste):
    """Jeder Barcode einmal (erste Stelle zählt); fehlende Angaben ergänzt ein späterer gleicher Eintrag."""
    ergebnis = {}
    for c in liste:
        e = ergebnis.setdefault(barcode_norm(c["code"]), {"code": c["code"], "bezeichnung": "", "menge": None})
        e["bezeichnung"] = e["bezeichnung"] or c.get("bezeichnung") or ""
        e["menge"] = e["menge"] or c.get("menge")
    return list(ergebnis.values())

def barcodes_von(p):
    """Alle Barcodes des Produkts über alle seine Zeilen: [{code, bezeichnung, menge}]."""
    ids = [q.id for q in gruppe_zeilen(p)]
    zeilen = ProduktBarcode.query.filter(ProduktBarcode.produkt_id.in_(ids)).all()
    zeilen.sort(key=lambda b: (b.produkt_id != p.id, b.id))
    return _barcodes_ohne_doppelte([{"code": b.code, "bezeichnung": b.bezeichnung, "menge": b.menge} for b in zeilen])

def barcodes_setzen(p, liste, zeilen=None):
    """EINZIGE Stelle, die Barcodes schreibt: ersetzt die Liste bei allen Zeilen des Produkts – ohne Commit.
    zeilen: schon bekannte Zeilen des Produkts (spart beim Import vieler Produkte die Suche danach)."""
    liste = _barcodes_ohne_doppelte(liste)
    zeilen = zeilen or gruppe_zeilen(p)
    ProduktBarcode.query.filter(ProduktBarcode.produkt_id.in_([q.id for q in zeilen])).delete()
    for q in zeilen:
        q.barcode = liste[0]["code"] if liste else ""
        db.session.add_all([ProduktBarcode(produkt_id=q.id, **c) for c in liste])

def barcodes_je_produkt():
    """{Gruppenschlüssel: [Codes]} für die Suche in der Übersicht – eine Abfrage für alle Produkte."""
    schluessel, codes = {p.id: _gruppen_schluessel(p) for p in Produkt.query.all()}, {}
    for b in ProduktBarcode.query.order_by(ProduktBarcode.id).all():
        if b.produkt_id in schluessel:
            je = codes.setdefault(schluessel[b.produkt_id], [])
            if b.code not in je:
                je.append(b.code)
    return codes

def produkte_mit_barcode(code):
    """Alle Produktzeilen zu einem Barcode – auch Zeilen desselben Produkts ohne eigenen Eintrag."""
    ids = [b.produkt_id for b in ProduktBarcode.query.filter(ProduktBarcode.code.in_(barcode_varianten(code)))]
    if not ids:
        return []
    schluessel = {_gruppen_schluessel(p) for p in Produkt.query.filter(Produkt.id.in_(ids))}
    return [p for p in Produkt.query.order_by(Produkt.id) if _gruppen_schluessel(p) in schluessel]

def barcode_doppelt_hinweis(p, codes):
    """Warnt, wenn ein anderes Produkt einen dieser Barcodes hat – ein Scan findet nur eins davon."""
    for code in filter(None, codes):
        # Gleicher Name = weitere Zeile mit anderem MHD, das ist gewollt und wird beim Scan zusammengeführt
        andere = next((q for q in produkte_mit_barcode(code) if q.name != p.name
                       and _gruppen_schluessel(q) != _gruppen_schluessel(p)), None)
        if andere:
            flash(f"Hinweis: Den Barcode {code} hat auch „{andere.name}“ – ein Scan findet nur eins der beiden.",
                  "warning")

def scan_zubuchmenge(p, code):
    """Vorschlag für einen Scan in der Einheit des Produkts: die beim Barcode eingetragene Menge, sonst
    Packung/Stück = 1, bei g/kg/ml/l die Packungsgröße aus Open Food Facts. None = unbekannt, dann trägt
    der Nutzer die Menge ein."""
    eigene = next((c["menge"] for c in barcodes_von(p) if barcode_norm(c["code"]) == barcode_norm(code)), None)
    if eigene:
        return eigene
    if not ist_masseinheit(p.einheit):
        return 1.0
    daten, _ = openfoodfacts_abrufen(code)
    inhalt = daten.get("inhalt_gesamt") if daten else None
    if not inhalt:
        return None
    von, nach = einheit_basis(inhalt[1]), einheit_basis(p.einheit)
    if not von or not nach or von[0] != nach[0]:
        return None  # z. B. Packung in ml, Produkt in g: nicht umrechenbar
    return round(inhalt[0] * von[1] / nach[1], 3)

def scan_reihenfolge(kandidaten):
    """EINZIGE Stelle für „welche Zeile nimmt ein Scan?“ – Scan in der App und Scan-Event aus Home Assistant.
    Bei mehreren Zeilen mit demselben Barcode (anderes MHD, anderer Lagerort): Zeilen mit Bestand zuerst;
    Eingefrorenes, Eingekochtes und Zeilen in einem Gefrierfach-Lagerort nur, wenn es nichts anderes gibt
    (eine frisch gekaufte Packung ist beides nicht); dann das früheste MHD."""
    konserviert, frost = konserv_art(), frost_lagerorte()
    return sorted(kandidaten, key=lambda p: ((p.menge or 0) <= 0,
                                             p.id in konserviert or bool(p.lagerort and p.lagerort in frost),
                                             p.mhd is None, p.mhd or date.max, p.id))

@app.route("/api/barcode/<code>")
def api_barcode(code):
    """Barcode-Scan: erst im eigenen Vorrat suchen (dann nur Menge erhöhen), sonst Open Food Facts."""
    code = re.sub(r"\D", "", code or "")
    if not (6 <= len(code) <= 14):
        return jsonify({"fehler": "Ungültiger Barcode."}), 400
    treffer = produkte_mit_barcode(code)
    if treffer:
        treffer = scan_reihenfolge(treffer)
        vorhanden = treffer[0]
        # Summe nur über dasselbe Produkt – ein anderes Produkt mit demselben Barcode zählt nicht mit
        treffer = [p for p in treffer if _gruppen_schluessel(p) == _gruppen_schluessel(vorhanden)]
        summe = round(sum(p.menge or 0 for p in treffer), 3)
        return jsonify({"code": code, "vorrat": {
            "id": vorhanden.id, "name": vorhanden.name,
            "menge": summe, "menge_text": zahl_de(summe, 3), "einheit": vorhanden.einheit,
            "posten": [{"menge_text": zahl_de(p.menge, 3),
                        "mhd": p.mhd.strftime("%d.%m.%Y") if p.mhd else "ohne MHD"}
                       for p in treffer if (p.menge or 0) > 0],
            "zubuchen": scan_zubuchmenge(vorhanden, code),
            "url": url_for("produkt_detail", id=vorhanden.id)}})
    daten, fehler = openfoodfacts_abrufen(code)
    if fehler:
        # Unbekannter Code ist kein Abbruch: Barcode trotzdem übernehmen, Name von Hand
        return jsonify({"code": code, "off": None, "fehler": fehler})
    return jsonify({"code": code, "off": daten})

@app.route("/api/barcode/<code>/vorrat")
def api_barcode_vorrat(code):
    """Scan-Knopf an der Suche: nur im eigenen Vorrat suchen (ohne Open Food Facts), unabhängig vom Filter.
    Ein Treffer je Zeile der Übersicht; leere Zeilen nur, wenn zu dem Barcode nichts mehr da ist."""
    code = re.sub(r"\D", "", code or "")
    if not (6 <= len(code) <= 14):
        return jsonify({"fehler": "Ungültiger Barcode."}), 400
    passend = {_gruppen_schluessel(p) for p in produkte_mit_barcode(code)}
    konserviert, frost = konserv_art(), frost_lagerorte()
    gruppen = {}
    for p in Produkt.query.all():
        p.ist_eingekocht = konserviert.get(p.id) == "eingekocht"
        p.ist_eingefroren = not p.ist_eingekocht and (p.id in konserviert or bool(p.lagerort and p.lagerort in frost))
        gruppen.setdefault(_zeilen_schluessel(p), []).append(p)
    treffer = []
    for zeilen in gruppen.values():
        if _gruppen_schluessel(zeilen[0]) not in passend:
            continue
        # Gleiche Zeile wie beim Klick auf den Namen in der Übersicht: frühestes MHD, leere zuletzt
        p = min(zeilen, key=lambda q: ((q.menge or 0) <= 0, q.mhd is None, q.mhd or date.max, q.id))
        menge = round(sum(q.menge for q in zeilen if (q.menge or 0) > 0), 3)
        treffer.append({"name": p.name, "lagerort": p.lagerort or "", "menge": menge,
                        "menge_text": zahl_de(menge, 3), "einheit": p.einheit,
                        "symbol": "❄️" if p.ist_eingefroren else "🥫" if p.ist_eingekocht else "",
                        "url": url_for("produkt_detail", id=p.id)})
    treffer = [t for t in treffer if t["menge"] > 0] or treffer
    treffer.sort(key=lambda t: (t["name"].lower(), bool(t["symbol"]), t["lagerort"].lower()))
    return jsonify({"code": code, "treffer": treffer})

@app.route("/api/barcode/<int:id>/zubuchen", methods=["POST"])
def api_barcode_zubuchen(id):
    """Scan eines bereits vorhandenen Produkts: Menge in der Einheit des Produkts erhöhen."""
    p = Produkt.query.get_or_404(id)
    wert = _zahl_oder_none(request.form.get("menge"))
    if wert is None or not (0 < wert < 1_000_000):  # schließt auch nan/inf aus
        return jsonify({"fehler": "Bitte eine gültige Menge eingeben."}), 400
    mhd_text = (request.form.get("mhd") or "").strip()
    mhd = None
    if mhd_text:
        try:
            mhd = datetime.strptime(mhd_text, "%Y-%m-%d").date()
        except ValueError:
            return jsonify({"fehler": "Ungültiges MHD."}), 400
    ziel, neue_zeile = p, False
    if mhd:
        # Gleiches Produkt, anderes MHD → eigene Zeile; gleiches MHD oder leere Zeile → dort zubuchen.
        # Nur Zeilen am selben Lagerort mit gleicher Konservierung: eine leere Zeile in der Gefriertruhe
        # oder im Keller darf die frisch gekaufte Packung nicht aufnehmen.
        konserviert = konserv_art()
        zeilen = [q for q in Produkt.query.filter(Produkt.name == p.name, Produkt.einheit == p.einheit)
                  .order_by(Produkt.id).all()
                  if (q.lagerort or "").strip() == (p.lagerort or "").strip()
                  and konserviert.get(q.id) == konserviert.get(p.id)]
        passend = next((q for q in zeilen if q.mhd == mhd), None)
        leer = next((q for q in zeilen if (q.menge or 0) <= 0), None)
        if passend:
            ziel = passend
        elif leer:
            leer.mhd = mhd
            ziel = leer
        else:
            ziel, neue_zeile = produkt_zeile_fuer_mhd(p, mhd), True
    ziel.menge = round((ziel.menge or 0) + wert, 3)
    db.session.commit()
    gesamt = round(sum(q.menge or 0 for q in Produkt.query.filter(
        Produkt.name == p.name, Produkt.einheit == p.einheit).all()), 3)
    return jsonify({"id": ziel.id, "name": ziel.name, "menge": ziel.menge,
                    "menge_text": zahl_de(ziel.menge, 3), "gesamt_text": zahl_de(gesamt, 3),
                    "einheit": ziel.einheit, "neue_zeile": neue_zeile,
                    "mhd": ziel.mhd.strftime("%d.%m.%Y") if ziel.mhd else ""})

def produkte_auswahl():
    """Auswahl „Vorhandenem Produkt zuordnen“ (Scan, Einkaufsliste): ein Eintrag je Produkt – Name + Einheit,
    über alle MHD-Zeilen und Lagerorte. Vertreter ist die älteste frische Zeile (nicht eingefroren/eingekocht,
    nicht im Gefrierfach): Dorthin bucht die Einkaufsliste eine frisch gekaufte Packung."""
    konserviert, frost = konserv_art(), frost_lagerorte()
    gruppen = {}
    for p in Produkt.query.order_by(Produkt.id).all():
        gruppen.setdefault(_gruppen_schluessel(p), []).append(p)
    auswahl = []
    for zeilen in gruppen.values():
        p = min(zeilen, key=lambda q: (q.id in konserviert or bool(q.lagerort and q.lagerort in frost), q.id))
        menge = round(sum(q.menge or 0 for q in zeilen), 3)
        auswahl.append({"id": p.id, "name": p.name, "einheit": p.einheit or "", "lagerort": p.lagerort or "",
                        "menge_text": zahl_de(menge, 3),
                        "barcode": next((q.barcode for q in zeilen if q.barcode), "")})
    auswahl.sort(key=lambda a: (_norm_text(a["name"]), a["einheit"]))
    return auswahl

@app.route("/api/produkte/auswahl")
def api_produkte_auswahl():
    return jsonify({"produkte": produkte_auswahl()})

@app.route("/api/barcode/<code>/zuordnen", methods=["POST"])
def api_barcode_zuordnen(code):
    """Unbekannten Barcode einem vorhandenen Produkt zuordnen (z. B. eine andere Marke), statt ein neues
    anzulegen. Er kommt zu den vorhandenen Barcodes des Produkts dazu. melden=1: Meldung für die nächste Seite."""
    code = re.sub(r"\D", "", code or "")
    if not (6 <= len(code) <= 14):
        return jsonify({"fehler": "Ungültiger Barcode."}), 400
    pid = request.form.get("produkt_id", type=int)
    p = Produkt.query.get(pid) if pid else None
    if not p:
        return jsonify({"fehler": "Produkt nicht gefunden – bitte die Seite neu laden."}), 404
    barcodes_setzen(p, barcodes_von(p) + [{"code": code}])
    db.session.commit()
    text = f"Barcode {code} ist jetzt bei „{p.name}“ eingetragen."
    if request.form.get("melden"):
        flash(text, "success")
        barcode_doppelt_hinweis(p, [code])
    return jsonify({"id": p.id, "name": p.name, "text": text, "url": url_for("produkt_detail", id=p.id)})

@app.route("/produkt/<int:id>/off-suche", methods=["POST"])
def produkt_off_suche(id):
    Produkt.query.get_or_404(id)
    begriff = request.form.get("suche", "").strip()
    treffer, fehler = openfoodfacts_suche(begriff)
    if fehler:
        flash(fehler, "danger")
        return redirect(url_for("produkt_detail", id=id))
    return render_produkt_detail(id, off_treffer=treffer, off_begriff=begriff)

@app.route("/produkt/<int:id>/off-import", methods=["POST"])
def produkt_off_import(id):
    p = Produkt.query.get_or_404(id)
    daten, fehler = openfoodfacts_abrufen(request.form.get("barcode", ""))
    if fehler:
        flash(fehler, "danger")
        return redirect(url_for("produkt_detail", id=id))

    # Nur ergänzen: Der per Name gesuchte Treffer ist nicht unbedingt die Packung im eigenen Schrank
    if not barcodes_von(p):
        barcodes_setzen(p, [{"code": daten["barcode"]}])
    for feld in ("kcal", "eiweiss", "fett", "kohlenhydrate"):
        if daten[feld] is not None:
            setattr(p, feld, daten[feld])
    # Packungsinhalt nur ergänzen, nie einen selbst gepflegten Wert überschreiben
    inhalt_neu = ""
    if daten.get("inhalt") and not p.inhalt and not ist_masseinheit(p.einheit):
        p.inhalt, p.inhalt_einheit = daten["inhalt"]
        inhalt_neu = f", Inhalt {zahl_de(p.inhalt, 2)} {p.inhalt_einheit}"

    bild_ok = True
    if daten["bild_url"]:
        try:
            p.bild = off_bild_speichern(id, daten["bild_url"])
        except Exception:
            bild_ok = False

    db.session.commit()
    marke = f" ({daten['marke']})" if daten["marke"] else ""
    if bild_ok:
        flash(f"✅ Nährwerte & Bild von Open Food Facts übernommen{marke}{inhalt_neu}.", "success")
    else:
        flash(f"Nährwerte übernommen{marke}{inhalt_neu} – Bild konnte nicht geladen werden.", "warning")
    return redirect(url_for("produkt_detail", id=id))

@app.route("/produkt/<int:id>/menge", methods=["POST"])
def menge_anpassen(id):
    p = Produkt.query.get_or_404(id)
    aktion = request.form.get("aktion")
    try:
        wert = float(request.form.get("wert", 1) or 1)
    except (TypeError, ValueError):
        wert = 1
    if aktion == "erhoehen":
        p.menge += wert
    elif aktion == "verringern":
        p.menge = max(0, p.menge - wert)
        e = nachkauf_pruefen(p)
        if e:
            flash(f"'{p.name}' ist unter der Mindestmenge – steht jetzt auf der Einkaufsliste "
                  f"'{e.liste.name}'.", "info")
    db.session.commit()
    # Aus der Detailseite aufgerufen → dorthin zurück
    if request.args.get("von") == "detail" or request.form.get("von") == "detail":
        return redirect(url_for("produkt_detail", id=id))
    kat = request.args.get("kategorie") or None
    ort = request.args.get("lagerort") or None
    return redirect(url_for("index", kategorie=kat, lagerort=ort))

@app.route("/produkt/<int:id>/umlagern", methods=["POST"])
def produkt_umlagern(id):
    p = Produkt.query.get_or_404(id)
    alter_ort = p.lagerort or "–"
    neuer_ort = request.form.get("lagerort", "").strip()
    try:
        menge = float(request.form.get("menge", p.menge) or p.menge)
    except ValueError:
        menge = p.menge
    menge = min(max(0, menge), p.menge)  # 0 … Gesamtmenge

    if menge <= 0:
        flash("Menge muss größer als 0 sein.", "danger")
        return redirect(url_for("index"))

    if menge >= p.menge:
        # Vollständige Umlagerung – nur Lagerort ändern
        p.lagerort = neuer_ort
        db.session.commit()
        flash(f"'{p.name}' ({int(menge) if menge == int(menge) else menge} {p.einheit}) komplett von '{alter_ort}' nach '{neuer_ort or '–'}' umgelagert.", "success")
    else:
        # Teilumlagerung – Menge abziehen, am Zielort hinzufügen
        p.menge -= menge
        vorhandener = Produkt.query.filter(
            Produkt.name == p.name,
            Produkt.lagerort == neuer_ort
        ).first()
        if vorhandener:
            vorhandener.menge += menge
        else:
            neu = Produkt(
                name=p.name,
                menge=menge,
                einheit=p.einheit,
                mindestmenge=0,
                lagerort=neuer_ort,
                kategorie=p.kategorie,
                mhd=p.mhd,
                inhalt=p.inhalt,
                inhalt_einheit=p.inhalt_einheit,
                preis=p.preis,
                liste_id=p.liste_id
            )
            db.session.add(neu)
            db.session.flush()
            barcodes_setzen(neu, barcodes_von(p))
        db.session.commit()
        menge_str = int(menge) if menge == int(menge) else menge
        flash(f"'{p.name}': {menge_str} {p.einheit} von '{alter_ort}' nach '{neuer_ort or '–'}' umgelagert.", "success")

    kat = request.args.get("kategorie") or None
    ort = request.args.get("lagerort") or None
    return redirect(url_for("index", kategorie=kat, lagerort=ort))

# ── Routen: Einkaufsliste ──────────────────────────────────────────────────────

def _einkauf_name_schluessel(name):
    """Vergleichsschlüssel für Produkt ↔ Listeneintrag: ganzer Name, nur Groß-/Kleinschreibung,
    ß/ss und Leerzeichen am Rand egal – bewusst KEIN Teilwort-Treffer („Milch“ ≠ „Hafermilch“)."""
    return _norm_text(name).strip()

def _bestes_produkt(kandidaten, einheit):
    """Aus Produkten gleichen Namens: gleiche Einheit bevorzugt, sonst das älteste (kleinste ID)."""
    if not kandidaten:
        return None
    kandidaten = sorted(kandidaten, key=lambda p: p.id)
    gleiche_einheit = [p for p in kandidaten if (p.einheit or "") == (einheit or "")]
    return (gleiche_einheit or kandidaten)[0]

def produkt_fuer_eintrag(e, produkte=None):
    """Das Produkt zu einem Einkaufslisten-Eintrag: zuerst die gespeicherte Verknüpfung (produkt_id),
    sonst ein Produkt mit genau gleichem Namen. None = Freitext ohne passendes Produkt.
    produkte: optional schon geladene Produktliste (spart Abfragen beim Buchen ganzer Listen)."""
    if e.produkt_id:
        p = Produkt.query.get(e.produkt_id)
        if p:
            return p
    schluessel = _einkauf_name_schluessel(e.name)
    if not schluessel:
        return None
    if produkte is None:
        produkte = Produkt.query.all()
    return _bestes_produkt([p for p in produkte if _einkauf_name_schluessel(p.name) == schluessel],
                           e.einheit)

def eintrag_in_bestand(e, produkte=None):
    """Bucht einen Einkaufslisten-Eintrag in den Vorrat: ins verknüpfte bzw. namensgleiche Produkt,
    sonst als neues Produkt „Nicht zugeordnet“. Merkt sich das Produkt am Eintrag.
    Gibt (produkt, neu_angelegt) zurück – ohne Commit."""
    p = produkt_fuer_eintrag(e, produkte)
    neu = p is None
    if neu:
        p = Produkt(name=e.name, menge=e.menge, einheit=e.einheit, mindestmenge=e.menge,
                    kategorie="Nicht zugeordnet", lagerort="", preis=e.einzelpreis)
        db.session.add(p)
        db.session.flush()  # ID für die Verknüpfung
        if produkte is not None:
            produkte.append(p)  # weitere Einträge gleichen Namens buchen dann hierauf
    else:
        p.menge = round((p.menge or 0) + (e.menge or 0), 3)
    e.produkt_id = p.id
    e.in_bestand = True
    return p, neu

def offener_eintrag(p, liste_id=None):
    """Offener Listeneintrag zu einem Produkt (per Produkt-ID oder gleichem Namen) –
    auf einer bestimmten Liste oder, ohne liste_id, auf irgendeiner."""
    q = Einkaufsliste.query.filter(Einkaufsliste.erledigt == False,  # noqa: E712
                                   db.or_(Einkaufsliste.produkt_id == p.id, Einkaufsliste.name == p.name))
    if liste_id is not None:
        q = q.filter(Einkaufsliste.liste_id == liste_id)
    return q.order_by(Einkaufsliste.id).first()

def standard_einkaufsliste(liste_id=None):
    """Ziel-Liste für Scans und automatische Einträge: die gewählte, sonst (auch wenn sie inzwischen
    gelöscht wurde) die älteste, notfalls eine neue Liste „Einkauf“ – ohne Commit."""
    liste = EinkaufsListe.query.get(liste_id) if liste_id else None
    if not liste:
        liste = EinkaufsListe.query.order_by(EinkaufsListe.erstellt, EinkaufsListe.id).first()
    if not liste:
        liste = EinkaufsListe(name="Einkauf")
        db.session.add(liste)
        db.session.flush()
    return liste

def ziel_liste(p):
    """Liste, auf die ein Scan oder der automatische Nachkauf das Produkt setzt: sein Geschäft, sonst die
    Ziel-Liste aus den Einstellungen – ohne Commit."""
    return standard_einkaufsliste(p.liste_id if p.liste_id and EinkaufsListe.query.get(p.liste_id)
                                  else get_settings().scan_liste_id)

def preis_fuer_eintrag(p, einheit):
    """Preis des Produkts je Einheit des Listeneintrags (1 Packung à 500 g → Preis je g); None = unbekannt."""
    if not p or p.preis is None:
        return None
    f = einheit_faktor(einheit, p.einheit, p.inhalt, p.inhalt_einheit)
    return round(p.preis * f, 9) if f else None

def preis_am_produkt_merken(e, vorher=None):
    """Auf der Einkaufsliste eingetragener Preis gilt auch fürs Produkt (umgerechnet in dessen Einheit) – ohne
    Commit. Unverändert (vorher, so wie angezeigt), leer, 0 oder nicht umrechenbar: Produkt bleibt, wie es ist."""
    if not e.einzelpreis or not (0 < e.einzelpreis < 1_000_000) or preis_text(vorher) == preis_text(e.einzelpreis):
        return
    p = produkt_fuer_eintrag(e)
    f = einheit_faktor(e.einheit, p.einheit, p.inhalt, p.inhalt_einheit) if p else None
    if f:
        kaufdaten_setzen(p, round(e.einzelpreis / f, 9), p.liste_id)

def auto_kandidaten(liste):
    """Für „⚡ Auto“: Produkte unter Mindestmenge → (für diese Liste, Anzahl mit einem anderen Geschäft)."""
    alle = unter_mindest_gruppen(Produkt.query.all())
    passend = [p for p in alle if not p.liste_id or p.liste_id == liste.id]
    return passend, len(alle) - len(passend)

def gruppe_zeilen(p):
    """Alle Zeilen desselben Produkts (andere MHD) – gleicher Name + gleiche Einheit wie
    _gruppen_schluessel(); mindestens p selbst."""
    kandidaten = Produkt.query.filter(Produkt.einheit == p.einheit) if p.einheit else Produkt.query
    return [q for q in kandidaten.all() if _gruppen_schluessel(q) == _gruppen_schluessel(p)] or [p]

def gruppe_bestand(p):
    """(Gesamtmenge, Mindestmenge) des Produkts über alle seine MHD-Zeilen – wie gruppen_summen():
    Mindestmenge = die größte der Zeilen."""
    _, summe, mind = gruppen_summen(gruppe_zeilen(p))[_gruppen_schluessel(p)]
    return round(summe, 3), mind

def mindestmenge_auf_liste(p, liste, ueberall=False):
    """EINZIGE Stelle für „unter Mindestmenge → Einkaufsliste“ – genutzt von „⚡ Auto“, vom Scan-Modus
    „aus“ und vom Ausbuchen in der App (Einstellung mindest_auto_liste). Die Mindestmenge gilt wie in
    unter_mindest_gruppen() je Produkt über alle MHD-Zeilen. Setzt die Fehlmenge mit Produkt-ID auf
    die Liste, wenn das Produkt darunter liegt und dort (ueberall=True: auf keiner Liste) noch offen
    steht. Gibt den neuen Eintrag oder None zurück – ohne Commit."""
    summe, mind = gruppe_bestand(p)
    if summe >= (mind or 0):
        return None
    if offener_eintrag(p, None if ueberall else liste.id):
        return None
    e = Einkaufsliste(liste=liste, name=p.name, menge=round(mind - summe, 3),
                      einheit=p.einheit, produkt_id=p.id, einzelpreis=p.preis)
    db.session.add(e)
    return e

def nachkauf_pruefen(p):
    """Nach dem Ausbuchen: bei eingeschalteter Einstellung „unter Mindestmenge automatisch auf die
    Einkaufsliste“ das Produkt auf die Liste seines Geschäfts bzw. die Ziel-Liste setzen (wenn es auf keiner Liste offen steht).
    Gibt den neuen Eintrag oder None zurück – ohne Commit."""
    s = get_settings()
    if not s.mindest_auto_liste:
        return None
    summe, mind = gruppe_bestand(p)
    if summe >= (mind or 0):
        return None  # keine Liste anlegen, wenn es nichts nachzukaufen gibt
    return mindestmenge_auf_liste(p, ziel_liste(p), ueberall=True)

# ── Einkaufsliste per Scan ──
# Leere Packung scannen → auf die Liste (Listen-Seite und Scan-Event Modus „liste“); im Laden scannen →
# abhaken, eingebucht wird erst zu Hause mit „📦 Alle buchen“. Die Zeile wählt scan_reihenfolge().

def scan_auf_liste(p, code, liste, menge=None):
    """Gescanntes Produkt verknüpft auf die Liste setzen. Menge: angegeben, sonst die Fehlmenge bis zur
    Mindestmenge (über alle MHD-Zeilen), sonst eine Packung (bei g/ml die Packungsgröße), notfalls 1.
    Ob es schon auf einer Liste steht, prüft der Aufrufer. Gibt den Eintrag zurück – ohne Commit."""
    summe, mind = gruppe_bestand(p)
    fehlend = round((mind or 0) - summe, 3)
    anzahl = round(menge or (fehlend if fehlend > 0 else None) or scan_zubuchmenge(p, code) or 1, 3)
    e = Einkaufsliste(liste=liste, name=p.name, menge=anzahl, einheit=p.einheit or "", produkt_id=p.id,
                      einzelpreis=p.preis)
    db.session.add(e)
    return e

def scan_eintrag_offen(p, liste_id):
    """Offener Eintrag dieser Liste zum gescannten Produkt: verknüpft mit einer seiner Zeilen (anderes MHD)
    oder – als Freitext – mit genau gleichem Namen wie beim Buchen (_einkauf_name_schluessel). None = keiner."""
    zeilen_ids = {q.id for q in gruppe_zeilen(p)}
    schluessel = _einkauf_name_schluessel(p.name)
    offen = (Einkaufsliste.query.filter_by(liste_id=liste_id, erledigt=False)
             .order_by(Einkaufsliste.position, Einkaufsliste.hinzugefuegt, Einkaufsliste.id).all())
    return (next((e for e in offen if e.produkt_id in zeilen_ids), None)
            or next((e for e in offen if not e.produkt_id and _einkauf_name_schluessel(e.name) == schluessel), None))

def scan_abhaken(p, code, liste, offen):
    """Im Laden gescannt → abhaken, noch nicht einbuchen. Je Scan eine Packung: Stehen 3 Milch auf der Liste,
    bleiben nach dem ersten Scan 2 offen, die gescannte kommt zu den erledigten – weitere Scans sammeln sich in
    demselben erledigten Eintrag. offen = Eintrag aus scan_eintrag_offen(); None = steht nicht auf der Liste,
    trotzdem als gekauft eintragen. Passt die Einheit nicht (z. B. „2 l“ bei Packungen) oder ist die
    Packungsgröße unbekannt, wird der ganze Eintrag abgehakt.
    Gibt (erledigter Eintrag, gescannte Menge, Rest offen oder None) zurück – ohne Commit."""
    einheit = (offen.einheit if offen else p.einheit) or ""
    stueck = scan_zubuchmenge(p, code) if einheit == (p.einheit or "") else None
    if offen is not None and not offen.produkt_id:
        offen.produkt_id = p.id  # Freitext mit gleichem Namen: „📦 Alle buchen“ bucht dann genau hierher
    zeilen_ids = {q.id for q in gruppe_zeilen(p)}
    gekauft = (Einkaufsliste.query.filter(Einkaufsliste.liste_id == liste.id, Einkaufsliste.erledigt == True,  # noqa: E712
                                          Einkaufsliste.in_bestand == False,  # noqa: E712
                                          Einkaufsliste.produkt_id.in_(zeilen_ids), Einkaufsliste.einheit == einheit)
               .order_by(Einkaufsliste.id).first())
    if offen is None:
        menge = stueck or 1
    elif not stueck or stueck >= (offen.menge or 0):
        menge = offen.menge or 0     # letzte Packung bzw. ganzer Eintrag
        if not gekauft:
            offen.erledigt = True
            return offen, menge, None
        db.session.delete(offen)
        offen = None
    else:
        menge = stueck
        offen.menge = round(offen.menge - stueck, 3)
    if gekauft:
        gekauft.menge = round((gekauft.menge or 0) + menge, 3)
    else:
        vorlage = offen or p
        gekauft = Einkaufsliste(liste=liste, name=vorlage.name, menge=round(menge, 3), einheit=einheit,
                                einzelpreis=offen.einzelpreis if offen else preis_fuer_eintrag(p, einheit),
                                erledigt=True,
                                produkt_id=offen.produkt_id if offen else p.id,
                                position=offen.position if offen else 0)
        db.session.add(gekauft)
    return gekauft, menge, offen

def einkauf_produkte_verknuepfen(cur):
    """Migration: bestehende Listeneinträge mit dem Produkt gleichen Namens verknüpfen (gleiche Einheit
    bevorzugt). Einträge ohne eindeutigen Namenstreffer bleiben Freitext. cur = sqlite3-Cursor."""
    cur.execute("SELECT id, name, einheit FROM produkt")
    produkte = {}
    for pid, name, einheit in cur.fetchall():
        produkte.setdefault(_einkauf_name_schluessel(name), []).append((pid, einheit or ""))
    cur.execute("SELECT id, name, einheit FROM einkaufsliste WHERE produkt_id IS NULL")
    for eid, name, einheit in cur.fetchall():
        kandidaten = sorted(produkte.get(_einkauf_name_schluessel(name), []))
        if not kandidaten:
            continue
        gleich = [k for k in kandidaten if k[1] == (einheit or "")]
        cur.execute("UPDATE einkaufsliste SET produkt_id=? WHERE id=?", ((gleich or kandidaten)[0][0], eid))

# ── Routen: Einkaufslisten ────────────────────────────────────────────────────

@app.route("/einkauf")
def einkauf():
    listen = EinkaufsListe.query.order_by(EinkaufsListe.erstellt.desc()).all()
    unter_mindest = unter_mindest_gruppen(Produkt.query.all())
    nicht_zugeordnet = Produkt.query.filter_by(kategorie="Nicht zugeordnet").all()
    einkauf_count = Einkaufsliste.query.filter_by(erledigt=False).count()
    return render_template("einkauf_uebersicht.html",
        listen=listen, unter_mindest=unter_mindest,
        nicht_zugeordnet=nicht_zugeordnet, einkauf_count=einkauf_count)

@app.route("/einkauf/neu", methods=["POST"])
def einkauf_liste_neu():
    name = request.form.get("name", "").strip()
    if name:
        l = EinkaufsListe(name=name)
        db.session.add(l)
        db.session.commit()
        flash(f"Liste '{name}' erstellt.", "success")
        return redirect(url_for("einkauf_liste", liste_id=l.id))
    return redirect(url_for("einkauf"))

@app.route("/einkauf/liste/<int:liste_id>")
def einkauf_liste(liste_id):
    liste = EinkaufsListe.query.get_or_404(liste_id)
    alle_listen = EinkaufsListe.query.order_by(EinkaufsListe.erstellt.desc()).all()
    unter_mindest, _ = auto_kandidaten(liste)
    offene = Einkaufsliste.query.filter_by(liste_id=liste_id, erledigt=False).order_by(Einkaufsliste.position, Einkaufsliste.hinzugefuegt).all()
    erledigte = Einkaufsliste.query.filter_by(liste_id=liste_id, erledigt=True).all()
    # Wohin würde gebucht? e.produkt = None → beim Einbuchen entstünde „Nicht zugeordnet“ (Zuordnen anbieten);
    # e.produkt_anders = verknüpftes Produkt heißt anders als der Eintrag (anzeigen, damit es keine Überraschung gibt)
    produkte = Produkt.query.all()
    for e in offene + erledigte:
        e.produkt = None if e.in_bestand else produkt_fuer_eintrag(e, produkte)
        e.produkt_anders = bool(e.produkt) and (_einkauf_name_schluessel(e.produkt.name) != _einkauf_name_schluessel(e.name)
                                                or (e.produkt.einheit or "") != (e.einheit or ""))
    gesamtpreis = sum(i.gesamtpreis or 0 for i in offene + erledigte)
    einkauf_count = Einkaufsliste.query.filter_by(erledigt=False).count()
    return render_template("einkauf.html",
        liste=liste, alle_listen=alle_listen,
        offene=offene, erledigte=erledigte,
        unter_mindest=unter_mindest,
        gesamtpreis=gesamtpreis,
        einkauf_count=einkauf_count)

@app.route("/einkauf/liste/<int:liste_id>/loeschen", methods=["POST"])
def einkauf_liste_loeschen(liste_id):
    l = EinkaufsListe.query.get_or_404(liste_id)
    name = l.name
    # Kein Verweis darf stehen bleiben: SQLite vergibt die ID der gelöschten Liste evtl. neu
    Produkt.query.filter_by(liste_id=liste_id).update({"liste_id": None})
    db.session.delete(l)
    db.session.commit()
    flash(f"Liste '{name}' wurde gelöscht.", "info")
    return redirect(url_for("einkauf"))

@app.route("/einkauf/liste/<int:liste_id>/hinzufuegen", methods=["POST"])
def einkauf_hinzufuegen(liste_id):
    name = request.form.get("name", "").strip()
    if name:
        preis_str = request.form.get("einzelpreis", "").strip()
        einzelpreis = float(preis_str.replace(",", ".")) if preis_str else None
        # Aus der Übersicht (🛒) kommt die Produkt-ID mit; nur ein existierendes Produkt verknüpfen
        produkt_id = request.form.get("produkt_id", type=int)
        if produkt_id and not Produkt.query.get(produkt_id):
            produkt_id = None
        e = Einkaufsliste(
            liste_id=liste_id,
            name=name,
            menge=float(request.form.get("menge", 1)),
            einheit=request.form.get("einheit", "Stück"),
            einzelpreis=einzelpreis,
            produkt_id=produkt_id
        )
        if e.einzelpreis is None:
            e.einzelpreis = preis_fuer_eintrag(produkt_fuer_eintrag(e), e.einheit)
        else:
            preis_am_produkt_merken(e)
        db.session.add(e)
        db.session.commit()
    return redirect(url_for("einkauf_liste", liste_id=liste_id))

@app.route("/einkauf/liste/<int:liste_id>/auto", methods=["POST"])
def einkauf_auto(liste_id):
    liste = EinkaufsListe.query.get_or_404(liste_id)
    unter_mindest, andere = auto_kandidaten(liste)
    hinzugefuegt = sum(1 for p in unter_mindest if mindestmenge_auf_liste(p, liste))
    db.session.commit()
    flash(f"{hinzugefuegt} Artikel hinzugefügt."
          + (f" {andere} weitere unter Mindestmenge gibt es in einem anderen Geschäft." if andere else ""), "success")
    return redirect(url_for("einkauf_liste", liste_id=liste_id))

@app.route("/einkauf/liste/<int:liste_id>/scan", methods=["POST"])
def einkauf_scan(liste_id):
    """Scan auf der Listen-Seite (AJAX). aktion: auf_liste = leere Packung → auf diese Liste;
    abhaken = im Laden gescannt; gekauft = steht nicht drauf, nach Rückfrage trotzdem als gekauft eintragen.
    status: ok (Seite neu laden) | info (nur Meldung) | nicht_auf_liste (nachfragen) | unbekannt."""
    liste = EinkaufsListe.query.get_or_404(liste_id)
    code = re.sub(r"\D", "", request.form.get("code") or "")
    aktion = request.form.get("aktion")
    if aktion not in ("auf_liste", "abhaken", "gekauft"):
        return jsonify({"fehler": "Unbekannte Aktion."}), 400
    if not (6 <= len(code) <= 14):
        return jsonify({"fehler": "Ungültiger Barcode."}), 400
    kandidaten = produkte_mit_barcode(code)
    if not kandidaten:
        # Zum Hinzufügen den Namen aus Open Food Facts vorschlagen; im Laden zählt Tempo, da nicht nachschlagen
        daten = openfoodfacts_abrufen(code)[0] if aktion == "auf_liste" else None
        return jsonify({"status": "unbekannt", "code": code, "name": (daten or {}).get("name") or ""})
    p = scan_reihenfolge(kandidaten)[0]  # dieselbe Zeile wie beim Scan an der Suche
    offen = scan_eintrag_offen(p, liste.id)
    if aktion == "auf_liste":
        if offen:
            return jsonify({"status": "info", "meldung": f"„{offen.name}“ steht schon auf der Liste."})
        e = scan_auf_liste(p, code, liste)
        db.session.commit()
        return jsonify({"status": "ok", "meldung": f"✔ „{p.name}“ steht jetzt auf der Liste "
                                                   f"({zahl_de(e.menge, 3)} {e.einheit}).".replace(" )", ")")})
    if offen is None and aktion == "abhaken":
        return jsonify({"status": "nicht_auf_liste", "name": p.name})
    gekauft, menge, rest = scan_abhaken(p, code, liste, offen)
    db.session.commit()
    was = f"„{gekauft.name}“ ({zahl_de(menge, 3)} {gekauft.einheit})".replace(" )", ")")
    if offen is None:
        meldung = f"✔ {was} als gekauft eingetragen."
    elif rest:
        meldung = f"✔ {was} abgehakt – noch {zahl_de(rest.menge, 3)} {rest.einheit} offen.".replace("  ", " ")
    else:
        meldung = f"✔ {was} abgehakt."
    return jsonify({"status": "ok", "meldung": meldung})

@app.route("/einkauf/item/<int:id>/erledigt", methods=["POST"])
def einkauf_erledigt(id):
    e = Einkaufsliste.query.get_or_404(id)
    e.erledigt = True
    liste_id = e.liste_id
    # Preis aktualisieren falls angegeben
    preis_str = request.form.get("einzelpreis", "").strip()
    if preis_str:
        vorher = e.einzelpreis
        try:
            e.einzelpreis = float(preis_str.replace(",", "."))
            preis_am_produkt_merken(e, vorher)
        except ValueError: pass
    # Optional: in Bestand buchen (nicht doppelt, z. B. bei Doppelklick)
    if request.form.get("in_bestand") and not e.in_bestand:
        eintrag_produkt_aus_formular(e)
        p, neu = eintrag_in_bestand(e)
        if neu:
            flash(f"'{e.name}' neu im Vorrat angelegt (Nicht zugeordnet) – bitte Kategorie ergänzen.", "info")
        else:
            flash(f"'{e.name}' erledigt – Bestand{_buchungsziel(e, p)} um {e.menge} {e.einheit} erhöht.", "success")
    db.session.commit()
    return redirect(url_for("einkauf_liste", liste_id=liste_id))

def eintrag_produkt_aus_formular(e):
    """„Vorhandenem Produkt zuordnen“ beim Einbuchen: gewähltes Produkt (Formularfeld produkt_id) am Eintrag
    merken – nur ein existierendes. Ohne Auswahl bleibt alles wie es ist."""
    pid = request.form.get("produkt_id", type=int)
    if pid and Produkt.query.get(pid):
        e.produkt_id = pid

def _buchungsziel(e, p):
    """„ von „Milch 3,5 %““ für die Meldung, wenn das Produkt anders heißt als der Listeneintrag."""
    return f" von „{p.name}“" if _einkauf_name_schluessel(p.name) != _einkauf_name_schluessel(e.name) else ""

@app.route("/einkauf/item/<int:id>/zuordnen", methods=["POST"])
def einkauf_zuordnen(id):
    """Listeneintrag einem vorhandenen Produkt zuordnen – beim Einbuchen wird dann dorthin gebucht
    statt ein neues Produkt „Nicht zugeordnet“ anzulegen."""
    e = Einkaufsliste.query.get_or_404(id)
    pid = request.form.get("produkt_id", type=int)
    p = Produkt.query.get(pid) if pid else None
    if p:
        e.produkt_id = p.id
        db.session.commit()
        flash(f"'{e.name}' wird beim Einbuchen zu „{p.name}“ gebucht.", "success")
    return redirect(url_for("einkauf_liste", liste_id=e.liste_id))

@app.route("/einkauf/item/<int:id>/rueckgaengig", methods=["POST"])
def einkauf_rueckgaengig(id):
    e = Einkaufsliste.query.get_or_404(id)
    e.erledigt = False
    e.in_bestand = False
    db.session.commit()
    return redirect(url_for("einkauf_liste", liste_id=e.liste_id))

@app.route("/einkauf/item/<int:id>/bestand_nachbuchen", methods=["POST"])
def einkauf_bestand_nachbuchen(id):
    e = Einkaufsliste.query.get_or_404(id)
    if not e.in_bestand:
        eintrag_produkt_aus_formular(e)
        p, neu = eintrag_in_bestand(e)
        if neu:
            flash(f"'{e.name}' neu im Vorrat angelegt (Nicht zugeordnet).", "info")
        else:
            flash(f"'{e.name}' nachgebucht – Bestand{_buchungsziel(e, p)} um {e.menge} {e.einheit} erhöht.", "success")
        db.session.commit()
    return redirect(url_for("einkauf_liste", liste_id=e.liste_id))

@app.route("/einkauf/liste/<int:liste_id>/sortieren", methods=["POST"])
def einkauf_sortieren(liste_id):
    """Speichert neue Reihenfolge per Drag & Drop (JSON-Liste von IDs)."""
    import json as _json
    reihenfolge = json.loads(request.data or "[]")
    for pos, item_id in enumerate(reihenfolge):
        e = Einkaufsliste.query.get(item_id)
        if e and e.liste_id == liste_id:
            e.position = pos
    db.session.commit()
    return "", 204

@app.route("/einkauf/item/<int:id>/loeschen", methods=["POST"])
def einkauf_loeschen(id):
    e = Einkaufsliste.query.get_or_404(id)
    liste_id = e.liste_id
    db.session.delete(e)
    db.session.commit()
    return redirect(url_for("einkauf_liste", liste_id=liste_id))

@app.route("/einkauf/liste/<int:liste_id>/alle_buchen", methods=["POST"])
def einkauf_alle_buchen(liste_id):
    """Alle erledigten Artikel auf einmal in Bestand buchen."""
    erledigte = Einkaufsliste.query.filter_by(liste_id=liste_id, erledigt=True, in_bestand=False).all()
    gebucht = 0
    neu_angelegt = 0
    produkte = Produkt.query.all()  # einmal laden statt je Eintrag
    for e in erledigte:
        _, neu = eintrag_in_bestand(e, produkte)
        if neu:
            neu_angelegt += 1
        else:
            gebucht += 1
    db.session.commit()
    flash(f"{gebucht} Artikel gebucht, {neu_angelegt} neu angelegt.", "success")
    return redirect(url_for("einkauf_liste", liste_id=liste_id))

@app.route("/einkauf/liste/<int:liste_id>/leeren", methods=["POST"])
def einkauf_leeren(liste_id):
    Einkaufsliste.query.filter_by(liste_id=liste_id, erledigt=True).delete()
    db.session.commit()
    flash("Erledigte Artikel gelöscht.", "info")
    return redirect(url_for("einkauf_liste", liste_id=liste_id))

@app.route("/einkauf/item/<int:id>/preis", methods=["POST"])
def einkauf_preis(id):
    e = Einkaufsliste.query.get_or_404(id)
    preis_str = request.form.get("einzelpreis", "").strip()
    vorher = e.einzelpreis
    try:
        e.einzelpreis = float(preis_str.replace(",", ".")) if preis_str else None
        preis_am_produkt_merken(e, vorher)
    except ValueError: pass
    db.session.commit()
    return redirect(url_for("einkauf_liste", liste_id=e.liste_id))


# ── Routen: Rezepte ────────────────────────────────────────────────────────────

EINHEITEN = ['Stück', 'g', 'kg', 'ml', 'l', 'EL', 'TL', 'Prise', 'Packung', 'Dose', 'Tasse']

# Saison & Anlass: feste Auswahl (Reihenfolge = Anzeige), dazu eigene Anlässe ohne Datum (🏷️)
ANLAESSE = [("Frühling", "🌷"), ("Sommer", "☀️"), ("Herbst", "🍂"), ("Winter", "❄️"),
            ("Ostern", "🐣"), ("Weihnachten", "🎄"), ("Silvester", "🎆"), ("Fasching", "🎭"),
            ("Halloween", "🎃"), ("Grillen", "🍖"), ("Geburtstag", "🎂")]
ANLASS_SYMBOL = dict(ANLAESSE)

@app.template_filter("anlass")
def anlass_text(name):
    """'Herbst' → '🍂 Herbst', eigene Anlässe mit 🏷️."""
    return f"{ANLASS_SYMBOL.get(name, '🏷️')} {name}"

def eigene_anlaesse():
    """Alle schon benutzten eigenen Anlässe (zur Auswahl im Rezept-Formular)."""
    namen = {a for (s,) in db.session.query(Rezept.anlaesse) for a in (s or "").split(",")
             if a and a not in ANLASS_SYMBOL}
    return sorted(namen, key=str.lower)

def anlaesse_aus_form():
    """Angehakte Anlässe + eigene (Feld anlass_neu, kommagetrennt) → Speicherwert.
    Groß/Klein egal (bekannte Schreibweise gewinnt), keine Dubletten, feste in ihrer Reihenfolge zuerst."""
    bekannt = {a.lower(): a for a in eigene_anlaesse()}
    bekannt.update({a.lower(): a for a, _ in ANLAESSE})
    namen = []
    for n in request.form.getlist("anlass") + request.form.get("anlass_neu", "").split(","):
        n = " ".join(n.replace(",", " ").split())[:40]
        n = bekannt.get(n.lower(), n)
        if n and n.lower() not in {x.lower() for x in namen}:
            namen.append(n)
    reihenfolge = [a for a, _ in ANLAESSE]
    namen.sort(key=lambda n: reihenfolge.index(n) if n in ANLASS_SYMBOL else len(reihenfolge))
    return ",".join(namen)

@app.route("/rezepte")
def rezepte():
    alle = Rezept.query.all()
    kat_filter = request.args.get("kategorie", "")
    sort = request.args.get("sort", "neu")

    # Sortierung
    if sort == "name":
        alle = sorted(alle, key=lambda r: r.name.lower())
    elif sort == "kategorie":
        alle = sorted(alle, key=lambda r: (r.kategorie.lower(), r.name.lower()))
    elif sort == "gekocht":  # zuletzt gekochte zuerst, nie gekochte ans Ende
        alle = sorted(alle, key=lambda r: (r.zuletzt_gekocht is None,
                                           -(r.zuletzt_gekocht or date.min).toordinal(), r.name.lower()))
    else:  # neueste
        alle = sorted(alle, key=lambda r: r.erstellt, reverse=True)

    # Filter
    gefiltert = [r for r in alle if not kat_filter or r.kategorie == kat_filter]

    einkauf_count = Einkaufsliste.query.filter_by(erledigt=False).count()
    return render_template("rezepte.html",
        rezepte=alle, gefiltert=gefiltert,
        kat_filter=kat_filter, sort=sort,
        einkauf_count=einkauf_count)

@app.route("/rezept/neu", methods=["GET", "POST"])
def rezept_neu():
    einkauf_count = Einkaufsliste.query.filter_by(erledigt=False).count()
    if request.method == "POST":
        quell_url = request.form.get("quell_url", "").strip()
        r = Rezept(
            name=request.form["name"],
            beschreibung=request.form.get("beschreibung", ""),
            anleitung=request.form.get("anleitung", ""),
            portionen=int(request.form.get("portionen", 4)),
            kategorie=request.form.get("kategorie", "Sonstiges"),
            quell_url=quell_url,
            vorbereitungszeit=form_minuten("vorbereitungszeit"),
            kochzeit=form_minuten("kochzeit"),
            gesamtzeit=form_minuten("gesamtzeit"),
            anlaesse=anlaesse_aus_form(),
        )
        db.session.add(r)
        db.session.flush()
        rezept_bild_aus_formular(r, request.form, request.files)
        # Zutaten speichern
        namen = request.form.getlist("zutat_name")
        mengen = request.form.getlist("zutat_menge")
        einheiten = request.form.getlist("zutat_einheit")
        for n, m, e in zip(namen, mengen, einheiten):
            if n.strip():
                z = RezeptZutat(rezept_id=r.id, name=n.strip(),
                    menge=float(m) if m else 1, einheit=e or "Stück")
                db.session.add(z)
        db.session.commit()
        flash(f"Rezept \'{r.name}\' wurde gespeichert.", "success")
        return redirect(url_for("rezept_detail", id=r.id))
    return render_template("rezept_form.html", rezept=None, einheiten=EINHEITEN, einkauf_count=einkauf_count,
                           anlaesse=ANLAESSE, eigene_anlaesse=eigene_anlaesse())

@app.route("/rezept/<int:id>")
def rezept_detail(id):
    r = Rezept.query.get_or_404(id)
    einkauf_count = Einkaufsliste.query.filter_by(erledigt=False).count()
    listen = EinkaufsListe.query.order_by(EinkaufsListe.erstellt.desc()).all()
    # Vorrat-Abgleich (Einheiten umgerechnet, alle Lagerorte, gemerkte Zuordnungen)
    # „🍳 Gekocht“: Ergebnis der letzten Abbuchung; ?kochen=<Personen> (Essensplaner) öffnet den Dialog
    gekocht_token = request.args.get("gekocht", "")
    gekocht = koch_ergebnis(gekocht_token, r.id)
    kochen = request.args.get("kochen")
    koch_woche = request.args.get("woche", type=int) if request.args.get("von") == "essensplan" else None
    # Portionen-Umrechner: ?portionen=<n> (sonst die Personen aus dem Essensplan bzw. die des Rezepts)
    portionen, faktor = koch_portionen(request.args.get("portionen") or kochen, r)
    produkte = Produkt.query.all()
    abgleich = rezept_abgleich(r, faktor, produkte=produkte)
    produkt_namen = sorted({(p.name or "").strip() for p in produkte if (p.name or "").strip()},
                           key=lambda n: n.lower())
    return render_template("rezept_detail.html", rezept=r, abgleich=abgleich,
        produkt_namen=produkt_namen, portionen=portionen, faktor=faktor,
        einkauf_count=einkauf_count, listen=listen,
        mahlzeiten=MAHLZEITEN, heute=date.today(),
        gekocht=gekocht, gekocht_token=gekocht_token,
        koch_auto=bool(kochen), koch_woche=koch_woche)

@app.route("/rezept/<int:id>/bearbeiten", methods=["GET", "POST"])
def rezept_bearbeiten(id):
    r = Rezept.query.get_or_404(id)
    einkauf_count = Einkaufsliste.query.filter_by(erledigt=False).count()
    if request.method == "POST":
        r.name = request.form["name"]
        r.beschreibung = request.form.get("beschreibung", "")
        r.anleitung = request.form.get("anleitung", "")
        r.portionen = int(request.form.get("portionen", 4))
        r.kategorie = request.form.get("kategorie", "Sonstiges")
        r.vorbereitungszeit = form_minuten("vorbereitungszeit")
        r.kochzeit = form_minuten("kochzeit")
        r.gesamtzeit = form_minuten("gesamtzeit")
        r.anlaesse = anlaesse_aus_form()
        rezept_bild_aus_formular(r, request.form, request.files)
        # Zutaten neu setzen
        RezeptZutat.query.filter_by(rezept_id=r.id).delete()
        namen = request.form.getlist("zutat_name")
        mengen = request.form.getlist("zutat_menge")
        einheiten = request.form.getlist("zutat_einheit")
        for n, m, e in zip(namen, mengen, einheiten):
            if n.strip():
                z = RezeptZutat(rezept_id=r.id, name=n.strip(),
                    menge=float(m) if m else 1, einheit=e or "Stück")
                db.session.add(z)
        db.session.commit()
        flash(f"Rezept \'{r.name}\' wurde aktualisiert.", "success")
        return redirect(url_for("rezept_detail", id=r.id))
    return render_template("rezept_form.html", rezept=r, einheiten=EINHEITEN, einkauf_count=einkauf_count,
                           anlaesse=ANLAESSE, eigene_anlaesse=eigene_anlaesse())

@app.route("/rezept/<int:id>/loeschen", methods=["POST"])
def rezept_loeschen(id):
    r = Rezept.query.get_or_404(id)
    name = r.name
    rezept_bild_loeschen(r)
    db.session.delete(r)
    db.session.commit()
    flash(f"Rezept \'{name}\' wurde gelöscht.", "info")
    return redirect(url_for("rezepte"))

def posten_zur_liste(posten, liste_id=None):
    """Schreibt (Name, Menge, Einheit)-Posten auf eine Einkaufsliste (ohne liste_id: die älteste,
    notfalls neue Liste „Einkauf“). Gleiche Posten werden zusammengefasst, schon offene Einträge
    gleichen Namens übersprungen. Gibt (anzahl_hinzugefügt, liste) zurück – ohne Commit."""
    try:
        liste = EinkaufsListe.query.get(int(liste_id)) if liste_id else None
    except (TypeError, ValueError):
        liste = None
    if not liste and not liste_id:
        liste = EinkaufsListe.query.order_by(EinkaufsListe.erstellt).first()
    if not liste:
        liste = EinkaufsListe(name="Einkauf")
        db.session.add(liste)
        db.session.flush()
    hinzugefuegt, produkte = 0, Produkt.query.all()
    for name, menge, einheit in posten_zusammenfassen(posten):
        existiert = Einkaufsliste.query.filter_by(liste_id=liste.id, name=name, erledigt=False).first()
        if not existiert:
            e = Einkaufsliste(liste_id=liste.id, name=name, menge=menge, einheit=einheit)
            e.einzelpreis = preis_fuer_eintrag(produkt_fuer_eintrag(e, produkte), einheit)
            db.session.add(e)
            hinzugefuegt += 1
    return hinzugefuegt, liste

def rezept_zur_liste(rezept, liste_id=None, faktor=1.0):
    """Fügt fehlende (nach faktor skalierte) Zutaten eines Rezepts zu einer Liste hinzu.
    Gibt (anzahl_hinzugefügt, liste) zurück."""
    # Fehlmengen aus dem Abgleich: bekannte Produkte in ihrer Einheit (ganze Packungen),
    # unbekannte Zutaten mit der Rezeptmenge
    return posten_zur_liste([a["einkauf"] for a in rezept_abgleich(rezept, faktor) if a["einkauf"]],
                            liste_id)

@app.route("/rezept/<int:id>/einkaufen", methods=["POST"])
def rezept_einkaufen(id):
    r = Rezept.query.get_or_404(id)
    portionen, faktor = koch_portionen(request.form.get("portionen"), r)
    hinzugefuegt, liste = rezept_zur_liste(r, request.form.get("liste_id"), faktor)
    db.session.commit()
    flash(f"{hinzugefuegt} fehlende Zutaten zur Liste '{liste.name}' hinzugefügt.", "success")
    if portionen != (r.portionen or 1):
        return redirect(url_for("rezept_detail", id=id, portionen=portionen))
    return redirect(url_for("rezept_detail", id=id))

def koch_portionen(wert, rezept):
    """Portionen aus Formular/URL (1–999, sonst die des Rezepts) → (portionen, faktor)."""
    basis = rezept.portionen or 1
    try:
        portionen = int(wert)
    except (TypeError, ValueError):
        portionen = basis
    if not 1 <= portionen <= 999:
        portionen = basis
    return portionen, portionen / basis

@app.route("/rezept/<int:id>/gekocht/vorschau")
def rezept_gekocht_vorschau(id):
    """Vorschau für den „🍳 Gekocht“-Dialog (HTML-Ausschnitt, wird per fetch geladen)."""
    r = Rezept.query.get_or_404(id)
    portionen, faktor = koch_portionen(request.args.get("portionen"), r)
    return render_template("_gekocht_vorschau.html", plan=koch_abbuchung(r, faktor), portionen=portionen)

@app.route("/rezept/<int:id>/gekocht", methods=["POST"])
def rezept_gekocht(id):
    """„🍳 Gekocht“: Zutaten aus dem Vorrat abbuchen, Zähler und Datum setzen.
    Das Ergebnis (Fehlendes, Rückgängig) zeigt danach die Rezeptseite."""
    r = Rezept.query.get_or_404(id)
    portionen, faktor = koch_portionen(request.form.get("portionen"), r)
    # In der Vorschau angebotene, aber abgewählte Zutaten nicht abbuchen
    ids = lambda name: {int(x) for x in request.form.getlist(name) if x.isdigit()}
    plan = koch_abbuchung(r, faktor, ohne=ids("angeboten") - ids("zutat"))
    undo = koch_abbuchung_speichern(r, plan)
    woche = request.form.get("woche", type=int) if request.form.get("von") == "essensplan" else None
    token = koch_ergebnis_merken({"rezept_id": r.id, "portionen": portionen, "posten": plan["posten"],
                                  "einkauf": plan["einkauf"], "undo": undo, "liste": "", "woche": woche})
    return redirect(url_for("rezept_detail", id=r.id, gekocht=token))

@app.route("/rezept/<int:id>/gekocht/einkaufen", methods=["POST"])
def rezept_gekocht_einkaufen(id):
    """Nach „Gekocht“: ausgewählte fehlende Zutaten (und Reste) auf eine Einkaufsliste setzen."""
    r = Rezept.query.get_or_404(id)
    token = request.form.get("token", "")
    erg = koch_ergebnis(token, r.id)
    if not erg:
        flash("Das Koch-Ergebnis ist nicht mehr verfügbar – bitte „Fehlende Zutaten hinzufügen“ nutzen.", "warning")
        return redirect(url_for("rezept_detail", id=r.id))
    gewaehlt = {int(x) for x in request.form.getlist("posten") if x.isdigit()}
    posten = [p for i, p in enumerate(erg["einkauf"]) if i in gewaehlt]
    if not posten:
        flash("Keine Zutat ausgewählt.", "info")
        return redirect(url_for("rezept_detail", id=r.id, gekocht=token))
    anzahl, liste = posten_zur_liste(posten, request.form.get("liste_id"))
    db.session.commit()
    erg["liste"] = liste.name
    flash(f"{anzahl} Zutaten zur Liste '{liste.name}' hinzugefügt.", "success")
    return redirect(url_for("rezept_detail", id=r.id, gekocht=token))

@app.route("/rezept/<int:id>/gekocht/rueckgaengig", methods=["POST"])
def rezept_gekocht_rueckgaengig(id):
    """Letztes „Gekocht“ zurücknehmen: Bestände, Zähler und Datum wie vorher."""
    r = Rezept.query.get_or_404(id)
    erg = koch_ergebnis(request.form.get("token", ""), r.id, entnehmen=True)
    if not erg:
        flash("Rückgängig ist nicht mehr möglich.", "warning")
        return redirect(url_for("rezept_detail", id=r.id))
    uebersprungen = koch_abbuchung_zuruecknehmen(r, erg["undo"])
    if uebersprungen:
        flash(f"Abbuchung zurückgenommen – {uebersprungen} Produkt(e) wurden inzwischen geändert "
              "und blieben unverändert.", "warning")
    else:
        flash("Abbuchung zurückgenommen – der Vorrat ist wie vorher.", "success")
    if erg.get("liste"):
        flash(f"Hinweis: die Einträge auf der Einkaufsliste '{erg['liste']}' bleiben stehen.", "info")
    return redirect(url_for("rezept_detail", id=r.id))

@app.route("/zutat/zuordnen", methods=["POST"])
def zutat_zuordnen():
    """Merkt, welches Vorratsprodukt zu einer Zutat gehört (gilt für alle Rezepte):
    Produktname, '__ignorieren__' (nicht prüfen) oder '__auto__' (Zuordnung löschen)."""
    rid = request.form.get("rezept_id", type=int)
    zurueck = url_for("rezept_detail", id=rid) if rid else url_for("rezepte")
    zutat = (request.form.get("zutat") or "").strip()[:200]
    begriff = zutat_begriff(zutat) if zutat else ""
    if not begriff:
        flash("Keine Zutat angegeben.", "danger")
        return redirect(zurueck)
    wahl = (request.form.get("produkt") or "__auto__").strip()[:100]
    eintrag = ZutatZuordnung.query.filter_by(begriff=begriff).first()
    if wahl == "__auto__":
        if eintrag:
            db.session.delete(eintrag)
        meldung = f"„{zutat}“ wird wieder automatisch erkannt."
    else:
        ziel = ""
        if wahl != "__ignorieren__":
            ziel = next((n for n in {(p.name or "").strip() for p in Produkt.query.all()}
                         if n.lower() == wahl.lower()), None)
            if not ziel:
                flash(f"Produkt „{wahl}“ nicht im Vorrat gefunden.", "danger")
                return redirect(zurueck)
        if eintrag:
            eintrag.produkt_name = ziel
        else:
            db.session.add(ZutatZuordnung(begriff=begriff, produkt_name=ziel))
        meldung = (f"„{zutat}“ → {ziel} gemerkt (gilt für alle Rezepte)." if ziel
                   else f"„{zutat}“ wird nicht mehr aus dem Vorrat geprüft.")
    db.session.commit()
    flash(meldung, "success")
    return redirect(zurueck)

@app.route("/rezept/<int:id>/zum-essensplan", methods=["POST"])
def rezept_zum_essensplan(id):
    r = Rezept.query.get_or_404(id)
    try:
        datum = datetime.strptime(request.form.get("datum", ""), "%Y-%m-%d").date()
    except ValueError:
        flash("Ungültiges Datum.", "danger")
        return redirect(url_for("rezept_detail", id=id))
    mahlzeit = request.form.get("mahlzeit", "")
    if mahlzeit not in dict(MAHLZEITEN):
        flash("Ungültige Mahlzeit.", "danger")
        return redirect(url_for("rezept_detail", id=id))
    try:
        personen = int(request.form.get("personen", "") or 0) or None
    except ValueError:
        personen = None

    eintrag = Essensplan.query.filter_by(datum=datum, mahlzeit=mahlzeit).first()
    if eintrag:
        eintrag.rezept_id = r.id
        eintrag.freitext = ""
        eintrag.personen = personen
    else:
        eintrag = Essensplan(datum=datum, mahlzeit=mahlzeit, rezept_id=r.id, personen=personen)
        db.session.add(eintrag)
    db.session.commit()

    # Auto-Sync in den HA-Kalender
    ent = (get_settings().kalender_entity or "").strip()
    if ent and kalender_eintrag_schreiben(ent, eintrag):
        eintrag.cal_synced_at = datetime.utcnow()
        db.session.commit()

    label = dict(MAHLZEITEN).get(mahlzeit, mahlzeit)
    flash(f"'{r.name}' für {datum.strftime('%d.%m.%Y')} ({label}) eingeplant.", "success")
    return redirect(url_for("rezept_detail", id=id))

@app.route("/rezept/pdf-import", methods=["GET", "POST"])
def rezept_pdf_import():
    einkauf_count = Einkaufsliste.query.filter_by(erledigt=False).count()
    extrahierter_text = ""
    abschnitte = {}
    if request.method == "POST":
        pdf = request.files.get("pdf")
        if pdf and pdf.filename.lower().endswith(".pdf"):
            with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
                pdf.save(tmp.name)
                try:
                    extrahierter_text, abschnitte = pdf_text_extrahieren(tmp.name)
                except Exception as ex:
                    flash(f"PDF konnte nicht gelesen werden: {ex}", "danger")
                finally:
                    os.unlink(tmp.name)
        else:
            flash("Bitte eine gültige PDF-Datei hochladen.", "danger")
    return render_template("rezept_pdf_import.html",
        extrahierter_text=extrahierter_text,
        abschnitte=abschnitte,
        # Wie beim Web-Import: jede Zeile in Menge, Einheit und Name zerlegen
        zutaten_liste=[dict(zip(("menge", "einheit", "name"), zutat_parsen(z)))
                       for z in (abschnitte.get("zutaten") or "").splitlines() if z.strip()],
        einheiten=EINHEITEN,
        einkauf_count=einkauf_count)


# ── Web-Import ─────────────────────────────────────────────────────────────────

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept-Language": "de-DE,de;q=0.9,en;q=0.8",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    # Kein "br" (Brotli): requests dekodiert nur gzip/deflate ohne Zusatzpaket.
    # Sonst liefert z.B. Chefkoch Content-Encoding: br -> resp.text ist Binärmüll -> Import scheitert.
    "Accept-Encoding": "gzip, deflate",
    "DNT": "1",
    "Upgrade-Insecure-Requests": "1",
}

def zeit_zu_minuten(wert):
    """ISO-8601-Dauer ('PT1H30M'), Zahl oder Text -> Minuten (int) oder None."""
    if wert is None or isinstance(wert, bool):
        return None
    if isinstance(wert, (int, float)):
        return int(wert) if wert and wert > 0 else None
    s = str(wert).strip()
    if not s:
        return None
    m = re.match(r"^P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$", s, re.I)
    if m and any(m.groups()):
        tage = int(m.group(1) or 0)
        std = int(m.group(2) or 0)
        minu = int(m.group(3) or 0)
        sek = int(m.group(4) or 0)
        total = tage * 1440 + std * 60 + minu + (1 if sek >= 30 else 0)
        return total or None
    # Freitext "1 Std 30 min" / "90 min"
    std = re.search(r"(\d+)\s*(?:std|stunden?|hours?|h)\b", s, re.I)
    minu = re.search(r"(\d+)\s*(?:min|minuten?|minutes?)\b", s, re.I)
    total = 0
    if std:
        total += int(std.group(1)) * 60
    if minu:
        total += int(minu.group(1))
    return total or None

def minuten_formatiert(minu):
    """Minuten -> '1 Std 30 Min' / '45 Min' / ''."""
    try:
        minu = int(minu)
    except (TypeError, ValueError):
        return ""
    if minu <= 0:
        return ""
    h, m = divmod(minu, 60)
    if h and m:
        return f"{h} Std {m} Min"
    if h:
        return f"{h} Std"
    return f"{m} Min"

@app.template_filter("dauer")
def _dauer_filter(minu):
    return minuten_formatiert(minu)

def zeit_label_erkennen(zeile):
    """Erkennt Metazeilen wie 'Zubereitungszeit: 30 min' ->
    ('vorbereitung'|'koch'|'gesamt', minuten) oder None."""
    zl = zeile.lower()
    if not any(k in zl for k in ("zeit", "dauer")):
        return None
    std = re.search(r"(\d+)\s*(?:std|stunden?|h)\b", zl)
    minu = re.search(r"(\d+)\s*(?:min|minuten?)", zl)
    total = 0
    if std:
        total += int(std.group(1)) * 60
    if minu:
        total += int(minu.group(1))
    if not total:
        m = re.search(r"(\d+)", zl)
        if m:
            total = int(m.group(1))
    if not total:
        return None
    if any(k in zl for k in ("vorbereit", "arbeitszeit", "prep")):
        return "vorbereitung", total
    if any(k in zl for k in ("koch", "back", "gar", "cook")):
        return "koch", total
    return "gesamt", total

def form_minuten(name):
    """Liest ein optionales Minuten-Feld aus dem Formular -> int (>0) oder None."""
    v = (request.form.get(name) or "").strip().replace(",", ".")
    if not v:
        return None
    try:
        n = int(float(v))
    except ValueError:
        return None
    return n if n > 0 else None

def html_bereinigen(text):
    """Entfernt HTML-Tags und normalisiert Whitespace."""
    if not text:
        return ""
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s{2,}", " ", text)
    return text.strip()

def menge_parsen(wert):
    """Konvertiert Mengenangaben wie '1/2', '½' in Float."""
    if not wert:
        return 1.0
    wert = str(wert).strip().replace(",", ".")       # "1,5" ist 1.5, nicht 1
    brueche = {"½": 0.5, "¼": 0.25, "¾": 0.75, "⅓": 0.33, "⅔": 0.67}
    for b, f in brueche.items():
        wert = wert.replace(b, str(f))
    # Spanne "60 bis 100" / "1-2": die größere Menge, damit beim Einkauf genug da ist
    spanne = re.match(r"^\s*[\d.]+\s*(?:-|–|bis)\s*([\d.]+)\s*$", wert)
    if spanne:
        wert = spanne.group(1)
    try:
        if "/" in wert:
            z, n = wert.split("/", 1)
            return float(z.strip()) / float(n.strip())
        return float(re.search(r"[\d\.]+", wert).group())
    except:
        return 1.0

# Einheiten, die der Import vor einem Zutatennamen erkennt (eine Liste für Rezept- und PDF-Import)
_IMPORT_EINHEITEN = ["Gramm", "Milliliter", "Liter", "Esslöffel", "Teelöffel", "Päckchen", "Packungen",
                     "g", "kg", "mg", "ml", "cl", "dl", "l", "EL", "TL", "Prisen", "Prise", "Bund", "Stück",
                     "Dosen", "Dose", "Packung", "Pkg", "Pck", "Tassen", "Tasse", "Becher", "Scheibe",
                     "Scheiben", "Zehe", "Zehen", "cm", "Msp", "Zweig", "Zweige", "Stange", "Stangen",
                     "Handvoll", "Glas", "Schuss", "Spritzer", "Knolle", "Kopf", "tbsp", "tsp", "cup",
                     "oz", "lb", "handful", "bunch", "St", "St.", "Stk", "Stk."]
# Längste zuerst, sonst passt "g" auf den Anfang von "Gramm"
EINHEIT_RE = "|".join(re.escape(e) for e in sorted(_IMPORT_EINHEITEN, key=len, reverse=True))
_AUSWAHL_BASIS = {("g", 1.0): "g", ("g", 1000.0): "kg", ("ml", 1.0): "ml", ("ml", 1000.0): "l",
                   ("stück", 1.0): "Stück"}

def _einheit_norm(e):
    """Normalisiert Einheiten-Schreibweisen auf die Dropdown-Werte (über die Einheiten-Tabellen
    von einheit_schluessel/einheit_basis)."""
    e = (e or "").strip().rstrip(".")
    schluessel = einheit_schluessel(e)
    dropdown = {x.lower(): x for x in EINHEITEN}
    if schluessel in dropdown:
        return dropdown[schluessel]
    basis = _AUSWAHL_BASIS.get(einheit_basis(e))
    if basis:
        return basis
    return {"prisen": "Prise", "tassen": "Tasse"}.get(schluessel, e)

def zutat_parsen(text):
    """Zerlegt einen Zutaten-String in Menge, Einheit und Name."""
    text = html_bereinigen(text).strip()
    # "ca. 4 cl Amaretto" → "4 cl Amaretto", "eine Prise Salz" → "1 Prise Salz"
    text = re.sub(r"^(?:ca\.?|circa|etwa|ungefähr)\s+(?=[\d½¼¾⅓⅔])", "", text, flags=re.I)
    text = re.sub(r"^(?:ein|eine|einen)\s+(?=(?:Prise|Bund|Handvoll|Stück|Dose|Packung|Päckchen|Tasse|Becher|Glas"
                  r"|Schuss|Spritzer|Msp|Zweig|Stange|Scheibe|Zehe|Knolle|Kopf)\b)", "1 ", text, flags=re.I)
    # "7 gehäufte EL Brösel" → "7 EL Brösel (gehäufte)"
    text = re.sub(r"^([\d½¼¾⅓⅔][\d,./\-]*)\s+(gehäufte?|gestrichene?|knappe?|große?|kleine?)\s+"
                  r"(EL|TL|Esslöffel|Teelöffel|Tassen?|Dosen?|Becher)\b\s*(.*)$", r"\1 \3 \4 (\2)", text, flags=re.I)
    # "60 bis 100 g Butter" / "1-2 TL Senf": Spanne als eine Mengenangabe behandeln
    text = re.sub(r"^(\d+(?:[.,]\d+)?)\s*(?:-|–|bis)\s*(\d+(?:[.,]\d+)?)(?=\s)", r"\1-\2", text)

    # Kaufland-Format: "300 g | grüner Spargel" oder "4 | TK-Lachsfilets"
    if "|" in text:
        teile = [t.strip() for t in text.split("|", 1)]
        menge_teil = teile[0].strip()
        name_teil  = teile[1].strip() if len(teile) > 1 else ""
        if name_teil:
            # Menge + Einheit im linken Teil parsen
            m = re.match(
                r"^([\d\s\/½¼¾⅓⅔,\.]+)\s*("
                + EINHEIT_RE
                + r")\.?\s*$", menge_teil, re.I)
            if m:
                return menge_parsen(m.group(1)), _einheit_norm(m.group(2)), name_teil
            # Nur Zahl links
            m2 = re.match(r"^([\d½¼¾⅓⅔][,\.\d\s\/]*)\s*$", menge_teil)
            if m2:
                return menge_parsen(m2.group(1)), "Stück", name_teil
            # Linker Teil ist kein Zahlenwert → ganzer Text als Name
            if not re.search(r"\d", menge_teil):
                return 1.0, "Stück", f"{menge_teil} {name_teil}".strip()

    m = re.match(
        r"^([\d\s\/½¼¾⅓⅔,\.\-]+)\s*("
        + EINHEIT_RE
        + r")\.?\s+(.+)$", text, re.I)
    if m:
        menge, einheit = menge_parsen(m.group(1)), _einheit_norm(m.group(2))
        faktor = {"cl": 10, "dl": 100}.get(einheit.lower())   # 4 cl → 40 ml (die Auswahl kennt nur ml/l)
        if faktor:
            menge, einheit = round(menge * faktor, 2), "ml"
        return menge, einheit, m.group(3).strip()
    # Nur Zahl am Anfang
    m2 = re.match(r"^([\d½¼¾⅓⅔][\d\s\/,\.\-]*?)\s+(.+)$", text)
    if m2:
        return menge_parsen(m2.group(1)), "Stück", m2.group(2).strip()

    # Nachgestellte Menge (Lidl-Format): "Frühlingszwiebeln 3 St." / "Cherrytomaten 300 g"
    m3 = re.match(
        r"^(.+?)\s+([\d½¼¾⅓⅔][\d\s\/,\.]*)\s*("
        + EINHEIT_RE
        + r")\.?\s*$", text, re.I)
    if m3:
        return menge_parsen(m3.group(2)), _einheit_norm(m3.group(3)), m3.group(1).strip()

    # Nachgestellte einheit-ohne-Zahl: "Salz Prise" / "Chiliflocken Prise"
    m4 = re.match(r"^(.+?)\s+(Prise|Bund|Handvoll|etwas|nach Geschmack)\.?\s*$", text, re.I)
    if m4:
        if m4.group(2).lower() in ("etwas", "nach geschmack"):   # keine Einheit: "etwas Zitronensaft"
            return 1.0, "Stück", f"{m4.group(2)} {m4.group(1).strip()}"
        return 1.0, m4.group(2), m4.group(1).strip()

    # Nachgestellte Stückzahl ohne Einheit: "Eier 6", "Apfel, süß säuerlich 1" (nicht "Mehl Type 405",
    # und nur kleine Zahlen: "Gouda 48" oder "Zartbitterschokolade 70" meinen Fett/Kakao in Prozent)
    m5 = re.match(r"^(\D.*?)\s+(\d{1,2})$", text)
    if (m5 and int(m5.group(2)) <= 20
            and not re.search(r"\b(type|typ|größe|nr|gr)\.?$", m5.group(1), re.I)):
        return float(m5.group(2)), "Stück", m5.group(1).strip()

    return 1.0, "Stück", text

def schema_org_extrahieren(soup):
    """Extrahiert Rezept aus Schema.org JSON-LD – funktioniert für ~80% aller Rezeptseiten."""
    for tag in soup.find_all("script", type="application/ld+json"):
        try:
            roh = tag.string or tag.get_text() or ""
            # strict=False erlaubt Steuerzeichen (\r\n) im JSON – z.B. Lidl
            # hat unescaped Zeilenumbrüche in recipeInstructions, was sonst crasht
            data = json.loads(roh, strict=False)

            # Alle Kandidaten sammeln: Array, @graph oder einzelnes Objekt
            kandidaten = []
            if isinstance(data, list):
                kandidaten = data
            elif isinstance(data, dict):
                kandidaten = data.get("@graph", [data])

            # Rezept-Objekt finden (@type kann String ODER Liste sein)
            rezept = None
            for d in kandidaten:
                if not isinstance(d, dict):
                    continue
                typ = d.get("@type", "")
                typen = typ if isinstance(typ, list) else [typ]
                if "Recipe" in typen:
                    rezept = d
                    break
            if not rezept:
                continue

            # Zutaten extrahieren
            zutaten_roh = rezept.get("recipeIngredient", [])
            zutaten = []
            for z in zutaten_roh:
                menge, einheit, name = zutat_parsen(str(z))
                zutaten.append({"name": name, "menge": menge, "einheit": einheit})

            # Anleitung – auch HowToSection und HowToStep behandeln
            anleitung_roh = rezept.get("recipeInstructions", [])
            anleitung_zeilen = []

            def schritt_texte(schritt):
                """Gibt Textzeilen aus einem HowToStep/HowToSection/String zurück."""
                if isinstance(schritt, str):
                    t = html_bereinigen(schritt)
                    return [t] if t else []
                if isinstance(schritt, dict):
                    if schritt.get("@type") == "HowToSection":
                        result = []
                        if schritt.get("name"):
                            result.append(f"── {schritt['name']} ──")
                        for sub in schritt.get("itemListElement", []):
                            result.extend(schritt_texte(sub))
                        return result
                    t = html_bereinigen(schritt.get("text") or schritt.get("name") or "")
                    return [t] if t else []
                return []

            if isinstance(anleitung_roh, str):
                anleitung_zeilen = [html_bereinigen(anleitung_roh)]
            elif isinstance(anleitung_roh, list):
                nr = 1
                for schritt in anleitung_roh:
                    for zeile in schritt_texte(schritt):
                        if zeile.startswith("──"):
                            anleitung_zeilen.append(zeile)
                        else:
                            anleitung_zeilen.append(f"{nr}. {zeile}")
                            nr += 1

            # Portionen
            portionen = 4
            port_val = rezept.get("recipeYield", "4")
            port_str = str(port_val[0] if isinstance(port_val, list) else port_val)
            m = re.search(r"\d+", port_str)
            if m:
                portionen = int(m.group())

            # Titel bereinigen (z.B. "Spaghetti – Rezept | Chefkoch" → "Spaghetti")
            titel = html_bereinigen(str(rezept.get("name", "")))
            titel = re.sub(r"\s*[-–|]\s*(Rezept|Recipe).*$", "", titel, flags=re.I).strip()

            beschreibung = html_bereinigen(str(rezept.get("description", "")))[:300]

            return {
                "titel": titel,
                "beschreibung": beschreibung,
                "portionen": portionen,
                "zutaten": zutaten,
                "anleitung": "\n".join(anleitung_zeilen),
                "vorbereitungszeit": zeit_zu_minuten(rezept.get("prepTime")),
                "kochzeit": zeit_zu_minuten(rezept.get("cookTime")),
                "gesamtzeit": zeit_zu_minuten(rezept.get("totalTime")),
                "bild_url": _schema_bild(rezept.get("image")),
                "quelle": "schema.org",
            }
        except Exception:
            continue
    return None

def _schema_bild(wert):
    """schema.org „image“ (Text, Liste oder ImageObject) → erste Bild-Adresse oder ''."""
    if isinstance(wert, list):
        for w in wert:
            adresse = _schema_bild(w)
            if adresse:
                return adresse
        return ""
    if isinstance(wert, dict):
        return _schema_bild(wert.get("url") or wert.get("contentUrl") or "")
    return str(wert or "").strip()

def fallback_extrahieren(soup, url):
    """Fallback-Extraktion für Seiten ohne Schema.org über HTML-Heuristiken."""
    ergebnis = {"titel": "", "beschreibung": "", "portionen": 4,
                "zutaten": [], "anleitung": "", "quelle": "fallback"}

    # Titel – og:title als erste Wahl
    og_title = soup.find("meta", attrs={"property": "og:title"})
    if og_title and og_title.get("content"):
        ergebnis["titel"] = og_title["content"].strip()
        ergebnis["titel"] = re.sub(r"\s*[-–|]\s*(Rezept|Recipe).*$", "", ergebnis["titel"], flags=re.I).strip()
    if not ergebnis["titel"]:
        for sel in ["h1.recipe-title", "h1.o-headline", "h1[class*=recipe]",
                    "h1[class*=title]", "h1", "h2"]:
            el = soup.select_one(sel)
            if el:
                ergebnis["titel"] = el.get_text(strip=True)
                break

    # Zutaten: erweiterte Selektoren
    zutaten_container = None
    for sel in [
        "[class*=ingredient-list]", "[class*=ingredients-list]",
        "[class*=IngredientList]", "[class*=ingredientList]",
        ".ingredients", ".recipe-ingredients", "#ingredients",
        "[class*=ingredient]", "[itemprop=recipeIngredient]",
        "[class*=zutat]", "[class*=Zutat]",
    ]:
        zutaten_container = soup.select_one(sel)
        if zutaten_container:
            break

    if zutaten_container:
        for li in zutaten_container.find_all(["li", "p", "span", "div"]):
            # Nur direkte Kinder-Texte, keine Duplikate durch Verschachtelung
            if li.find(["li", "ul"]):
                continue
            text = li.get_text(strip=True)
            if text and 2 < len(text) < 150:
                menge, einheit, name = zutat_parsen(text)
                ergebnis["zutaten"].append({"name": name, "menge": menge, "einheit": einheit})

    # Anleitung: erweiterte Selektoren
    anleitung_container = None
    for sel in [
        "[class*=preparation-steps]", "[class*=recipe-steps]",
        "[class*=InstructionList]", "[class*=instructionList]",
        "[class*=step-list]", "[class*=stepList]",
        ".instructions", ".recipe-instructions", "#instructions",
        ".preparation", "[class*=instruction]", "[class*=direction]",
        "[itemprop=recipeInstructions]", "[class*=zubereitung]",
    ]:
        anleitung_container = soup.select_one(sel)
        if anleitung_container:
            break

    if anleitung_container:
        schritte = []
        for li in anleitung_container.find_all(["li", "p"]):
            text = li.get_text(strip=True)
            if text and len(text) > 15:
                schritte.append(text)
        if schritte:
            ergebnis["anleitung"] = "\n".join(f"{i}. {s}" for i, s in enumerate(schritte, 1))

    return ergebnis

def kaufland_extrahieren(soup):
    """Parser für filiale.kaufland.de – Schema.org zuerst, dann HTML-Fallback."""

    # 1. Schema.org versuchen (Kaufland hat oft valides JSON-LD)
    schema = schema_org_extrahieren(soup)
    if schema and schema.get("titel") and (schema.get("zutaten") or schema.get("anleitung")):
        schema["quelle"] = "kaufland+schema"
        return schema

    ergebnis = schema or {"titel": "", "beschreibung": "", "portionen": 4,
                          "zutaten": [], "anleitung": "", "quelle": "kaufland"}
    ergebnis["quelle"] = "kaufland"

    # Titel
    if not ergebnis.get("titel"):
        for sel in ["h1", ".recipe-hero__title", "[class*=recipe-title]", "[class*=recipe-name]"]:
            el = soup.select_one(sel)
            if el:
                ergebnis["titel"] = el.get_text(strip=True)
                break

    # Beschreibung
    if not ergebnis.get("beschreibung"):
        for attr in [{"name": "description"}, {"property": "og:description"}]:
            meta = soup.find("meta", attrs=attr)
            if meta and meta.get("content"):
                ergebnis["beschreibung"] = meta["content"][:300].strip()
                break

    # Portionen
    if ergebnis.get("portionen", 4) == 4:
        for el in soup.select("[class*=portion], [class*=serving], [class*=yield], [class*=personen]"):
            m = re.search(r"(\d+)", el.get_text())
            if m:
                ergebnis["portionen"] = int(m.group(1))
                break

    # Zutaten (wenn Schema.org keine hatte)
    if not ergebnis.get("zutaten"):
        # Tabelle Menge | Zutat
        for row in soup.select("tr"):
            cells = row.find_all(["td", "th"])
            if len(cells) >= 2:
                menge_text = cells[0].get_text(strip=True)
                name_text  = cells[1].get_text(strip=True)
                if name_text and len(name_text) > 1 and not re.match(r"^(Menge|Zutat|Ingredient)", name_text, re.I):
                    menge, einheit, name = zutat_parsen(f"{menge_text} {name_text}")
                    ergebnis["zutaten"].append({"name": name, "menge": menge, "einheit": einheit})

    if not ergebnis.get("zutaten"):
        for sel in ["[class*=ingredient]", "[class*=zutat]", "[class*=recipe-ingredient]"]:
            items = soup.select(f"{sel} li, {sel}")
            for li in items:
                if li.find(["li", "ul"]):
                    continue
                text = li.get_text(strip=True)
                if text and 2 < len(text) < 120:
                    menge, einheit, name = zutat_parsen(text)
                    ergebnis["zutaten"].append({"name": name, "menge": menge, "einheit": einheit})
            if ergebnis.get("zutaten"):
                break

    # Zutaten: Pipe-Format "300 g | grüner Spargel" (typisch Kaufland)
    if not ergebnis.get("zutaten"):
        zutaten_pipe = []
        for el in soup.find_all(string=re.compile(r"\|")):
            zeile = el.strip()
            if "|" in zeile and 2 < len(zeile) < 150:
                menge, einheit, name = zutat_parsen(zeile)
                if name and name not in [z["name"] for z in zutaten_pipe]:
                    zutaten_pipe.append({"name": name, "menge": menge, "einheit": einheit})
        if zutaten_pipe:
            ergebnis["zutaten"] = zutaten_pipe

    # Zutaten: generische ul li als letzter Fallback
    if not ergebnis.get("zutaten"):
        for li in soup.select("ul li"):
            text = li.get_text(strip=True)
            if text and re.match(r"^[\d½¼¾]|^\d+\s*(g|kg|ml|l|EL|TL|Bund|Stück)", text, re.I):
                menge, einheit, name = zutat_parsen(text)
                ergebnis["zutaten"].append({"name": name, "menge": menge, "einheit": einheit})

    # Zubereitung (wenn Schema.org keine hatte)
    if not ergebnis.get("anleitung"):
        schritte = []

        # Kaufland-Microdata: <span itemprop="recipeInstructions" content="...">
        # Der Schritt-Text steht im content-Attribut, nicht im Element-Text
        microdata = soup.select("[itemprop=recipeInstructions][content]")
        md_texte = []
        for sp in microdata:
            txt = (sp.get("content") or "").strip()
            txt = re.sub(r"^\d+[\.\)]\s*", "", txt)  # führende "1. " entfernen
            if len(txt) > 20:
                md_texte.append(txt)
        if md_texte:
            schritte = md_texte

        # Spezifische CSS-Selektoren (Kaufland: cooking-description enthält den Text)
        if not schritte:
            for sel in [
                "[class*=cooking-description]",
                "[class*=preparation-step] p", "[class*=preparation-step]",
                "[class*=recipe-step] p",       "[class*=recipe-step]",
                "[class*=cooking-step] p",       "[class*=step-description]",
                "ol[class*=preparation] li",     "ol[class*=instruction] li",
                "ol[class*=step] li",            "ol[class*=zubereitung] li",
                "[class*=zubereitung] li",       "[class*=zubereitung] p",
            ]:
                els = soup.select(sel)
                gefunden = [el.get_text(strip=True) for el in els
                            if len(el.get_text(strip=True)) > 20]
                if gefunden:
                    schritte = gefunden
                    break

        # Fallback: nummerierte <ol> suchen
        if not schritte:
            SPAM = re.compile(r"cookie|impressum|datenschutz|newsletter|©|agb|anmeld", re.I)
            for ol in soup.find_all("ol"):
                items = [li.get_text(strip=True) for li in ol.find_all("li")
                         if len(li.get_text(strip=True)) > 20 and not SPAM.search(li.get_text())]
                if len(items) >= 2:
                    schritte = items
                    break

        # Fallback: Absätze die mit einer Zahl beginnen (Kaufland-Nummerierungsformat)
        if not schritte:
            SPAM = re.compile(r"cookie|impressum|datenschutz|newsletter|©|agb|anmeld|javascript", re.I)
            kandidaten = []
            for el in soup.find_all(["p", "div", "li"]):
                # Kein Kinder-Block-Element
                if el.find(["p", "div", "ol", "ul"]):
                    continue
                text = el.get_text(strip=True)
                if re.match(r"^\d+[\.\)]\s+\S", text) and len(text) > 30 and not SPAM.search(text):
                    kandidaten.append(text)
            if len(kandidaten) >= 2:
                schritte = [re.sub(r"^\d+[\.\)]\s+", "", s) for s in kandidaten]

        if schritte:
            ergebnis["anleitung"] = "\n".join(f"{i}. {s}" for i, s in enumerate(schritte, 1))

    return ergebnis

def lidl_api_abrufen(url):
    """Ruft Lidl Rezept direkt über die API ab."""
    alle_ids = re.findall(r"(\d{4,8})", url)
    if not alle_ids:
        return None
    recipe_id = alle_ids[-1]
    # Slug aus URL extrahieren (für neuere API)
    slug_match = re.search(r"/rezeptwelt/([^/?#]+)", url)
    slug = slug_match.group(1) if slug_match else recipe_id

    api_pfade = [
        f"https://www.lidl-kochen.de/api/v2/recipes/{recipe_id}",
        f"https://www.lidl-kochen.de/api/recipes/{recipe_id}",
        f"https://www.lidl-kochen.de/api/recipe/{recipe_id}",
        f"https://www.lidl-kochen.de/api/v3/recipes/{recipe_id}",
        f"https://www.lidl-kochen.de/rezeptwelt/{slug}.json",
    ]
    headers_api = {**HEADERS, "Accept": "application/json", "X-Requested-With": "XMLHttpRequest"}
    for api_url in api_pfade:
        try:
            resp = requests.get(api_url, headers=headers_api, timeout=8)
            if resp.status_code == 200 and "application/json" in resp.headers.get("Content-Type", ""):
                return resp.json()
        except Exception:
            pass
    return None

def ist_js_gerendert(soup):
    """Erkennt ob eine Seite JavaScript-Rendering benötigt (leere Templates)."""
    text = soup.get_text()
    # Vue/Angular Template-Syntax ohne gerenderte Inhalte
    if soup.find(string=re.compile(r"\[\[\s*\w+")) and len(text.strip()) < 5000:
        return True
    # Sehr wenig Text trotz vorhandener Body-Elemente
    body = soup.find("body")
    if body and len(body.get_text(strip=True)) < 500:
        return True
    return False

def lidl_extrahieren(soup, url=""):
    """Parser für lidl-kochen.de / lidl.de – Schema.org → API → HTML."""

    # 1. Schema.org versuchen
    schema = schema_org_extrahieren(soup)
    if schema and schema.get("titel") and schema.get("zutaten"):
        schema["quelle"] = "lidl+schema"
        return schema

    ergebnis = schema or {"titel": "", "beschreibung": "", "portionen": 4,
                          "zutaten": [], "anleitung": "", "quelle": "lidl"}
    ergebnis["quelle"] = "lidl"

    # Titel und Beschreibung immer aus Meta-Tags
    for attr in [{"property": "og:title"}]:
        meta = soup.find("meta", attrs=attr)
        if meta and meta.get("content") and not ergebnis.get("titel"):
            titel = meta["content"].strip()
            ergebnis["titel"] = re.sub(r"\s*[-–|]\s*(Rezept|Lidl).*$", "", titel, flags=re.I).strip()
    if not ergebnis.get("titel"):
        for sel in ["h1", "[class*=recipe-title]", "[class*=RecipeTitle]"]:
            el = soup.select_one(sel)
            if el:
                t = el.get_text(strip=True)
                if t and not re.search(r"\[\[", t):
                    ergebnis["titel"] = t
                    break
    for attr in [{"property": "og:description"}, {"name": "description"}]:
        meta = soup.find("meta", attrs=attr)
        if meta and meta.get("content") and not ergebnis.get("beschreibung"):
            ergebnis["beschreibung"] = meta["content"][:300].strip()
            break

    # 2. API für Zutaten und Portionen
    api_data = lidl_api_abrufen(url) if url else None
    if api_data and isinstance(api_data, dict):
        for key in ["portions", "servings", "portionen", "persons"]:
            if key in api_data:
                try:
                    ergebnis["portionen"] = int(api_data[key])
                except: pass
                break
        zutaten_roh = api_data.get("ingredients", api_data.get("ingredientGroups", []))
        if isinstance(zutaten_roh, list):
            for z in zutaten_roh:
                if isinstance(z, dict):
                    name    = z.get("name", z.get("ingredientName", ""))
                    menge   = z.get("quantity", z.get("amount", 1)) or 1
                    einheit = z.get("unit", z.get("unitName", "Stück")) or "Stück"
                    if name:
                        ergebnis["zutaten"].append({"name": name, "menge": float(menge), "einheit": einheit})
                    for sub in z.get("ingredients", []):
                        if isinstance(sub, dict):
                            n = sub.get("name", sub.get("ingredientName", ""))
                            m = sub.get("quantity", sub.get("amount", 1)) or 1
                            e = sub.get("unit", sub.get("unitName", "Stück")) or "Stück"
                            if n:
                                ergebnis["zutaten"].append({"name": n, "menge": float(m), "einheit": e})
        if api_data.get("title") and not ergebnis.get("titel"):
            ergebnis["titel"] = api_data["title"]

    # 3. HTML-Fallback Zutaten (funktioniert nur bei SSR)
    if not ergebnis.get("zutaten"):
        for sel in [
            "[class*=ingredient-description]", "[class*=IngredientDescription]",
            "[class*=ingredient-item]",         "[class*=IngredientItem]",
            "[class*=ingredient-list] li",      "[class*=IngredientList] li",
            "[class*=ingredient] li",           "[data-testid*=ingredient]",
        ]:
            items = soup.select(sel)
            gefunden = []
            for item in items:
                if item.find(["li", "ul"]):
                    continue
                text = item.get_text(strip=True)
                # Vue-Template-Syntax überspringen
                if text and 2 < len(text) < 150 and "[[" not in text:
                    menge, einheit, name = zutat_parsen(text)
                    gefunden.append({"name": name, "menge": menge, "einheit": einheit})
            if gefunden:
                ergebnis["zutaten"] = gefunden
                break

    # 4. HTML-Fallback Anleitung
    if not ergebnis.get("anleitung"):
        schritte = []
        for sel in [
            ".preparation__step-content-text",
            "[class*=preparation-step]", "[class*=PreparationStep]",
            "[class*=step-description]", "[class*=recipe-step]",
            "ol[class*=step] li",        "ol[class*=instruction] li",
        ]:
            els = soup.select(sel)
            gefunden = [el.get_text(strip=True) for el in els
                        if len(el.get_text(strip=True)) > 10 and "[[" not in el.get_text()]
            if gefunden:
                schritte = gefunden
                break
        if schritte:
            ergebnis["anleitung"] = "\n".join(f"{i}. {s}" for i, s in enumerate(schritte, 1))

    # 5. Wenn Seite JS-gerendert ist und Zutaten fehlen: Hinweis setzen
    if not ergebnis.get("zutaten") and ist_js_gerendert(soup):
        ergebnis["_warnung"] = "js_rendered"

    return ergebnis

# ── Freitext-Import (Social-Media-Caption / Koch-App-Text) ─────────────────────
_ZUTATEN_HEADER = ("zutaten", "ingredients", "du brauchst", "das brauchst du",
                   "einkaufsliste", "zutatenliste", "shopping list")
_SCHRITT_HEADER = ("zubereitung", "anleitung", "so geht", "so wird", "zubereiten",
                   "instructions", "preparation", "method", "directions", "steps",
                   "und so", "los geht", "so einfach")

def bullet_weg(z):
    """Aufzählungszeichen und Nummerierung ("1." / "2)") am Zeilenanfang entfernen; "1.5 kg" bleibt."""
    return re.sub(r"^\s*(?:\d+\s*[.)](?!\d)\s*|[-*•★☆▪▫◦●○–—☐▢]\s*)+", "", z).strip()

def sieht_wie_zutat_aus(z):
    """Beginnt mit Menge -> Zutat; oder kurze Zeile ohne Satzzeichen am Ende (kein Fließtext)."""
    if re.match(r"^\s*[\d½¼¾⅓⅔]", z):
        return True
    return len(z) <= 45 and len(z.split()) <= 6 and not z.rstrip().endswith((".", "!", "?"))

def _freitext_titel(z):
    """Deko/Emojis am Zeilenrand entfernen für eine Titelzeile."""
    return re.sub(r"^[\W_]+|[\W_]+$", "", z).strip()

def rezept_aus_text(text):
    """Baut ein Rezept-Dict aus freiem Text (z.B. Instagram-/Facebook-Caption,
    WhatsApp-Nachricht oder Koch-App-Text). Best-effort – die Vorschau ist editierbar.
    Liefert dasselbe Format wie schema_org_extrahieren()."""
    if not text or not text.strip():
        return None

    def norm_header(z):
        return z.lower().strip().strip(":*#•★☆-–—▪▫◦●○ ").strip()

    zeilen = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    titel = ""
    zutaten_zeilen = []
    schritt_zeilen = []
    portionen = 4
    vorbereitungszeit = kochzeit = gesamtzeit = None
    modus = "start"  # start -> heuristisch; "zutaten"; "schritte"

    for roh in zeilen:
        z = roh.strip()
        if not z:
            continue
        low = z.lower()

        # Portionen aus "für 4 Personen" / "4 Portionen"
        if portionen == 4:
            mp = re.search(r"(\d{1,3})\s*(portion|portionen|personen|serves|servings|stk)", low)
            if mp:
                try:
                    portionen = max(1, int(mp.group(1)))
                except ValueError:
                    pass

        # Zeitangaben aus Metazeilen ("Zubereitungszeit: 30 min")
        zt = zeit_label_erkennen(z)
        if zt:
            art, minu = zt
            if art == "vorbereitung" and vorbereitungszeit is None:
                vorbereitungszeit = minu
            elif art == "koch" and kochzeit is None:
                kochzeit = minu
            elif gesamtzeit is None:
                gesamtzeit = minu
            continue

        # Abschnitts-Überschriften erkennen
        n = norm_header(z)
        if n and len(n) <= 30 and any(n.startswith(h) for h in _SCHRITT_HEADER):
            modus = "schritte"
            continue
        if n and len(n) <= 30 and any(n.startswith(h) for h in _ZUTATEN_HEADER):
            modus = "zutaten"
            continue

        # Reine Hashtag-/Mention-Zeilen ignorieren (#vegan @koch)
        toks = z.split()
        if toks and all(t.startswith(("#", "@")) for t in toks):
            continue

        # Erste sinnvolle Zeile = Titel
        if not titel and modus == "start":
            t = _freitext_titel(z)
            if t:
                titel = t[:120]
            continue

        z_clean = bullet_weg(z)
        if not z_clean:
            continue

        if modus == "zutaten":
            zutaten_zeilen.append(z_clean)
        elif modus == "schritte":
            schritt_zeilen.append(z_clean)
        else:
            (zutaten_zeilen if sieht_wie_zutat_aus(z_clean) else schritt_zeilen).append(z_clean)

    # Zutaten strukturieren (Listen wie "Tomaten, Zwiebel, Knoblauch" auftrennen)
    zutaten = []
    for zl in zutaten_zeilen:
        teile = [t.strip() for t in zl.split(",")] if zl.count(",") >= 2 else [zl]
        for t in teile:
            if not t:
                continue
            if len(t) > 80 and t.rstrip().endswith((".", "!", "?")):
                schritt_zeilen.append(t)  # war wohl ein Satz -> Schritt
                continue
            menge, einheit, name = zutat_parsen(t)
            if name:
                zutaten.append({"name": name, "menge": menge, "einheit": einheit})

    anleitung = "\n".join(f"{i}. {s}" for i, s in enumerate(schritt_zeilen, 1))

    if not titel:
        titel = zutaten[0]["name"] if zutaten else "Neues Rezept"

    return {
        "titel": titel,
        "beschreibung": "",
        "portionen": portionen,
        "zutaten": zutaten,
        "anleitung": anleitung,
        "vorbereitungszeit": vorbereitungszeit,
        "kochzeit": kochzeit,
        "gesamtzeit": gesamtzeit,
        "quelle": "text",
    }

# ── SSRF-Schutz für alle Abrufe fremder URLs ─────────────────────────────────
MAX_SEITE_BYTES = 5 * 1024 * 1024  # Obergrenze für heruntergeladene Webseiten
_GESPERRTE_HOSTS = {"localhost", "supervisor", "homeassistant", "hassio", "observer", "core-ssh"}

def url_sicher(url):
    """Erlaubt nur http(s) zu öffentlichen Adressen. Blockt Loopback/private/link-local
    Netze und HA-interne Hostnamen – sonst könnte ein Nutzer über den Web-Import interne
    Dienste (Supervisor, andere Add-ons, LAN-Geräte) abfragen. Gibt (ok, grund) zurück."""
    try:
        u = urlparse(url)
    except Exception:
        return False, "ungültige URL"
    if u.scheme not in ("http", "https"):
        return False, "nur http/https erlaubt"
    host = (u.hostname or "").lower().rstrip(".")
    if not host:
        return False, "kein Host"
    if host in _GESPERRTE_HOSTS or host.endswith((".local", ".internal", ".hass.io", ".localhost")):
        return False, "interner Host gesperrt"
    try:
        infos = socket.getaddrinfo(host, None)
    except (socket.gaierror, UnicodeError):
        return False, "Host nicht auflösbar"
    for info in infos:
        try:
            ip = ipaddress.ip_address(info[4][0])
        except ValueError:
            return False, "ungültige Adresse"
        if ip.version == 6 and ip.ipv4_mapped:   # ::ffff:127.0.0.1 tarnt Loopback
            ip = ip.ipv4_mapped
        if (ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast
                or ip.is_reserved or ip.is_unspecified):
            return False, "interne Adresse gesperrt"
    return True, ""

def _get_sicher(url, timeout, max_redirects=4):
    """GET (gestreamt) mit SSRF-Prüfung für die Start-URL UND jede Weiterleitung –
    ein öffentlicher Link darf nicht auf eine interne Adresse umleiten."""
    for _ in range(max_redirects + 1):
        ok, grund = url_sicher(url)
        if not ok:
            raise ValueError(f"URL abgelehnt ({grund})")
        resp = requests.get(url, headers=HEADERS, timeout=timeout, stream=True, allow_redirects=False)
        if resp.is_redirect or resp.is_permanent_redirect:
            ziel = resp.headers.get("Location", "")
            resp.close()
            if not ziel:
                raise ValueError("Weiterleitung ohne Ziel")
            url = urljoin(url, ziel)
            continue
        return resp
    raise ValueError("zu viele Weiterleitungen")

def seite_laden(url, max_bytes=MAX_SEITE_BYTES):
    """Lädt eine Webseite SSRF-sicher und größenbegrenzt (Abbruch beim Überschreiten).
    Liefert den dekodierten Text."""
    resp = _get_sicher(url, timeout=15)
    try:
        resp.raise_for_status()
        angekuendigt = resp.headers.get("Content-Length", "")
        if angekuendigt.isdigit() and int(angekuendigt) > max_bytes:
            raise ValueError("Seite zu groß")
        teile, groesse = [], 0
        for chunk in resp.iter_content(64 * 1024):
            groesse += len(chunk)
            if groesse > max_bytes:
                raise ValueError("Seite zu groß")
            teile.append(chunk)
        inhalt = b"".join(teile)
        enc = resp.encoding
        try:  # wie resp.apparent_encoding – Server-Angaben sind oft falsch
            enc = requests.compat.chardet.detect(inhalt).get("encoding") or enc
        except Exception:
            pass
        return inhalt.decode(enc or "utf-8", errors="replace")
    finally:
        resp.close()

def rezept_von_url(url):
    """Hauptfunktion: Lädt URL und extrahiert Rezept."""
    if not url.startswith("http"):
        url = "https://" + url

    try:
        html_text = seite_laden(url)
    except ValueError as e:
        return None, f"Seite konnte nicht geladen werden: {e}"
    except requests.RequestException as e:
        return None, f"Seite konnte nicht geladen werden: {e}"

    soup = BeautifulSoup(html_text, "html.parser")
    domain = url.lower()

    def beschreibung_ergaenzen(ergebnis, soup):
        """Ergänzt leere Beschreibung aus Meta-Tags."""
        if not ergebnis or not isinstance(ergebnis, dict):
            return ergebnis
        if not ergebnis.get("beschreibung"):
            for attr in [{"name": "description"}, {"property": "og:description"}]:
                meta = soup.find("meta", attrs=attr)
                if meta and meta.get("content"):
                    ergebnis["beschreibung"] = meta["content"][:300].strip()
                    break
        return ergebnis

    # 1. Seiten-spezifische Parser
    if "kaufland" in domain:
        ergebnis = kaufland_extrahieren(soup)
    elif "lidl" in domain:
        ergebnis = lidl_extrahieren(soup, url)
    else:
        # 2. Schema.org (funktioniert für ~80% aller Rezeptseiten)
        ergebnis = schema_org_extrahieren(soup)
        # 3. Fallback: HTML-Heuristiken (wenn Schema.org fehlt oder kein Titel)
        if not ergebnis or not ergebnis.get("titel"):
            print(f"Web-Import: Schema.org fehlgeschlagen für {domain}, versuche Fallback...", flush=True)
            ergebnis = fallback_extrahieren(soup, url)

    ergebnis = beschreibung_ergaenzen(ergebnis, soup)

    if not ergebnis or not ergebnis.get("titel"):
        return None, "Kein Rezept auf dieser Seite gefunden. Bitte prüfe ob die URL direkt zu einem Rezept führt."

    # Foto: aus schema.org, sonst das Vorschaubild der Seite (og:image) – als absolute Adresse
    if not ergebnis.get("bild_url"):
        for attr in ({"property": "og:image"}, {"name": "twitter:image"}):
            meta = soup.find("meta", attrs=attr)
            if meta and meta.get("content"):
                ergebnis["bild_url"] = meta["content"].strip()
                break
    bild_url = urljoin(url, ergebnis.get("bild_url") or "") if ergebnis.get("bild_url") else ""
    ergebnis["bild_url"] = bild_url if bild_url.startswith(("http://", "https://")) and len(bild_url) <= 2000 else ""

    # Warnung wenn Seite JS-gerendert ist und Zutaten fehlen
    warnung = ergebnis.pop("_warnung", None)
    if warnung == "js_rendered" and not ergebnis.get("zutaten"):
        ergebnis["_hinweis"] = ("⚠️ Diese Seite lädt Inhalte per JavaScript – Zutaten konnten nicht "
                                "automatisch importiert werden. Bitte Zutaten manuell ergänzen.")

    return ergebnis, None

# ── Web Import Route ──────────────────────────────────────────────────────────

@app.route("/rezept/web-import", methods=["GET", "POST"])
def rezept_web_import():
    einkauf_count = Einkaufsliste.query.filter_by(erledigt=False).count()
    ergebnis = None
    url = ""
    text = ""
    fehler = None
    debug = None

    def _debug(erg):
        return {
            "quelle": erg.get("quelle", "?"),
            "titel": "✅" if erg.get("titel") else "❌",
            "beschreibung": "✅" if erg.get("beschreibung") else "❌",
            "zutaten": f"✅ {len(erg.get('zutaten', []))} Stück" if erg.get("zutaten") else "❌",
            "anleitung": f"✅ {len(erg.get('anleitung',''))} Zeichen" if erg.get("anleitung") else "❌",
        }

    if request.method == "POST":
        text = (request.form.get("text") or "").strip()[:200_000]  # 200 KB reichen für jedes Rezept
        url = (request.form.get("url") or "").strip()[:2000]
        if text:
            ergebnis = rezept_aus_text(text) or {
                "titel": "", "beschreibung": "", "portionen": 4,
                "zutaten": [], "anleitung": "", "quelle": "text"}
            if not ergebnis.get("zutaten") and not ergebnis.get("anleitung"):
                flash("Aus dem Text ließ sich kein Rezept erkennen – bitte Felder unten manuell ausfüllen.", "warning")
            debug = _debug(ergebnis)
        elif url:
            ergebnis, fehler = rezept_von_url(url)
            if fehler:
                flash(fehler, "danger")
            if ergebnis:
                debug = _debug(ergebnis)
        else:
            flash("Bitte eine URL eingeben oder Text einfügen.", "danger")

    return render_template("rezept_web_import.html",
        ergebnis=ergebnis, url=url, text=text, fehler=fehler,
        debug=debug, einheiten=EINHEITEN, einkauf_count=einkauf_count,
        ki_dienste=ha_ki_dienste(), foto_max=KI_FOTO_MAX_ANZAHL)

# ── Foto-Import per KI (Home Assistant ai_task) ───────────────────────────────
# Fotos eines Rezepts (Kochbuch, Zettel, Screenshot) → kurz in die Medienablage von HA laden →
# ai_task.generate_data schreibt den Text ab → dieselbe Auswertung wie beim Text-Import
# (rezept_aus_text) → dieselbe Vorschau. Danach werden die Fotos sofort wieder gelöscht.

KI_FOTO_MAX_ANZAHL = 5
KI_FOTO_MAX_BYTES = 4 * 1024 * 1024  # pro Foto (der Browser verkleinert vorher auf ~2000 px)
KI_TIMEOUT_S = 180                    # KI-Dienste brauchen für mehrere Fotos gern 30–60 s
KI_FEATURE_DATEN, KI_FEATURE_ANHAENGE = 1, 2  # AITaskEntityFeature: GENERATE_DATA, SUPPORT_ATTACHMENTS
KI_ENTITY_RE = re.compile(r"^ai_task\.[a-z0-9_]{1,100}$")
KI_KEIN_REZEPT = "KEIN_REZEPT"
KI_ANWEISUNG = (
    "Die angehängten Fotos zeigen ein Rezept (z. B. eine Kochbuchseite, einen handgeschriebenen Zettel "
    "oder einen Screenshot). Bei mehreren Fotos ist die Reihenfolge der Bilder die Reihenfolge der Seiten.\n"
    "Schreibe das Rezept vollständig und wörtlich als reinen Text ab, in der Sprache des Originals. "
    "Erfinde nichts, lass nichts weg und rechne nichts um.\n"
    "Format:\n"
    "- Erste Zeile: der Name des Rezepts\n"
    "- Falls angegeben, je eine Zeile: „Portionen: …“, „Vorbereitung: … Min“, „Kochzeit: … Min“, „Gesamt: … Min“\n"
    "- Eine Zeile „Zutaten:“ und darunter jede Zutat in einer eigenen Zeile als „- Menge Einheit Zutat“ "
    "(Zwischenüberschriften wie „Für den Teig:“ als eigene Zeile beibehalten)\n"
    "- Eine Zeile „Zubereitung:“ und darunter die Arbeitsschritte, nummeriert „1. …“\n"
    "Keine Markdown-Formatierung, keine Erklärungen, keine Einleitung. "
    f"Ist auf den Fotos kein Rezept zu erkennen, antworte nur mit: {KI_KEIN_REZEPT}"
)

def ha_ki_dienste():
    """KI-Dienste (ai_task.*) der jeweiligen HA, die Text erzeugen UND Bilder annehmen können –
    live gelesen, nichts hartkodiert. [] außerhalb von HA oder bei Fehlern."""
    api, hdr = _ha_api()
    if not api:
        return []
    try:
        r = requests.get(f"{api}/states", headers=hdr, timeout=(3, 7))
        r.raise_for_status()
        noetig = KI_FEATURE_DATEN | KI_FEATURE_ANHAENGE
        return sorted([
            {"entity_id": s["entity_id"],
             "name": s.get("attributes", {}).get("friendly_name", s["entity_id"])}
            for s in r.json()
            if s["entity_id"].startswith("ai_task.")
            and (int(s.get("attributes", {}).get("supported_features") or 0) & noetig) == noetig
        ], key=lambda d: d["name"].lower())
    except Exception as e:
        print(f"HA KI-Dienste Fehler: {e}", flush=True)
        return []

def bild_typ(daten):
    """MIME-Typ anhand der ersten Bytes (nicht anhand von Dateiname/Header des Browsers)."""
    if daten[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if daten[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if daten[:4] == b"RIFF" and daten[8:12] == b"WEBP":
        return "image/webp"
    return None

def _ha_medien_hochladen(daten, typ):
    """Legt ein Foto in der Medienablage von HA ab (wie der Upload im Medienbrowser) und gibt
    die media_content_id zurück. Wirft bei Fehlern."""
    api, hdr = _ha_api()
    endung = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}[typ]
    name = f"vorratsverwaltung_foto_{secrets.token_hex(8)}.{endung}"
    r = requests.post(f"{api}/media_source/local_source/upload",
                      headers={"Authorization": hdr["Authorization"]},  # Content-Type setzt requests (multipart)
                      data={"media_content_id": "media-source://media_source/local"},
                      files={"file": (name, daten, typ)}, timeout=(3, 30))
    r.raise_for_status()
    return r.json()["media_content_id"]

def _ha_medien_loeschen(ids):
    """Löscht hochgeladene Fotos wieder (nur per Websocket möglich). Fehler nur ins Log."""
    token = os.environ.get("SUPERVISOR_TOKEN", "")
    if not token or not ids:
        return
    ws = None
    try:
        import websocket  # websocket-client
        ws = websocket.create_connection("ws://supervisor/core/websocket", timeout=7)
        erste = json.loads(ws.recv())
        if erste.get("type") == "auth_required":
            ws.send(json.dumps({"type": "auth", "access_token": token}))
            if json.loads(ws.recv()).get("type") != "auth_ok":
                raise RuntimeError("Anmeldung fehlgeschlagen")
        for i, mid in enumerate(ids, start=1):
            ws.send(json.dumps({"id": i, "type": "media_source/local_source/remove", "media_content_id": mid}))
            antwort = json.loads(ws.recv())
            if not antwort.get("success"):
                print(f"Foto-Import: {mid} nicht gelöscht: {antwort.get('error')}", flush=True)
    except Exception as e:
        print(f"Foto-Import: Fotos nicht gelöscht ({e}) – bitte im Medienbrowser entfernen: {ids}", flush=True)
    finally:
        if ws:
            try: ws.close()
            except Exception: pass

def _ki_text_bereinigen(text):
    """Entfernt Markdown-Reste, die manche Modelle trotz Anweisung liefern."""
    zeilen = [z for z in str(text).replace("\r\n", "\n").split("\n") if not z.strip().startswith("```")]
    return "\n".join(re.sub(r"\*\*|__", "", z) for z in zeilen).strip()

def ki_rezept_aus_fotos(fotos, entity_id=""):
    """fotos = [(bytes, mime), …] in Seitenreihenfolge. Gibt (text, fehler) zurück –
    genau eins von beiden ist gesetzt."""
    api, hdr = _ha_api()
    if not api:
        return None, "Der Foto-Import braucht Home Assistant mit einem KI-Dienst (AI Task)."
    ids = []
    try:
        try:
            for daten, typ in fotos:
                ids.append(_ha_medien_hochladen(daten, typ))
        except requests.HTTPError as e:
            code = e.response.status_code
            print(f"Foto-Import Upload HTTP {code}: {e.response.text[:200]}", flush=True)
            if code in (401, 403):
                return None, ("Home Assistant erlaubt der App nicht, Fotos in die Medienablage zu legen "
                              f"(HTTP {code}).")
            return None, f"Foto konnte nicht an Home Assistant übergeben werden (HTTP {code})."
        except Exception as e:
            print(f"Foto-Import Upload Fehler: {e}", flush=True)
            return None, "Foto konnte nicht an Home Assistant übergeben werden."

        payload = {"task_name": "Vorratsverwaltung: Rezept aus Foto", "instructions": KI_ANWEISUNG,
                   "attachments": [{"media_content_id": mid, "media_content_type": typ}
                                   for mid, (_, typ) in zip(ids, fotos)]}
        if entity_id:
            payload["entity_id"] = entity_id
        try:
            r = requests.post(f"{api}/services/ai_task/generate_data?return_response", headers=hdr,
                              json=payload, timeout=(3, KI_TIMEOUT_S))
        except requests.Timeout:
            return None, f"Der KI-Dienst hat nicht innerhalb von {KI_TIMEOUT_S} Sekunden geantwortet."
        except Exception as e:
            print(f"Foto-Import KI Fehler: {e}", flush=True)
            return None, "Der KI-Dienst ist nicht erreichbar."
        if not r.ok:
            try:
                grund = r.json().get("message") or r.text
            except ValueError:
                grund = r.text
            print(f"Foto-Import KI HTTP {r.status_code}: {grund[:300]}", flush=True)
            return None, f"Der KI-Dienst hat einen Fehler gemeldet: {grund[:300]}"
        try:
            daten = (r.json().get("service_response") or {}).get("data")
        except ValueError:
            daten = None
        if isinstance(daten, dict):  # falls ein Dienst trotzdem strukturiert antwortet
            daten = "\n".join(str(v) for v in daten.values())
        text = _ki_text_bereinigen(daten or "")
        if not text or text.strip().upper().strip(".") == KI_KEIN_REZEPT:
            return None, "Auf den Fotos hat der KI-Dienst kein Rezept erkannt."
        return text[:200_000], None
    finally:
        _ha_medien_loeschen(ids)

@app.route("/rezept/foto-import", methods=["POST"])
def rezept_foto_import():
    einkauf_count = Einkaufsliste.query.filter_by(erledigt=False).count()
    dateien = [f for f in request.files.getlist("fotos") if f and f.filename is not None]
    fotos, fehler = [], None
    if not dateien:
        fehler = "Bitte mindestens ein Foto auswählen."
    elif len(dateien) > KI_FOTO_MAX_ANZAHL:
        fehler = f"Höchstens {KI_FOTO_MAX_ANZAHL} Fotos pro Rezept."
    else:
        for nr, f in enumerate(dateien, start=1):
            daten = f.read(KI_FOTO_MAX_BYTES + 1)
            typ = bild_typ(daten)
            if len(daten) > KI_FOTO_MAX_BYTES:
                fehler = f"Foto {nr} ist zu groß (höchstens {KI_FOTO_MAX_BYTES // (1024 * 1024)} MB)."
            elif not typ:
                fehler = f"Foto {nr} ist kein JPEG-, PNG- oder WebP-Bild."
            if fehler:
                break
            fotos.append((daten, typ))

    text, ergebnis = "", None
    if not fehler:
        text, fehler = ki_rezept_aus_fotos(fotos, get_settings().ki_task_entity)
        text = text or ""
    if text:
        ergebnis = rezept_aus_text(text) or {
            "titel": "", "beschreibung": "", "portionen": 4, "zutaten": [], "anleitung": ""}
        ergebnis["quelle"] = "foto"
        if not ergebnis.get("zutaten") and not ergebnis.get("anleitung"):
            flash("Der KI-Dienst hat Text geliefert, daraus ließ sich aber kein Rezept erkennen. Der Text steht "
                  "oben im Textfeld – korrigieren und „Aus Text erkennen“ drücken.", "warning")
    if fehler:
        flash(fehler, "danger")
    return render_template("rezept_web_import.html",
        ergebnis=ergebnis, url="", text=text, fehler=fehler, debug=None, einheiten=EINHEITEN,
        einkauf_count=einkauf_count, ki_dienste=ha_ki_dienste(), foto_max=KI_FOTO_MAX_ANZAHL)

# ── Essensplaner Routen ────────────────────────────────────────────────────────

MAHLZEITEN = [
    ("fruehstueck", "🌅 Frühstück"),
    ("mittag",      "☀️ Mittag"),
    ("abend",       "🌙 Abend"),
]

@app.route("/essensplan")
def essensplan():
    # Wochen-Offset (0 = aktuelle Woche)
    try:
        woche = int(request.args.get("woche", 0))
    except ValueError:
        woche = 0

    heute = date.today()
    # Montag der Zielwoche
    montag = heute - timedelta(days=heute.weekday()) + timedelta(weeks=woche)
    tage = [montag + timedelta(days=i) for i in range(7)]

    # Zwei-Wege-Sync: im Kalender gelöschte Mahlzeiten aus dem Plan entfernen
    ent = (get_settings().kalender_entity or "").strip()
    if ent:
        try:
            kalender_reconcile(ent, tage[0], tage[-1])
        except Exception as ex:
            print(f"Reconcile Fehler: {ex}", flush=True)

    # Geplante Einträge der Woche laden → dict[(datum, mahlzeit)] = Eintrag
    eintraege = Essensplan.query.filter(
        Essensplan.datum >= tage[0],
        Essensplan.datum <= tage[-1]
    ).all()
    plan = {f"{e.datum.isoformat()}|{e.mahlzeit}": e for e in eintraege}

    rezepte_liste = Rezept.query.order_by(Rezept.name).all()
    einkaufslisten = EinkaufsListe.query.order_by(EinkaufsListe.erstellt).all()
    rezept_portionen = {r.id: (r.portionen or 1) for r in rezepte_liste}
    einkauf_count = Einkaufsliste.query.filter_by(erledigt=False).count()
    kalender_aktiv = bool(ent)

    return render_template("essensplan.html",
        tage=tage, mahlzeiten=MAHLZEITEN, plan=plan,
        rezepte=rezepte_liste, woche=woche, heute=heute,
        montag=montag, sonntag=tage[-1],
        kalender_aktiv=kalender_aktiv,
        einkaufslisten=einkaufslisten, rezept_portionen=rezept_portionen,
        einkauf_count=einkauf_count)

@app.route("/essensplan/setzen", methods=["POST"])
def essensplan_setzen():
    woche = request.form.get("woche", "0")
    try:
        datum = datetime.strptime(request.form.get("datum", ""), "%Y-%m-%d").date()
    except ValueError:
        flash("Ungültiges Datum.", "danger")
        return redirect(url_for("essensplan", woche=woche))

    mahlzeit = request.form.get("mahlzeit", "")
    if mahlzeit not in dict(MAHLZEITEN):
        flash("Ungültige Mahlzeit.", "danger")
        return redirect(url_for("essensplan", woche=woche))

    rezept_id = request.form.get("rezept_id") or None
    freitext = request.form.get("freitext", "").strip()
    if rezept_id:
        try:
            rezept_id = int(rezept_id)
        except ValueError:
            rezept_id = None

    try:
        personen = int(request.form.get("personen", "") or 0) or None
    except ValueError:
        personen = None

    eintrag = Essensplan.query.filter_by(datum=datum, mahlzeit=mahlzeit).first()
    ent = (get_settings().kalender_entity or "").strip()

    # Leer → vorhandenen Eintrag löschen (auch im Kalender)
    if not rezept_id and not freitext:
        if eintrag:
            if ent:
                kalender_eintrag_loeschen(ent, eintrag.datum, eintrag.id)
            db.session.delete(eintrag)
            db.session.commit()
        return redirect(url_for("essensplan", woche=woche))

    if eintrag:
        eintrag.rezept_id = rezept_id
        eintrag.freitext = freitext if not rezept_id else ""
        eintrag.personen = personen
    else:
        eintrag = Essensplan(datum=datum, mahlzeit=mahlzeit,
            rezept_id=rezept_id, freitext=freitext if not rezept_id else "",
            personen=personen)
        db.session.add(eintrag)
    db.session.commit()

    # Optional: Zutaten zur Einkaufsliste (nur bei Rezept)
    if request.form.get("zur_einkaufsliste") and rezept_id:
        rezept = Rezept.query.get(rezept_id)
        if rezept:
            basis = rezept.portionen or 1
            faktor = (personen / basis) if (personen and basis) else 1.0
            anzahl, liste = rezept_zur_liste(rezept, request.form.get("einkauf_liste_id"), faktor)
            db.session.commit()
            flash(f"{anzahl} fehlende Zutaten von '{rezept.name}' zur Liste '{liste.name}' hinzugefügt.", "success")

    # Auto-Sync in den HA-Kalender (sofort)
    if ent:
        if kalender_eintrag_schreiben(ent, eintrag):
            eintrag.cal_synced_at = datetime.utcnow()
            db.session.commit()
    return redirect(url_for("essensplan", woche=woche))

@app.route("/essensplan/<int:id>/loeschen", methods=["POST"])
def essensplan_loeschen(id):
    woche = request.form.get("woche", "0")
    eintrag = Essensplan.query.get_or_404(id)
    ent = (get_settings().kalender_entity or "").strip()
    if ent:
        kalender_eintrag_loeschen(ent, eintrag.datum, eintrag.id)
    db.session.delete(eintrag)
    db.session.commit()
    return redirect(url_for("essensplan", woche=woche))

@app.route("/essensplan/sync", methods=["POST"])
def essensplan_sync():
    """Überträgt die Mahlzeiten einer Woche in den gewählten HA-Kalender.
    Vorgehen: alte vom Add-on erstellte Einträge der Woche löschen, dann neu schreiben."""
    woche = request.form.get("woche", "0")
    try:
        woche_i = int(woche)
    except ValueError:
        woche_i = 0

    s = get_settings()
    ent = (s.kalender_entity or "").strip()
    if not ent:
        flash("Bitte zuerst in den Einstellungen einen HA-Kalender auswählen.", "danger")
        return redirect(url_for("einstellungen"))

    if not os.environ.get("SUPERVISOR_TOKEN", ""):
        flash("HA-Kalender nur innerhalb von Home Assistant verfügbar.", "danger")
        return redirect(url_for("essensplan", woche=woche))

    heute = date.today()
    montag = heute - timedelta(days=heute.weekday()) + timedelta(weeks=woche_i)
    sonntag = montag + timedelta(days=6)

    # 1. Alle vom Add-on erstellten Einträge der Woche löschen (auch Waisen)
    try:
        events = ha_kalender_events_holen(
            ent, montag.isoformat() + "T00:00:00",
            (sonntag + timedelta(days=1)).isoformat() + "T00:00:00")
        for e in events:
            if KAL_MARKER in (e.get("description") or ""):
                ha_kalender_event_loeschen(ent, e.get("uid"))
    except Exception as ex:
        print(f"HA Kalender Lesen/Löschen Fehler: {ex}", flush=True)

    # 2. Aktuelle Wochen-Mahlzeiten neu schreiben (mit Eintrag-Marker)
    eintraege = Essensplan.query.filter(
        Essensplan.datum >= montag, Essensplan.datum <= sonntag).all()
    erstellt = 0
    fehler = 0
    for ev in eintraege:
        if not (ev.rezept or ev.freitext):
            continue
        if kalender_eintrag_schreiben(ent, ev):
            ev.cal_synced_at = datetime.utcnow()
            erstellt += 1
        else:
            fehler += 1
    db.session.commit()

    if fehler:
        flash(f"HA-Kalender: {erstellt} übertragen, {fehler} fehlgeschlagen – siehe Add-on-Log.", "danger")
    else:
        flash(f"✅ HA-Kalender aktualisiert: {erstellt} Mahlzeiten übertragen.", "success")
    return redirect(url_for("essensplan", woche=woche))

# ── Import aus Grocy (Umstieg) ─────────────────────────────────────────────────
# Ablauf: Adresse + API-Schlüssel → alles einmal abrufen → Vorschau (grocy_plan) → Import (grocy_uebernehmen).
# Der Schlüssel wird nur für den Abruf benutzt und nirgends gespeichert, die abgerufenen Daten liegen nur im
# Arbeitsspeicher. Vorschau und Import rechnen mit demselben Plan.

GROCY_PFLICHT = ("products", "stock", "locations", "quantity_units")
GROCY_OPTIONAL = ("product_barcodes", "product_groups", "quantity_unit_conversions",   # fehlt in alten Versionen evtl.
                  "shopping_locations", "products_last_purchased")
GROCY_MAX_BYTES = 20 * 1024 * 1024
GROCY_GUELTIG = 3600            # Vorschau verfällt nach einer Stunde
GROCY_VORSCHAU = {}             # {token: {"zeit", "daten", "version", "bericht"}}
_GROCY_LOCK = threading.Lock()  # nie zwei Importe gleichzeitig
SICHERUNG_DIR = os.path.join(os.path.dirname(DB_PATH) or ".", "sicherungen")
_GROCY_EINHEITEN = {  # Grocy in anderen Sprachen → Einheiten der App
    "piece": "Stück", "pieces": "Stück", "pièce": "Stück", "pieza": "Stück", "packs": "Packung", "paquet": "Packung",
    "paquete": "Packung", "can": "Dose", "tin": "Dose", "bottle": "Flasche", "bouteille": "Flasche",
    "botella": "Flasche", "bag": "Tüte", "gram": "g", "grams": "g", "gramme": "g", "gramo": "g", "kilogram": "kg",
    "kilogramme": "kg", "kilogramo": "kg", "litre": "l", "litro": "l", "millilitre": "ml", "mililitro": "ml",
}

class GrocyFehler(Exception):
    """Abruf aus Grocy fehlgeschlagen – der Text ist für den Nutzer bestimmt."""

def grocy_basis_url(eingabe):
    """Adresse aufräumen: http:// ergänzen, Seiten wie /stockoverview oder /api abschneiden."""
    roh = (eingabe or "").strip()
    if "hassio_ingress" in roh or re.search(r"/[0-9a-z]+_grocy\b", roh):
        raise GrocyFehler("Das ist die Adresse der Grocy-Seite in Home Assistant – darüber geht der Import nicht. "
                          "Gib in der Grocy-App einen Port frei und trage http://IP-ADRESSE:PORT ein.")
    if not re.match(r"^[a-z][a-z0-9+.-]*://", roh, re.I):
        roh = "http://" + roh
    try:
        u = urlparse(roh)
        host, port = u.hostname, u.port
    except ValueError:
        host = None
    if not host or u.scheme.lower() not in ("http", "https") or u.username or u.password:
        raise GrocyFehler("Die Adresse ist ungültig – sie sieht z. B. so aus: http://IP-ADRESSE:PORT")
    pfad = re.sub(r"/(index\.php|api|login|stockoverview|stockentries|products?|manageapikeys|recipes|mealplan|"
                  r"shoppinglist|locations|users?)(/.*)?$", "", u.path, flags=re.I).rstrip("/")
    return f"{u.scheme.lower()}://{'[' + host + ']' if ':' in host else host}{f':{port}' if port else ''}{pfad}"

def grocy_host_pruefen(basis):
    """Grocy steht meist im Heimnetz – darum gilt hier nicht url_sicher(), das interne Adressen sperrt.
    Dafür ist der Abruf eng begrenzt: nur feste /api-Pfade, keine Weiterleitungen, und nie zum Supervisor,
    zur App selbst oder zu link-lokalen Adressen. Gibt zurück, ob die Adresse im Heimnetz liegt."""
    host = urlparse(basis).hostname.rstrip(".").lower()
    if host in ("supervisor", "hassio", "observer") or host == "localhost" or host.endswith(".localhost"):
        raise GrocyFehler("Diese Adresse ist nicht erlaubt.")
    try:
        ips = [ipaddress.ip_address(i[4][0].split("%")[0]) for i in socket.getaddrinfo(host, None)]
    except (OSError, UnicodeError, ValueError):
        raise GrocyFehler(f"„{host}“ wurde nicht gefunden – nimm statt des Namens die IP-Adresse.")
    ips = [ip.ipv4_mapped if ip.version == 6 and ip.ipv4_mapped else ip for ip in ips]
    if any(ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_unspecified
           or str(ip) == "172.30.32.2" for ip in ips):   # 172.30.32.2 = Supervisor
        raise GrocyFehler("Diese Adresse ist nicht erlaubt – nimm die IP-Adresse im Heimnetz, nicht localhost.")
    return bool(ips) and all(ip.is_private for ip in ips)

def grocy_get(basis, schluessel, pfad, zert_pruefen=True):
    """Ein GET an die Grocy-API → JSON. Fremde Antworttexte werden nie angezeigt."""
    try:
        r = requests.get(f"{basis}/api/{pfad}", headers={"GROCY-API-KEY": schluessel, "Accept": "application/json"},
                         timeout=(6, 30), allow_redirects=False, stream=True, verify=zert_pruefen)
    except requests.exceptions.SSLError as e:
        if "WRONG_VERSION" in str(e).upper() or "RECORD_LAYER" in str(e).upper():
            raise GrocyFehler("Grocy läuft hier ohne SSL – trage die Adresse mit http:// statt https:// ein.")
        raise GrocyFehler("Das Zertifikat passt nicht zur Adresse. Nimm den Namen aus dem Zertifikat, oder setze "
                          "bei einer Adresse im Heimnetz das Häkchen „Zertifikat nicht prüfen“.")
    except requests.exceptions.Timeout:
        raise GrocyFehler("Grocy antwortet nicht (Zeitüberschreitung). Stimmen IP-Adresse und Port?")
    except requests.exceptions.RequestException:
        raise GrocyFehler("Grocy ist unter dieser Adresse nicht erreichbar. Läuft Grocy, stimmen Adresse und Port, "
                          "und ist der Port in der Grocy-App freigegeben?")
    try:
        if r.status_code in (401, 403):
            raise GrocyFehler("Grocy lehnt den API-Schlüssel ab. Kopiere ihn noch einmal vollständig aus Grocy.")
        if 300 <= r.status_code < 400:
            raise GrocyFehler("Diese Adresse leitet weiter. Trage die Adresse ein, unter der Grocy selbst antwortet "
                              "(http:// oder https:// beachten).")
        inhalt = bytearray()
        for teil in r.iter_content(64 * 1024):
            inhalt += teil
            if len(inhalt) > GROCY_MAX_BYTES:
                raise GrocyFehler("Die Antwort von Grocy ist zu groß.")
        if r.status_code == 400 and b"HTTPS port" in inhalt:
            raise GrocyFehler("Grocy läuft hier mit SSL – trage die Adresse mit https:// statt http:// ein.")
        if r.status_code != 200:
            raise GrocyFehler(f"Unter dieser Adresse antwortet kein passendes Grocy (Fehler {r.status_code}).")
        return json.loads(inhalt.decode("utf-8"))
    except (ValueError, RecursionError):
        raise GrocyFehler("Unter dieser Adresse antwortet etwas anderes als Grocy.")
    except requests.exceptions.RequestException:
        raise GrocyFehler("Die Verbindung zu Grocy ist abgebrochen – versuche es noch einmal.")
    finally:
        r.close()

def grocy_abrufen(eingabe, schluessel, zert_ignorieren=False):
    """Alles für den Import abrufen → (Daten je Bereich, Grocy-Version)."""
    basis = grocy_basis_url(eingabe)
    schluessel = (schluessel or "").strip()
    if not re.fullmatch(r"[\x21-\x7e]{1,200}", schluessel):
        raise GrocyFehler("Der API-Schlüssel fehlt oder enthält ungültige Zeichen.")
    pruefen = not (grocy_host_pruefen(basis) and zert_ignorieren)   # nur im Heimnetz abschaltbar
    info = grocy_get(basis, schluessel, "system/info", pruefen)
    version = info.get("grocy_version") if isinstance(info, dict) else None
    if not version:
        raise GrocyFehler("Unter dieser Adresse antwortet etwas anderes als Grocy.")
    daten = {}
    for bereich in GROCY_PFLICHT + GROCY_OPTIONAL:
        try:
            liste = grocy_get(basis, schluessel, f"objects/{bereich}", pruefen)
        except GrocyFehler:
            if bereich in GROCY_PFLICHT:
                raise
            liste = []
        daten[bereich] = [z for z in liste if isinstance(z, dict)] if isinstance(liste, list) else []
    return daten, str(version.get("Version") if isinstance(version, dict) else version)[:20]

def _gz(wert):
    """Zahl aus Grocy (Zahl oder Text, je nach Version) → float; Unsinn, nan, inf → 0."""
    try:
        x = float(wert)
    except (TypeError, ValueError):
        return 0.0
    return x if math.isfinite(x) else 0.0

def _gid(wert):
    """ID aus Grocy (Zahl oder Text) → int oder None."""
    return int(_gz(wert)) or None

def _g_name(z, laenge):
    return " ".join(str((z or {}).get("name") or "").split())[:laenge].strip()

def _g_mhd(wert):
    """2999-12-31 heißt in Grocy „läuft nie ab“ → kein MHD."""
    try:
        d = datetime.strptime(str(wert or "")[:10], "%Y-%m-%d").date()
    except ValueError:
        return None
    return None if d.year >= 2888 else d

def grocy_einheit_vorschlag(u, vorhandene):
    """Passende Einheit der App („Gramm“ → g, „Packungen“ → Packung), sonst eine neue mit dem Grocy-Namen."""
    neu = _g_name(u, 20) or "Stück"
    for name in (u.get("name"), u.get("name_plural")):
        schl = einheit_schluessel(name)
        if not schl:
            continue
        ziel = _GROCY_EINHEITEN.get(schl)
        schl = einheit_schluessel(ziel) if ziel else schl
        treffer = next((e for e in vorhandene if einheit_schluessel(e) == schl), None)
        if not treffer and einheit_basis(schl):
            treffer = next((e for e in vorhandene if einheit_basis(e) == einheit_basis(schl)), None)
        if treffer:
            return treffer
        neu = ziel or neu
    return neu

def einheit_faktor(von, nach, inhalt=None, inhalt_einheit=""):
    """1 von = x nach; None = nicht umrechenbar. inhalt: Inhalt je Packung, z. B. 1 Packung = 500 g."""
    if einheit_schluessel(von) == einheit_schluessel(nach):
        return 1.0
    v, n, i = einheit_basis(von), einheit_basis(nach), einheit_basis(inhalt_einheit) if inhalt else None
    if v and n and v[0] == n[0]:
        return v[1] / n[1]
    if i and n and not v and i[0] == n[0]:
        return inhalt * i[1] / n[1]          # Grocy zählt Packungen, die App g/ml
    if i and v and not n and i[0] == v[0]:
        return v[1] / (inhalt * i[1])        # umgekehrt
    return None

def grocy_plan(daten, form=None):
    """Was ein Import tun würde – für Vorschau UND Import. form: Auswahl aus der Vorschau
    (e_<Einheit> = Einheit der App, a_<Produkt> = Aktion), None = Vorschläge. Schreibt nichts."""
    form = form or {}
    vorhandene = stammdaten_liste("einheit")
    einheiten = {}
    for u in daten["quantity_units"]:
        uid = _gid(u.get("id"))
        vorschlag, eigene = grocy_einheit_vorschlag(u, vorhandene), _g_name(u, 20) or "Stück"
        optionen = vorhandene + [e for e in dict.fromkeys((vorschlag, eigene)) if e not in vorhandene]
        ziel = form.get(f"e_{uid}")
        ziel = ziel if ziel in optionen else vorschlag
        einheiten[uid] = {"id": uid, "name": eigene, "ziel": ziel, "optionen": optionen,
                          "neu": [o for o in optionen if o not in vorhandene],
                          "faktor": einheit_faktor(grocy_einheit_vorschlag(u, []), ziel) or 1.0}
    ohne_einheit = {"ziel": "Stück", "faktor": 1.0}

    def schreibweise(typ, laenge, zeilen):
        """{Grocy-ID: Name} – gibt es den Namen in der App schon (Groß/klein egal), dann in deren Schreibweise."""
        da = {n.casefold(): n for n in stammdaten_liste(typ)}
        return {_gid(z.get("id")): da.get(_g_name(z, laenge).casefold(), _g_name(z, laenge)) for z in zeilen}
    orte = schreibweise("lagerort", 50, daten["locations"])
    frost = {orte[_gid(z.get("id"))] for z in daten["locations"] if _gz(z.get("is_freezer"))}
    kategorien = schreibweise("kategorie", 50, daten["product_groups"])

    da = {l.name.strip().casefold(): l.name for l in EinkaufsListe.query.order_by(EinkaufsListe.id.desc())}
    laeden = {_gid(z.get("id")): da.get(_g_name(z, 100).casefold(), _g_name(z, 100))
              for z in daten.get("shopping_locations", ())}
    # Letzter Einkauf je Produkt (Preis je Bestandseinheit, Geschäft): eigene Auskunft von Grocy, sonst der Bestand
    zuletzt = {}
    for z in sorted(daten["stock"], key=lambda z: str(z.get("purchased_date") or "")) + daten.get("products_last_purchased", []):
        alt = zuletzt.get(_gid(z.get("product_id")), (0.0, None))
        zuletzt[_gid(z.get("product_id"))] = (_gz(z.get("price")) or alt[0], _gid(z.get("shopping_location_id")) or alt[1])

    # Umrechnungen: 1 von = faktor nach; je Produkt gehen vor allgemeinen
    umrechnung = {}
    for c in daten["quantity_unit_conversions"]:
        f = _gz(c.get("factor"))
        if f > 0:
            von, nach, pid = _gid(c.get("from_qu_id")), _gid(c.get("to_qu_id")), _gid(c.get("product_id"))
            umrechnung[(pid, von, nach)] = f
            umrechnung.setdefault((pid, nach, von), 1 / f)
    def faktor(pid, von, nach):
        return 1.0 if von == nach else umrechnung.get((pid, von, nach)) or umrechnung.get((None, von, nach))

    bestand, codes = {}, {}
    for z in daten["stock"]:
        bestand.setdefault(_gid(z.get("product_id")), []).append(z)
    for z in daten["product_barcodes"]:
        codes.setdefault(_gid(z.get("product_id")), []).append(z)

    # Was es in der App schon gibt
    gruppen, nach_id, nach_name = {}, {}, {}
    for p in Produkt.query.order_by(Produkt.id):
        k = _gruppen_schluessel(p)
        gruppen.setdefault(k, []).append(p)
        nach_id[p.id] = k
    for k, zeilen in gruppen.items():
        nach_name.setdefault(_einkauf_name_schluessel(zeilen[0].name), []).append(k)
    code_gehoert = {barcode_norm(b.code): nach_id[b.produkt_id] for b in ProduktBarcode.query if b.produkt_id in nach_id}
    importiert = {}
    for z in GrocyZuordnung.query.order_by(GrocyZuordnung.id):
        k = nach_id.get(z.produkt_id) or ((z.name or "").strip().lower(), z.einheit or "")
        if k in gruppen:
            importiert[(z.grocy_id, z.grocy_erstellt or "")] = (k, z)

    produkte, code_vergeben = [], {}
    for g in sorted(daten["products"], key=lambda g: _g_name(g, 100).lower()):
        gid, name = _gid(g.get("id")), _g_name(g, 100)
        if not gid or not name:
            continue
        lager_e = _gid(g.get("qu_id_stock"))
        e = einheiten.get(lager_e, ohne_einheit)
        einheit, f_einheit, hinweise = e["ziel"], e["faktor"], []

        # Inhalt je Packung aus den Umrechnungen: g/ml zuerst, sonst Stück; bevorzugt je Produkt
        inhalt, inhalt_einheit = None, ""
        if not ist_masseinheit(einheit):
            beste = None
            for (pid, von, nach), f in umrechnung.items():
                b = einheit_basis(grocy_einheit_vorschlag({"name": einheiten[nach]["name"]}, [])) if nach in einheiten else None
                if von != lager_e or pid not in (gid, None) or not b:
                    continue
                if b[0] == "stück" and einheit_schluessel(einheit) == "stück":
                    continue
                rang = (b[0] == "stück", pid is None, nach)
                if beste is None or rang < beste[0]:
                    beste = (rang, f * b[1], {"g": "g", "ml": "ml", "stück": "Stück"}[b[0]])
            if beste and 0 < beste[1] < 1_000_000:
                inhalt, inhalt_einheit = round(beste[1], 3), beste[2]

        # Bestand: je MHD und Lagerort eine Zeile
        zeilen = {}
        for z in bestand.get(gid, []):
            menge = _gz(z.get("amount")) * f_einheit
            if menge <= 0:
                continue
            ort = orte.get(_gid(z.get("location_id"))) or orte.get(_gid(g.get("location_id"))) or ""
            zeile = zeilen.setdefault((_g_mhd(z.get("best_before_date")), ort), {"zu": 0.0, "offen": 0.0})
            zeile["offen" if _gz(z.get("open")) else "zu"] += menge
        zeilen = [{"mhd": k[0], "ort": k[1], **v}
                  for k, v in sorted(zeilen.items(), key=lambda x: (x[0][0] is None, x[0][0] or date.max, x[0][1]))]

        # Schon da? Früher importiert → gleicher Barcode → gleicher Name (gleiche oder umrechenbare Einheit zuerst)
        eigene_codes = []
        for b in codes.get(gid, []):
            roh = re.sub(r"[\s-]", "", str(b.get("barcode") or ""))
            if not re.fullmatch(r"[0-9]{1,50}", roh):
                hinweise.append(f"Barcode „{roh[:30]}“ hat nicht nur Ziffern und fehlt")
                continue
            be, bm = _gid(b.get("qu_id")) or lager_e, _gz(b.get("amount"))
            f = faktor(gid, be, lager_e)
            menge = round((bm if bm > 0 else 1.0) * f * f_einheit, 3) if f and (bm > 0 or be != lager_e) else None
            if not f:
                hinweise.append(f"Barcode {roh}: Menge je Scan nicht umrechenbar, bitte prüfen")
            if menge is not None and (not 0 < menge < 1_000_000 or (menge == 1 and not ist_masseinheit(einheit))):
                menge = None   # 1 Packung = automatisch
            eigene_codes.append({"code": roh, "bezeichnung": " ".join(str(b.get("note") or "").split())[:60],
                                 "menge": menge})
        merker = importiert.get((gid, str(g.get("row_created_timestamp") or "")))
        ziel, grund = (merker[0], "importiert") if merker else (None, "")
        if not ziel:
            ziel = next((code_gehoert[barcode_norm(c["code"])] for c in eigene_codes
                         if barcode_norm(c["code"]) in code_gehoert), None)
            grund = "barcode" if ziel else ""
        def zielfaktor(k):
            q = gruppen[k][0]
            f = einheit_faktor(einheit, q.einheit, inhalt, inhalt_einheit)
            return f if f is not None else einheit_faktor(einheit, q.einheit, q.inhalt, q.inhalt_einheit)
        if not ziel:
            gleich = nach_name.get(_einkauf_name_schluessel(name), [])
            ziel = min(gleich, key=lambda k: (k[1] != einheit, zielfaktor(k) is None), default=None)
            grund = "name" if ziel else ""
        f_ziel = zielfaktor(ziel) if ziel else None

        # Preis und Geschäft – beim vorhandenen Produkt nur, was dort noch fehlt
        preis, laden_id = zuletzt.get(gid, (0.0, None))
        preis = round(preis / f_einheit, 9) if 0 < preis < 1_000_000 else None
        laden = laeden.get(_gid(g.get("shopping_location_id"))) or laeden.get(laden_id) or ""
        kauf_neu = bool(ziel) and bool((preis and f_ziel and gruppen[ziel][0].preis is None)
                                       or (laden and not gruppen[ziel][0].liste_id))

        # Mögliche Aktionen und Vorschlag
        moeglich = []
        if ziel and f_ziel and zeilen:
            moeglich.append("buchen")
        if (name.lower(), einheit) not in gruppen:
            moeglich.append("neu")
        if ziel and (eigene_codes or kauf_neu):
            moeglich.append("barcodes")
        moeglich.append("nein")
        aktion = "nein"
        if grund == "importiert":
            hinweise.append(f"schon übernommen am {merker[1].importiert.strftime('%d.%m.%Y')}")
        elif not _gz(g.get("active", 1)):
            hinweise.append("in Grocy inaktiv")
        elif _gz(g.get("no_own_stock")):
            hinweise.append("Oberprodukt ohne eigenen Bestand")
        elif ziel and f_ziel:
            aktion = "buchen" if "buchen" in moeglich else "barcodes" if "barcodes" in moeglich else "nein"
        elif "neu" in moeglich:
            aktion = "neu"
        elif "barcodes" in moeglich:
            aktion = "barcodes"
        if ziel and not f_ziel:
            hinweise.append(f"in der App in {gruppen[ziel][0].einheit or 'einer anderen Einheit'} gezählt – "
                            f"{einheit} lässt sich nicht umrechnen")
        gewaehlt = form.get(f"a_{gid}")
        aktion = gewaehlt if gewaehlt in moeglich else aktion

        # Barcodes, die schon zu einem anderen Produkt gehören, bleiben dort – ein Scan findet nur eins
        behalten = []
        if aktion != "nein":
            f_code = (f_ziel or 1.0) if aktion != "neu" else 1.0
            einheit_ziel = einheit if aktion == "neu" else gruppen[ziel][0].einheit
            for c in eigene_codes:
                n = barcode_norm(c["code"])
                besitzer = code_gehoert.get(n)
                if (besitzer and (aktion == "neu" or besitzer != ziel)) or code_vergeben.get(n, gid) != gid:
                    anderer = gruppen[besitzer][0].name if besitzer else "einem anderen Produkt"
                    hinweise.append(f"Barcode {c['code']} gehört schon zu „{anderer}“ und bleibt dort"
                                    if besitzer else f"Barcode {c['code']} hat in Grocy schon ein anderes Produkt")
                    continue
                code_vergeben[n] = gid
                if aktion != "neu" and f_ziel != 1.0:
                    if f_ziel is None:
                        c = dict(c, menge=None)
                    elif c["menge"] or not ist_masseinheit(einheit):
                        m = round((c["menge"] or 1.0) * f_code, 3)
                        c = dict(c, menge=None if m <= 0 or (m == 1 and not ist_masseinheit(einheit_ziel)) else m)
                behalten.append(c)
        text = str(g.get("description") or "")[:20000]
        produkte.append({
            "gid": gid, "erstellt": str(g.get("row_created_timestamp") or "")[:30], "name": name, "einheit": einheit,
            "kategorie": kategorien.get(_gid(g.get("product_group_id"))) or "Sonstiges",
            "ort": orte.get(_gid(g.get("location_id"))) or "",
            "mindest": round(max(0.0, _gz(g.get("min_stock_amount"))) * f_einheit, 3),
            "notiz": BeautifulSoup(text, "html.parser").get_text("\n", strip=True)[:2000] if text else "",
            "inhalt": inhalt, "inhalt_einheit": inhalt_einheit, "zeilen": zeilen, "preis": preis, "laden": laden,
            "preis_text": preis_text(round(preis * preis_faktor(einheit), 4)) if preis else "",
            "summe": round(sum(z["zu"] + z["offen"] for z in zeilen), 3),
            "offen": any(z["offen"] for z in zeilen),
            "orte": list(dict.fromkeys(z["ort"] for z in zeilen if z["ort"])),
            "barcodes": eigene_codes if aktion == "nein" else behalten,
            "ziel": ziel, "ziel_name": gruppen[ziel][0].name if ziel else "",
            "ziel_einheit": gruppen[ziel][0].einheit if ziel else "", "ziel_faktor": f_ziel, "grund": grund,
            "moeglich": moeglich, "aktion": aktion, "hinweise": hinweise})
    return {"einheiten": [e for e in einheiten.values()
                          if any(_gid(g.get("qu_id_stock")) == e["id"] for g in daten["products"])],
            "neue_listen": sorted({p["laden"] for p in produkte if p["laden"]
                                   and p["laden"].strip().casefold() not in da}),
            "produkte": produkte, "frost": frost, "gruppen": gruppen,
            "zahlen": {a: sum(p["aktion"] == a for p in produkte) for a in ("neu", "buchen", "barcodes", "nein")}}

def db_sicherung_anlegen(zweck):
    """Kopie der Datenbank nach sicherungen/ (die letzten 5 je Zweck bleiben) → Dateiname."""
    os.makedirs(SICHERUNG_DIR, exist_ok=True)
    name = f"vorrat_{zweck}_{datetime.now().strftime('%Y-%m-%d_%H%M%S')}.db"
    quelle, ziel = sqlite3.connect(DB_PATH), sqlite3.connect(os.path.join(SICHERUNG_DIR, name))
    try:
        quelle.backup(ziel)
    finally:
        ziel.close()
        quelle.close()
    alte = sorted(f for f in os.listdir(SICHERUNG_DIR) if re.fullmatch(rf"vorrat_{re.escape(zweck)}_[\d_-]+\.db", f))
    for f in alte[:-5]:
        try:
            os.remove(os.path.join(SICHERUNG_DIR, f))
        except OSError:
            pass
    return name

def _grocy_zubuchen(q, z, faktor):
    """Eine Bestandszeile aus Grocy auf die Zeile q buchen. Eine offene Packung zählt in der App als ganze
    Packung mit Füllstand: 0,5 offene Packungen → 1 Packung mit 50 %."""
    zu, offen, prozent = z["zu"] * faktor, z["offen"] * faktor, 100
    if 0 < offen < 1 and not ist_masseinheit(q.einheit):
        prozent, offen = max(1, round(offen * 100)), 1.0
    q.menge = round((q.menge or 0) + zu + offen, 3)
    if offen:
        db.session.flush()
        db.session.execute(db.text("UPDATE produkt SET angebrochen=1, angebrochen_prozent=:p "
                                   "WHERE id=:id AND COALESCE(angebrochen, 0)=0"), {"p": prozent, "id": q.id})

def grocy_uebernehmen(plan):
    """Führt den Plan aus – ohne Commit; bei einem Fehler rollt der Aufrufer alles zurück."""
    konserviert, gruppen = konserv_art(), plan["gruppen"]
    neue_orte = set()
    def merken(typ, name):
        if name and name not in bekannt[typ]:
            stammdaten_sicherstellen(typ, name)
            bekannt[typ].add(name)
            if typ == "lagerort":
                neue_orte.add(name)
    bekannt = {typ: set(stammdaten_liste(typ)) for typ in STAMM_FELD}
    listen = {l.name.strip().casefold(): l.id for l in EinkaufsListe.query.order_by(EinkaufsListe.id.desc())}
    def kaufdaten_ergaenzen(zeilen, preis, laden):
        """Fehlenden Preis und fehlendes Geschäft eintragen; eine Einkaufsliste dafür bei Bedarf anlegen."""
        q = zeilen[0]
        liste_id = q.liste_id
        if laden and not liste_id:
            k = laden.strip().casefold()
            if k not in listen:
                neu = EinkaufsListe(name=laden)
                db.session.add(neu)
                db.session.flush()
                listen[k] = neu.id
            liste_id = listen[k]
        kaufdaten_setzen(q, q.preis if q.preis is not None else preis, liste_id, zeilen)
    for g in plan["produkte"]:
        if g["aktion"] == "nein":
            continue
        if g["aktion"] == "neu":
            k = (g["name"].lower(), g["einheit"])
            schon = gruppen.get(k, [])        # zwei Grocy-Produkte mit gleichem Namen
            merken("einheit", g["einheit"])
            merken("kategorie", g["kategorie"])
            zeilen = []
            for z in g["zeilen"] or [{"mhd": None, "ort": g["ort"], "zu": 0.0, "offen": 0.0}]:
                merken("lagerort", z["ort"])
                q = Produkt(name=g["name"], menge=0, einheit=g["einheit"], lagerort=z["ort"], mhd=z["mhd"],
                            kategorie=g["kategorie"], notiz=g["notiz"], inhalt=g["inhalt"],
                            inhalt_einheit=g["inhalt_einheit"],
                            mindestmenge=g["mindest"] if not zeilen and not schon else 0)
                db.session.add(q)
                zeilen.append(q)
                _grocy_zubuchen(q, z, 1.0)
            db.session.flush()
            gruppen[k] = schon + zeilen
            alte_codes = barcodes_von(schon[0]) if schon else []
            barcodes_setzen(zeilen[0], alte_codes + g["barcodes"], gruppen[k])
            kaufdaten_ergaenzen(gruppen[k], g["preis"], g["laden"])
        else:
            zeilen = gruppen[g["ziel"]]
            if g["barcodes"]:
                barcodes_setzen(zeilen[0], barcodes_von(zeilen[0]) + g["barcodes"], zeilen)
                db.session.flush()
            f = g["ziel_faktor"]
            kaufdaten_ergaenzen(zeilen, round(g["preis"] / f, 9) if g["preis"] and f else None, g["laden"])
            for z in g["zeilen"] if g["aktion"] == "buchen" else ():
                q = next((q for q in zeilen if q.mhd == z["mhd"] and q.id not in konserviert
                          and (q.lagerort or "").strip().casefold() == z["ort"].casefold()), None)
                if not q:
                    merken("lagerort", z["ort"])
                    q = produkt_zeile_kopieren(zeilen[0], z["mhd"], z["ort"])
                    zeilen.append(q)
                _grocy_zubuchen(q, z, g["ziel_faktor"])
        db.session.flush()
        GrocyZuordnung.query.filter_by(grocy_id=g["gid"], grocy_erstellt=g["erstellt"]).delete()
        db.session.add(GrocyZuordnung(grocy_id=g["gid"], grocy_erstellt=g["erstellt"], produkt_id=zeilen[0].id,
                                      name=zeilen[0].name, einheit=zeilen[0].einheit))
    db.session.flush()
    for ort in neue_orte & plan["frost"]:     # nur neue Lagerorte – vorhandene hat der Nutzer selbst eingestellt
        db.session.execute(db.text("UPDATE stammdaten SET ist_frost=1 WHERE typ='lagerort' AND name=:n"), {"n": ort})

def _grocy_vorschau_holen(token):
    jetzt = time.time()
    for t_alt in [k for k, v in list(GROCY_VORSCHAU.items()) if jetzt - v["zeit"] > GROCY_GUELTIG]:
        GROCY_VORSCHAU.pop(t_alt, None)
    v = GROCY_VORSCHAU.get(token)
    if not v:
        flash("Die Vorschau ist abgelaufen – bitte noch einmal mit Grocy verbinden.", "info")
    return v

@app.route("/grocy-import", methods=["GET", "POST"])
def grocy_import():
    """Schritt 1: Adresse und API-Schlüssel, alles abrufen. Der Schlüssel wird nicht gespeichert."""
    adresse, zert = "", False
    if request.method == "POST":
        adresse, zert = request.form.get("adresse", "").strip()[:300], bool(request.form.get("zert_ignorieren"))
        try:
            daten, version = grocy_abrufen(adresse, request.form.get("schluessel"), zert)
            token = secrets.token_urlsafe(16)
            while len(GROCY_VORSCHAU) >= 3:
                GROCY_VORSCHAU.pop(next(iter(GROCY_VORSCHAU)), None)
            GROCY_VORSCHAU[token] = {"zeit": time.time(), "daten": daten, "version": version, "bericht": None}
            return redirect(url_for("grocy_import_vorschau", token=token))
        except GrocyFehler as e:
            flash(str(e), "danger")
    return render_template("grocy_import.html", ansicht="verbinden", adresse=adresse, zert=zert)

@app.route("/grocy-import/<token>", methods=["GET", "POST"])
def grocy_import_vorschau(token):
    """Schritt 2: Vorschau mit Auswahl (POST = Einheit geändert, neu berechnen) – danach der Bericht."""
    v = _grocy_vorschau_holen(token)
    if not v:
        return redirect(url_for("grocy_import"))
    if v["bericht"]:
        return render_template("grocy_import.html", ansicht="bericht", bericht=v["bericht"])
    return render_template("grocy_import.html", ansicht="vorschau", token=token, version=v["version"],
                           plan=grocy_plan(v["daten"], request.form))

@app.route("/grocy-import/<token>/start", methods=["POST"])
def grocy_import_start(token):
    """Schritt 3: Datenbank sichern, dann alles in einer Transaktion übernehmen."""
    with _GROCY_LOCK:
        v = _grocy_vorschau_holen(token)
        if not v:
            return redirect(url_for("grocy_import"))
        if not v["bericht"]:   # Doppelklick: der erste Import zählt
            sicherung = ""
            try:
                sicherung = db_sicherung_anlegen("vor_grocy_import")
                plan = grocy_plan(v["daten"], request.form)
                grocy_uebernehmen(plan)
                db.session.commit()
            except Exception as e:
                db.session.rollback()
                print(f"Grocy-Import fehlgeschlagen: {type(e).__name__}: {e}", flush=True)
                flash("Der Import ist fehlgeschlagen, es wurde nichts übernommen. Details stehen im Protokoll der App."
                      if sicherung else "Die Datenbank ließ sich nicht sichern – der Import wurde nicht gestartet.",
                      "danger")
                return redirect(url_for("grocy_import_vorschau", token=token))
            v["bericht"] = {"zahlen": plan["zahlen"], "sicherung": sicherung,
                            "zeilen": [{k: g[k] for k in ("name", "aktion", "hinweise", "ziel_name")}
                                       for g in plan["produkte"]]}
            v["daten"] = None
    return redirect(url_for("grocy_import_vorschau", token=token))

# ── Einstellungen Route ────────────────────────────────────────────────────────

@app.route("/einstellungen", methods=["GET", "POST"])
def einstellungen():
    s = get_settings()
    einkauf_count = Einkaufsliste.query.filter_by(erledigt=False).count()
    if request.method == "POST":
        # Bestehende Werte als Default → Teil-Formulare setzen nichts zurück
        s.sprache = request.form.get("sprache", s.sprache)
        s.waehrung = request.form.get("waehrung", s.waehrung)
        if request.form.get("theme") in THEMES:
            s.theme = request.form["theme"]
        if request.form.get("farbe") in FARBEN:
            s.farbe = request.form["farbe"]
        if "kalender_entity" in request.form:
            s.kalender_entity = request.form.get("kalender_entity", "").strip()
        if "timer_notify" in request.form:
            dienst = request.form.get("timer_notify", "").strip().lower()[:100]
            if dienst and not NOTIFY_DIENST_RE.match(dienst):
                flash("Ungültiger notify-Dienstname – erlaubt sind nur Kleinbuchstaben, Ziffern und _ "
                      "(z. B. mobile_app_handy).", "danger")
                return redirect(url_for("einstellungen"))
            s.timer_notify = dienst
        if "timer_text" in request.form:
            s.timer_text = request.form.get("timer_text", "").strip()[:200]
        if "ha_todo_einstellungen" in request.form:
            # je Einkaufsliste ein Feld ha_todo_<id>; jede To-do-Liste in HA darf nur zu EINER Liste gehören
            zuordnung = {}
            for l in EinkaufsListe.query.all():
                if f"ha_todo_{l.id}" in request.form:
                    ent = request.form.get(f"ha_todo_{l.id}", "").strip().lower()
                    zuordnung[l.id] = ent if HA_TODO_ENTITY_RE.match(ent) else ""
            belegt = [e for e in zuordnung.values() if e]
            if len(belegt) != len(set(belegt)):
                flash("Jede To-do-Liste in Home Assistant kann nur mit einer Einkaufsliste abgeglichen werden.",
                      "danger")
                return redirect(url_for("einstellungen") + "#ha-einkaufsliste")
            ha_todo_einstellungen_setzen(s, zuordnung, bool(request.form.get("ha_todo_einbuchen")))
        if "scan_einstellungen" in request.form:  # Checkbox fehlt im POST, wenn sie aus ist
            s.mindest_auto_liste = bool(request.form.get("mindest_auto_liste"))
            liste_id = request.form.get("scan_liste_id", type=int)
            s.scan_liste_id = liste_id if liste_id and EinkaufsListe.query.get(liste_id) else None
            for feld in ("scan_modus_hand", "scan_modus_kamera"):   # Scan-Station, "" = gewählte Kachel
                if feld in request.form:
                    m = request.form.get(feld, "")
                    setattr(s, feld, m if m in SCAN_MODI else "")
            for q in ScanQuelle.query.all():      # fester Modus je Scanner, "" = wie im Event gesendet
                if f"scan_quelle_{q.id}" in request.form:
                    m = request.form.get(f"scan_quelle_{q.id}", "")
                    q.modus = m if m in SCAN_MODI else ""
        if "ki_task_entity" in request.form:
            ent = request.form.get("ki_task_entity", "").strip().lower()
            s.ki_task_entity = ent if KI_ENTITY_RE.match(ent) else ""
        db.session.commit()
        flash("Einstellungen gespeichert.", "success")
        return redirect(url_for("einstellungen"))
    kalender = ha_kalender_liste()
    notify_dienste = ha_notify_dienste()
    verwaltung = {
        "lagerort":  stammdaten_mit_anzahl("lagerort"),
        "kategorie": stammdaten_mit_anzahl("kategorie"),
        "einheit":   stammdaten_mit_anzahl("einheit"),
    }
    listen = EinkaufsListe.query.order_by(EinkaufsListe.erstellt, EinkaufsListe.id).all()
    return render_template("einstellungen.html",
        settings=s, einkauf_count=einkauf_count, kalender=kalender,
        notify_dienste=notify_dienste, verwaltung=verwaltung,
        listen=listen, scan_status=SCAN_STATUS, im_ha=bool(os.environ.get("SUPERVISOR_TOKEN")),
        scan_quellen=ScanQuelle.query.order_by(ScanQuelle.name).all(), scan_modi_text=SCAN_MODI_TEXT,
        ha_todo=ha_todo_listen(), ha_todo_status=HA_TODO_STATUS,
        ki_dienste=ha_ki_dienste())

@app.route("/einstellungen/scanner/<int:id>/vergessen", methods=["POST"])
def scan_quelle_vergessen(id):
    """Scanner aus der Liste nehmen (z. B. Tippfehler in quelle) – scannt er wieder, erscheint er neu."""
    q = ScanQuelle.query.get_or_404(id)
    name = q.name
    db.session.delete(q)
    db.session.commit()
    flash(f"Scanner „{name}“ vergessen.", "info")
    return redirect(url_for("einstellungen") + "#scanner")

# ── HA Kalender Integration ───────────────────────────────────────────────────

KAL_MARKER = "[essensplan"  # Präfix; pro Eintrag: [essensplan:ID]
MAHLZEIT_ZEIT = {
    "fruehstueck": ("08:00:00", "08:30:00"),
    "mittag":      ("12:00:00", "12:30:00"),
    "abend":       ("18:00:00", "18:30:00"),
}

def _ha_api():
    """Gibt (API-Basis-URL, Header) zurück – oder (None, None) außerhalb HA."""
    token = os.environ.get("SUPERVISOR_TOKEN", "")
    if not token:
        return None, None
    return "http://supervisor/core/api", {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }

def ha_kalender_liste():
    """Liefert alle verfügbaren calendar.* Entitäten aus Home Assistant."""
    api, hdr = _ha_api()
    if not api:
        return []
    try:
        r = requests.get(f"{api}/states", headers=hdr, timeout=(3, 7))
        r.raise_for_status()
        return sorted([
            {"entity_id": s["entity_id"],
             "name": s.get("attributes", {}).get("friendly_name", s["entity_id"])}
            for s in r.json() if s["entity_id"].startswith("calendar.")
        ], key=lambda c: c["name"].lower())
    except Exception as e:
        print(f"HA Kalender-Liste Fehler: {e}", flush=True)
        return []

def ha_kalender_events_holen(ent, start_iso, end_iso):
    """Liest Kalender-Events im Zeitraum (REST, read-only)."""
    api, hdr = _ha_api()
    if not api:
        return []
    r = requests.get(f"{api}/calendars/{ent}", headers=hdr,
                     params={"start": start_iso, "end": end_iso}, timeout=(3, 7))
    r.raise_for_status()
    return r.json()

def ha_kalender_event_erstellen(ent, summary, start_dt, end_dt, description):
    """Erstellt ein Kalender-Event via calendar.create_event Service (REST)."""
    api, hdr = _ha_api()
    if not api:
        return False
    try:
        r = requests.post(f"{api}/services/calendar/create_event", headers=hdr,
            json={"entity_id": ent, "summary": summary,
                  "start_date_time": start_dt, "end_date_time": end_dt,
                  "description": description}, timeout=(3, 7))
        r.raise_for_status()
        return True
    except Exception as e:
        print(f"HA Kalender create Fehler ({ent}): {e}", flush=True)
        return False

def ha_kalender_event_loeschen(ent, uid):
    """Löscht ein Kalender-Event via WebSocket (REST kann das nicht)."""
    token = os.environ.get("SUPERVISOR_TOKEN", "")
    if not token or not uid:
        return False
    try:
        import websocket  # websocket-client
    except ImportError:
        print("HA Kalender löschen: websocket-client fehlt", flush=True)
        return False
    ws = None
    try:
        ws = websocket.create_connection("ws://supervisor/core/websocket", timeout=7)
        first = json.loads(ws.recv())
        if first.get("type") == "auth_required":
            ws.send(json.dumps({"type": "auth", "access_token": token}))
            auth = json.loads(ws.recv())
            if auth.get("type") != "auth_ok":
                print(f"HA Kalender WS Auth fehlgeschlagen: {auth}", flush=True)
                return False
        ws.send(json.dumps({"id": 1, "type": "calendar/event/delete",
                            "entity_id": ent, "uid": uid}))
        resp = json.loads(ws.recv())
        if not resp.get("success"):
            print(f"HA Kalender löschen fehlgeschlagen: {resp}", flush=True)
        return bool(resp.get("success"))
    except Exception as e:
        print(f"HA Kalender löschen Fehler ({ent}): {e}", flush=True)
        return False
    finally:
        if ws:
            try: ws.close()
            except Exception: pass

def kalender_eintrag_loeschen(ent, datum, entry_id):
    """Löscht das/die Kalender-Event(s) eines bestimmten Plan-Eintrags."""
    try:
        events = ha_kalender_events_holen(
            ent, datum.isoformat() + "T00:00:00",
            (datum + timedelta(days=1)).isoformat() + "T00:00:00")
    except Exception as e:
        print(f"HA Kalender lesen Fehler: {e}", flush=True)
        return 0
    marker = f"[essensplan:{entry_id}]"
    n = 0
    for e in events:
        if marker in (e.get("description") or ""):
            if ha_kalender_event_loeschen(ent, e.get("uid")):
                n += 1
    return n

def kalender_eintrag_schreiben(ent, ev):
    """Upsert: altes Event dieses Eintrags löschen, dann neu erstellen.
    Gibt True bei Erfolg zurück (Aufrufer setzt dann cal_synced_at)."""
    name = ev.rezept.name if ev.rezept else ev.freitext
    if not name:
        return False
    kalender_eintrag_loeschen(ent, ev.datum, ev.id)
    label = dict(MAHLZEITEN).get(ev.mahlzeit, ev.mahlzeit)
    z1, z2 = MAHLZEIT_ZEIT.get(ev.mahlzeit, ("12:00:00", "12:30:00"))
    return ha_kalender_event_erstellen(
        ent, f"{label}: {name}",
        f"{ev.datum.isoformat()} {z1}", f"{ev.datum.isoformat()} {z2}",
        f"Geplant über Vorratsverwaltung [essensplan:{ev.id}]")

def kalender_reconcile(ent, von, bis):
    """Zwei-Wege: im HA-Kalender gelöschte Mahlzeiten auch aus dem Plan entfernen.
    Nur Einträge berücksichtigen, die >90s synchronisiert sind (Schutz vor HA-Verzögerung)."""
    if not os.environ.get("SUPERVISOR_TOKEN", ""):
        return 0

    grenze = datetime.utcnow() - timedelta(seconds=90)
    kandidaten = Essensplan.query.filter(
        Essensplan.datum >= von, Essensplan.datum <= bis,
        Essensplan.cal_synced_at.isnot(None),
        Essensplan.cal_synced_at < grenze).all()
    # Nichts synchronisiert in dieser Woche → kein Kalender-Aufruf nötig (schneller Seitenaufruf)
    if not kandidaten:
        return 0

    try:
        events = ha_kalender_events_holen(
            ent, von.isoformat() + "T00:00:00",
            (bis + timedelta(days=1)).isoformat() + "T00:00:00")
    except Exception as e:
        print(f"HA Kalender Reconcile lesen Fehler: {e}", flush=True)
        return 0  # Kalender nicht erreichbar → nichts löschen
    vorhanden = set()
    for e in events:
        for m in re.findall(r"\[essensplan:(\d+)\]", e.get("description") or ""):
            vorhanden.add(int(m))
    geloescht = 0
    for ev in kandidaten:
        if ev.id not in vorhanden:
            db.session.delete(ev)
            geloescht += 1
    if geloescht:
        db.session.commit()
        print(f"Reconcile: {geloescht} im Kalender gelöschte Mahlzeiten aus Plan entfernt.", flush=True)
    return geloescht

# ── HA Sensor Integration ─────────────────────────────────────────────────────

# ── Kochtimer (portabel: HA-Event + Sensor + optionale Notify) ─────────────────
def ha_notify_dienste():
    """notify.*-Dienste der jeweiligen HA-Installation (live abgefragt, nichts hartkodiert)."""
    api, hdr = _ha_api()
    if not api:
        return []
    try:
        r = requests.get(f"{api}/services", headers=hdr, timeout=(3, 7))
        r.raise_for_status()
        for d in r.json():
            if d.get("domain") == "notify":
                return sorted(d.get("services", {}).keys())
    except Exception as e:
        print(f"HA Notify-Liste Fehler: {e}", flush=True)
    return []

def _ha_post(pfad, payload, was):
    """POST an die HA-API mit Status-Prüfung + Logging. True bei Erfolg (No-op außerhalb HA)."""
    api, hdr = _ha_api()
    if not api:
        return False
    try:
        r = requests.post(f"{api}/{pfad}", headers=hdr, json=payload, timeout=5)
        r.raise_for_status()
        return True
    except requests.HTTPError as e:
        print(f"HA {was} HTTP-Fehler: {e.response.status_code} {e.response.text[:200]}", flush=True)
    except Exception as e:
        print(f"HA {was} Fehler: {e}", flush=True)
    return False

def ha_state_setzen(entity_id, state, attributes=None):
    """Setzt einen HA-Zustand."""
    return _ha_post(f"states/{entity_id}", {"state": str(state), "attributes": attributes or {}},
                    f"state ({entity_id})")

def ha_event_feuern(event_type, daten=None):
    """Feuert ein HA-Event."""
    return _ha_post(f"events/{event_type}", daten or {}, f"Event ({event_type})")

NOTIFY_DIENST_RE = re.compile(r"^[a-z0-9_]{1,100}$")  # HA-Dienstnamen: nur a-z, 0-9, _

def ha_notify_senden(dienst, titel, nachricht):
    """Ruft notify.<dienst> auf (nur wenn konfiguriert). Der Name landet im API-Pfad,
    darum strikt validieren – kein '/', '..' o.ä."""
    if not dienst:
        return False
    if not NOTIFY_DIENST_RE.match(dienst):
        print(f"HA Notify: ungültiger Dienstname '{dienst[:40]}' – abgelehnt", flush=True)
        return False
    return _ha_post(f"services/notify/{dienst}", {"title": titel, "message": nachricht},
                    f"Notify ({dienst})")

def timer_nachricht(vorlage, label, rezept, sekunden):
    """Baut den Benachrichtigungstext (Platzhalter {label}/{rezept}/{zeit})."""
    zeit = minuten_formatiert(round(sekunden / 60)) or f"{sekunden} s"
    if vorlage:
        # Bewusst KEIN str.format(): eine Vorlage könnte damit über {label.__class__...}
        # Objekt-Interna auslesen. Einfaches Ersetzen der drei Platzhalter ist sicher.
        return (vorlage.replace("{label}", label or "")
                       .replace("{rezept}", rezept or "")
                       .replace("{zeit}", zeit))
    return "⏲️ Kochtimer fertig" + (f" – {label}" if label else "")

_kochtimer_lock = threading.Lock()
_kochtimer = {"aktiv": False, "timer": None, "ende": 0.0, "label": "", "rezept": "",
              "fertig_um": 0.0, "fertig_label": "", "fertig_rezept": ""}
KOCHTIMER_FERTIG_ANZEIGE = 600  # Sekunden, wie lange "fertig" im Sensor stehen bleibt

def kochtimer_sensor_aktualisieren():
    """Hält sensor.vorrat_kochtimer aktuell (idle / läuft / fertig).
    Wird auch von der 5-Min-Schleife aufgerufen -> Sensor überlebt HA-Neustarts."""
    with _kochtimer_lock:
        aktiv, ende = _kochtimer["aktiv"], _kochtimer["ende"]
        label, rezept = _kochtimer["label"], _kochtimer["rezept"]
        fertig_um = _kochtimer["fertig_um"]
        fertig_label, fertig_rezept = _kochtimer["fertig_label"], _kochtimer["fertig_rezept"]
    attrs = {"friendly_name": "Vorrat Kochtimer"}
    if aktiv:
        attrs.update({"icon": "mdi:timer-sand", "label": label, "rezept": rezept,
                      "rest_sekunden": max(0, int(round(ende - time.time()))),
                      "endet_um": datetime.fromtimestamp(ende).isoformat(timespec="seconds")})
        return ha_state_setzen("sensor.vorrat_kochtimer", "läuft", attrs)
    if fertig_um and time.time() - fertig_um < KOCHTIMER_FERTIG_ANZEIGE:
        attrs.update({"icon": "mdi:timer-alert", "label": fertig_label, "rezept": fertig_rezept,
                      "fertig_um": datetime.fromtimestamp(fertig_um).isoformat(timespec="seconds")})
        return ha_state_setzen("sensor.vorrat_kochtimer", "fertig", attrs)
    attrs.update({"icon": "mdi:timer-outline", "label": "", "rezept": ""})
    return ha_state_setzen("sensor.vorrat_kochtimer", "idle", attrs)

def _kochtimer_melden(label, rezept, sekunden):
    """Meldet 'Timer fertig' an HA: Event + Sensor 'fertig' + optionale Notify.
    Wird vom Ablauf-Callback UND vom Test-Button genutzt. Gibt True zurück, wenn Notify gesendet."""
    print(f"Kochtimer fertig: '{label or '-'}' ({sekunden} s) -> Event vorrat_kochtimer_fertig", flush=True)
    ha_event_feuern("vorrat_kochtimer_fertig",
                    {"label": label, "rezept": rezept, "sekunden": sekunden})
    with _kochtimer_lock:
        _kochtimer.update({"fertig_um": time.time(), "fertig_label": label, "fertig_rezept": rezept})
    kochtimer_sensor_aktualisieren()
    try:
        with app.app_context():
            s = get_settings()
            dienst = (getattr(s, "timer_notify", "") or "").strip()
            vorlage = (getattr(s, "timer_text", "") or "").strip()
    except Exception:
        dienst, vorlage = "", ""
    if dienst:
        return ha_notify_senden(dienst, "Vorratsverwaltung", timer_nachricht(vorlage, label, rezept, sekunden))
    return False

def _kochtimer_fertig(label, rezept, sekunden):
    """Callback beim Ablauf des Timers."""
    with _kochtimer_lock:
        _kochtimer.update({"aktiv": False, "timer": None, "ende": 0.0})
    _kochtimer_melden(label, rezept, sekunden)

@app.route("/kochtimer/start", methods=["POST"])
def kochtimer_start():
    try:
        sekunden = int(float(request.form.get("sekunden", 0)))
    except (ValueError, TypeError):
        sekunden = 0
    sekunden = max(1, min(sekunden, 6 * 3600))  # 1 s .. 6 h
    label = (request.form.get("label") or "").strip()[:60]
    rezept = (request.form.get("rezept") or "").strip()[:100]
    ende = time.time() + sekunden
    with _kochtimer_lock:
        if _kochtimer["timer"]:
            _kochtimer["timer"].cancel()
        tmr = threading.Timer(sekunden, _kochtimer_fertig, args=(label, rezept, sekunden))
        tmr.daemon = True
        _kochtimer.update({"aktiv": True, "timer": tmr, "ende": ende, "label": label, "rezept": rezept})
        tmr.start()
    print(f"Kochtimer gestartet: '{label or '-'}' {sekunden} s", flush=True)
    kochtimer_sensor_aktualisieren()
    return {"ok": True, "ende": ende, "sekunden": sekunden}

@app.route("/kochtimer/stop", methods=["POST"])
def kochtimer_stop():
    with _kochtimer_lock:
        if _kochtimer["timer"]:
            _kochtimer["timer"].cancel()
        _kochtimer.update({"aktiv": False, "timer": None, "ende": 0.0, "fertig_um": 0.0})
    kochtimer_sensor_aktualisieren()
    return {"ok": True}

@app.route("/kochtimer/status")
def kochtimer_status():
    with _kochtimer_lock:
        aktiv = _kochtimer["aktiv"]
        rest = max(0, int(round(_kochtimer["ende"] - time.time()))) if aktiv else 0
        return {"aktiv": aktiv, "rest": rest,
                "label": _kochtimer["label"], "rezept": _kochtimer["rezept"]}

@app.route("/kochtimer/test", methods=["POST"])
def kochtimer_test():
    """Test-Button in den Einstellungen: feuert Event + Sensor 'fertig' + Notify sofort."""
    if not _ha_api()[0]:
        flash("Kein Home Assistant erreichbar (SUPERVISOR_TOKEN fehlt) – Test nur im Add-on möglich.", "danger")
        return redirect(url_for("einstellungen"))
    notify_ok = _kochtimer_melden("Test", "", 0)
    dienst = (get_settings().timer_notify or "").strip()
    if dienst and not notify_ok:
        flash(f"Event + Sensor gesendet, aber notify.{dienst} ist fehlgeschlagen – siehe Add-on-Log.", "warning")
    else:
        flash("Test gesendet: Event vorrat_kochtimer_fertig + sensor.vorrat_kochtimer = fertig"
              + (f" + notify.{dienst}" if dienst else "") + ".", "success")
    return redirect(url_for("einstellungen"))

# ── Scan-Event aus Home Assistant (ESP32-/USB-Scanner) ─────────────────────────
# Ein Scanner meldet sich bei Home Assistant, eine Automation feuert das Event vorrat_scan:
#   event_type: vorrat_scan
#   event_data: {barcode: "4001234567890", modus: aus|ein|liste, menge: 1 (optional), quelle: "…" (optional)}
# Die App lauscht per Websocket darauf, bucht und antwortet mit dem Event vorrat_scan_ergebnis.
# Jede quelle wird als Scanner gemerkt (ScanQuelle); ein dort eingestellter fester Modus gilt statt modus.

SCAN_EVENT = "vorrat_scan"
SCAN_ERGEBNIS_EVENT = "vorrat_scan_ergebnis"
ESPHOME_SCAN_EVENT = "esphome.barcode_scanned"  # ESPHome-Konfiguration dvejsada/ha-barcode-scanner (siehe README)
SCAN_MODI = ("aus", "ein", "liste")
SCAN_MODI_TEXT = {"aus": "📤 Ausbuchen", "ein": "📥 Einbuchen", "liste": "🛒 Auf die Einkaufsliste"}
SCAN_ENTPRELLUNG_S = 2.0  # gleicher Code im gleichen Modus innerhalb dieser Zeit = Doppel-Lesung
_scan_zuletzt = {}         # (barcode, modus) → time.monotonic()
_scan_lock = threading.Lock()
SCAN_STATUS = {"verbunden": False, "letzter": None}  # für die Anzeige in den Einstellungen

def _kurzname(name):
    """Produktname für kurze Ansagen: bis zur ersten Zahl oder Klammer
    („Frische Weidemilch 1.5% Fett (Arla)“ → „Frische Weidemilch“)."""
    kurz = re.sub(r"\s*[\(\d].*$", "", name or "").strip()
    return kurz or (name or "")

def _scan_ergebnis(barcode, modus, status, meldung, p=None, kurz=None, **extra):
    """Einheitliches Ergebnis (wird 1:1 als vorrat_scan_ergebnis gefeuert). bestand/mindestmenge gelten
    wie in der Übersicht je Produkt über alle MHD-Zeilen. meldung_kurz = Satz für Ansagen beim
    Einscannen vieler Produkte hintereinander."""
    summe, mind = gruppe_bestand(p) if p else (None, None)
    erg = {"barcode": barcode, "modus": modus, "status": status, "erfolg": status == "ok",
           "meldung": meldung, "meldung_kurz": kurz or meldung,
           "produkt": p.name if p else None, "produkt_id": p.id if p else None,
           "bestand": summe, "einheit": p.einheit if p else None, "mindestmenge": mind,
           "unter_mindestmenge": bool(p and summe < (mind or 0))}
    erg.update(extra)
    return erg

def scan_verarbeiten(barcode, modus, menge=None):
    """Verarbeitet einen Scan und gibt das Ergebnis-Dict zurück (mit Commit).
    status: ok | unbekannt (Barcode keinem Produkt zugeordnet) | fehler."""
    barcode = re.sub(r"\D", "", str(barcode or ""))
    modus = str(modus or "").strip().lower()
    if not (6 <= len(barcode) <= 14):
        return _scan_ergebnis(barcode, modus, "fehler", "Ungültiger Barcode.")
    if modus not in SCAN_MODI:
        return _scan_ergebnis(barcode, modus, "fehler",
                              f"Unbekannter Modus „{modus}“ – erlaubt: {', '.join(SCAN_MODI)}.")
    if menge is not None:
        menge = _zahl_oder_none(str(menge))  # Event-Daten: Zahl oder Text („1,5“)
        if menge is None or not (0 < menge < 1_000_000):
            return _scan_ergebnis(barcode, modus, "fehler", "Ungültige Menge.")

    kandidaten = produkte_mit_barcode(barcode)
    if not kandidaten:
        daten, _ = openfoodfacts_abrufen(barcode)
        name = (daten or {}).get("name") or None
        meldung = (f"{name} ist noch nicht im Vorrat." if name
                   else f"Barcode {barcode} ist keinem Produkt zugeordnet.")
        return _scan_ergebnis(barcode, modus, "unbekannt", meldung, off_name=name,
                              kurz=f"{_kurzname(name)} unbekannt" if name else "Unbekannter Barcode")

    p = scan_reihenfolge(kandidaten)[0]  # dieselbe Zeile wie beim Scan in der App
    einheit = p.einheit or ""
    kurz = _kurzname(p.name)

    if modus == "liste":
        if offener_eintrag(p):
            return _scan_ergebnis(barcode, modus, "ok", f"{p.name} steht schon auf der Einkaufsliste.", p,
                                  kurz=f"{kurz} steht schon auf der Liste",
                                  aktion="schon_auf_liste", auf_einkaufsliste=True)
        liste = ziel_liste(p)
        e = scan_auf_liste(p, barcode, liste, menge)
        db.session.commit()
        return _scan_ergebnis(barcode, modus, "ok", f"{p.name} steht jetzt auf der Einkaufsliste „{liste.name}“.",
                              p, kurz=f"{kurz} auf der Liste", aktion="auf_liste", menge=e.menge,
                              auf_einkaufsliste=True, liste=liste.name)

    wert = menge or scan_zubuchmenge(p, barcode)
    if not wert:
        return _scan_ergebnis(barcode, modus, "fehler",
                              f"Packungsgröße von {p.name} unbekannt – bitte die Menge mitschicken "
                              f"oder in der App buchen.", p, menge_noetig=True)

    if modus == "aus":
        war_leer = gruppe_bestand(p)[0] <= 0
        # Mehrere Packungen auf einmal (6er-Pack, menge im Event): Reicht diese Zeile nicht, den Rest von den
        # nächsten nehmen. Eine einzelne Packung (auch in g/ml) leert dagegen höchstens ihre eigene Zeile.
        rest = wert
        for q in scan_reihenfolge(gruppe_zeilen(p)) if wert > 1 and not ist_masseinheit(einheit) else [p]:
            ab = min(q.menge or 0, rest)
            q.menge = round((q.menge or 0) - ab, 3)
            rest = round(rest - ab, 3)
        e = nachkauf_pruefen(p)
        db.session.commit()
        summe, mind = gruppe_bestand(p)
        if war_leer:
            meldung, kurz_text = f"{p.name} war schon aufgebraucht.", f"{kurz} war schon aufgebraucht"
        elif summe <= 0:
            meldung, kurz_text = f"{p.name} ist aufgebraucht.", f"{kurz} aufgebraucht"
        else:
            meldung = f"{p.name}: noch {zahl_de(summe, 3)} {einheit} im Vorrat."
            kurz_text = f"{kurz}, noch {zahl_de(summe, 3)}"
        auf_liste = bool(e or offener_eintrag(p))
        if e:
            meldung += f" Steht jetzt auf der Einkaufsliste „{e.liste.name}“."
            kurz_text += ", auf der Einkaufsliste"
        elif summe < (mind or 0) and not auf_liste:
            meldung += " Unter Mindestmenge."
        return _scan_ergebnis(barcode, modus, "ok", meldung.replace("  ", " "), p, kurz=kurz_text,
                              aktion="ausgebucht", menge=round(wert, 3), auf_einkaufsliste=auf_liste,
                              liste=e.liste.name if e else None)

    # modus == "ein": zubuchen; ein mit dem Produkt (einer seiner MHD-Zeilen) verknüpfter offener
    # Listeneintrag wird abgehakt. Freitext-Einträge bleiben stehen (keine Buchung ohne feste Zuordnung).
    p.menge = round((p.menge or 0) + wert, 3)
    zeilen_ids = [q.id for q in gruppe_zeilen(p)]
    e = (Einkaufsliste.query.filter(Einkaufsliste.produkt_id.in_(zeilen_ids), Einkaufsliste.erledigt == False)  # noqa: E712
         .order_by(Einkaufsliste.hinzugefuegt, Einkaufsliste.id).first())
    if e:
        e.erledigt = True
        e.in_bestand = True  # gebucht ist die gescannte Menge, nicht die Listenmenge
    db.session.commit()
    summe, _ = gruppe_bestand(p)
    meldung = f"{p.name} aufgefüllt: jetzt {zahl_de(summe, 3)} {einheit}.".replace(" .", ".")
    if e:
        meldung += " Von der Einkaufsliste abgehakt."
    return _scan_ergebnis(barcode, modus, "ok", meldung, p, kurz=f"{kurz}, jetzt {zahl_de(summe, 3)}",
                          aktion="eingebucht", menge=round(wert, 3),
                          abgehakt=bool(e), auf_einkaufsliste=bool(offener_eintrag(p)))

SCAN_QUELLEN_MAX = 30  # Schutz, falls eine Automation in quelle z. B. die Uhrzeit mitschickt

def scan_quelle_merken(name, esphome=False):
    """Merkt sich einen Scanner (quelle bzw. ESPHome-Gerätename) für die Einstellungen, mit Zeitpunkt des
    letzten Scans (mit Commit)."""
    try:
        q = ScanQuelle.query.filter_by(name=name).first()
        if not q:
            if ScanQuelle.query.count() >= SCAN_QUELLEN_MAX:
                return
            q = ScanQuelle(name=name, modus="")
            db.session.add(q)
        q.zuletzt = datetime.now()
        if esphome:
            q.esphome = True
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        print(f"Scanner „{name}“ nicht gemerkt: {e}", flush=True)

def scan_event_annehmen(daten, esphome=False):
    """Nimmt die event_data eines vorrat_scan-Events an: entprellen, verarbeiten, Ergebnis feuern.
    Hat der Scanner (quelle) in den Einstellungen einen festen Modus, gilt der statt modus aus dem Event.
    Gibt das Ergebnis zurück (None = als Doppel-Lesung verworfen). Braucht einen App-Kontext."""
    daten = daten if isinstance(daten, dict) else {}
    barcode = re.sub(r"\D", "", str(daten.get("barcode") or ""))
    quelle = daten.get("quelle")
    quelle = quelle.strip()[:100] if isinstance(quelle, str) and quelle.strip() else None
    fest = None
    if quelle:
        q = ScanQuelle.query.filter_by(name=quelle).first()
        fest = q.modus if q and q.modus in SCAN_MODI else None
    modus = fest or str(daten.get("modus") or "").strip().lower()
    jetzt = time.monotonic()
    with _scan_lock:
        zuletzt = _scan_zuletzt.get((barcode, modus))
        if zuletzt is not None and jetzt - zuletzt < SCAN_ENTPRELLUNG_S:
            print(f"Scan {barcode} ({modus}) doppelt innerhalb {SCAN_ENTPRELLUNG_S:g} s – ignoriert", flush=True)
            return None
        _scan_zuletzt[(barcode, modus)] = jetzt
        for k in [k for k, t in _scan_zuletzt.items() if jetzt - t > 60]:
            del _scan_zuletzt[k]  # nicht endlos wachsen lassen
    try:
        if not modus:
            erg = _scan_ergebnis(barcode, modus, "fehler",
                                 f"Kein Modus – in den Einstellungen für den Scanner „{quelle}“ einen festen Modus "
                                 f"wählen oder im Event modus mitschicken." if quelle else
                                 "Kein Modus – im Event modus mitschicken (aus, ein oder liste) oder eine quelle, "
                                 "die in den Einstellungen einen festen Modus bekommt.", kurz="Kein Modus")
        else:
            erg = scan_verarbeiten(barcode, modus, daten.get("menge"))
    except Exception as e:
        db.session.rollback()
        print(f"Scan {barcode} ({modus}) Fehler: {e}", flush=True)
        erg = _scan_ergebnis(barcode, modus, "fehler", "Interner Fehler – siehe Log der App.")
    erg["modus_fest"] = bool(fest)
    if quelle:
        erg["quelle"] = quelle  # z. B. welcher Scanner – für die Rückmeldung am richtigen Gerät
        scan_quelle_merken(quelle, esphome=esphome)
    print(f"Scan {barcode} ({modus}{', ' + quelle if quelle else ''}): {erg['status']} – {erg['meldung']}", flush=True)
    SCAN_STATUS["letzter"] = {"zeit": datetime.now().strftime("%d.%m. %H:%M"), "modus": modus, "quelle": quelle,
                              "status": erg["status"], "meldung": erg["meldung"]}
    ha_event_feuern(SCAN_ERGEBNIS_EVENT, erg)
    ha_todo_anstossen()  # Scan kann die Einkaufsliste geändert haben
    return erg

def esphome_scan_annehmen(daten):
    """ESPHome-Scanner direkt, ohne Automation (Event esphome.barcode_scanned mit barcode und device): Der
    Scanner erscheint unter seinem Gerätenamen in den Einstellungen. Gebucht wird nur, wenn er dort einen
    festen Modus hat – sonst bleibt es bei einer Automation, die den Scan als vorrat_scan weiterreicht (würde
    die App dann auch selbst buchen, zählte jeder Scan doppelt). Braucht einen App-Kontext."""
    daten = daten if isinstance(daten, dict) else {}
    geraet = str(daten.get("device") or "").strip()[:100]
    if not geraet:
        return None
    q = ScanQuelle.query.filter_by(name=geraet).first()
    if q and q.modus in SCAN_MODI:
        return scan_event_annehmen({"barcode": daten.get("barcode"), "quelle": geraet}, esphome=True)
    scan_quelle_merken(geraet, esphome=True)
    print(f"ESP32-Scanner „{geraet}“: noch kein fester Modus – gebucht wird nur über eine Automation "
          f"(Event {SCAN_EVENT})", flush=True)
    return None

# ── Scan-Station: eigene Seite fürs Küchen-Tablet (Handscanner oder Kamera) ──
# Modus wählen (Einbuchen / Ausbuchen / auf die Einkaufsliste), jeder Scan bucht sofort. Verarbeitet wird
# genau wie beim Scanner über Home Assistant (scan_verarbeiten), nur ohne Entprellung – zwei gleiche Scans
# hintereinander sind hier zwei Packungen – und ohne Rückmeldung an HA.

@app.route("/scan-station")
def scan_station():
    """?modus=ein|aus|liste wählt den Modus vor (z. B. für ein Lesezeichen am Tablet)."""
    modus = request.args.get("modus", "")
    s = get_settings()
    # Ziel-Liste wie standard_einkaufsliste(), aber ohne beim bloßen Anzeigen eine Liste anzulegen
    liste = (EinkaufsListe.query.get(s.scan_liste_id) if s.scan_liste_id else None) or \
        EinkaufsListe.query.order_by(EinkaufsListe.erstellt, EinkaufsListe.id).first()
    return render_template("scan_station.html", modus=modus if modus in SCAN_MODI else "",
                           liste_name=liste.name if liste else "Einkauf",
                           mindest_auto=bool(s.mindest_auto_liste), fest=scan_station_fest(s),
                           scan_modi_text=SCAN_MODI_TEXT)

def scan_station_fest(s):
    """Feste Modi der Scan-Station je Eingabeweg aus den Einstellungen: {"hand": …, "kamera": …}, "" = Kachel."""
    return {weg: (m if m in SCAN_MODI else "")
            for weg, m in (("hand", s.scan_modus_hand), ("kamera", s.scan_modus_kamera))}

@app.route("/scan-station/scan", methods=["POST"])
def scan_station_scan():
    """Ein Scan an der Scan-Station (AJAX): code, modus (ein|aus|liste), weg (hand = Handscanner/Tastatur,
    kamera = Kamera bzw. Scanner der HA-App; hat der Weg in den Einstellungen einen festen Modus, gilt der),
    optional menge. Antwort wie vorrat_scan_ergebnis (mit modus_fest), dazu url (Produktseite) bzw. neu_url
    (unbekannter Barcode → neues Produkt)."""
    code = re.sub(r"\D", "", request.form.get("code") or "")
    fest = scan_station_fest(get_settings()).get(request.form.get("weg") or "", "")
    modus = fest or request.form.get("modus") or ""
    try:
        erg = scan_verarbeiten(code, modus, request.form.get("menge") or None)
    except Exception as e:
        db.session.rollback()
        print(f"Scan-Station {code} ({modus}) Fehler: {e}", flush=True)
        erg = _scan_ergebnis(code, modus, "fehler", "Interner Fehler – siehe Log der App.")
    erg["modus_fest"] = bool(fest)
    if erg.get("produkt_id"):
        erg["url"] = url_for("produkt_detail", id=erg["produkt_id"])
    if erg["status"] == "unbekannt":
        erg["neu_url"] = url_for("produkt_neu", barcode=erg["barcode"])
    return jsonify(erg)

def _ha_ws_verbinden(token, url):
    """Websocket zu HA öffnen, anmelden und vorrat_scan (id 1) sowie esphome.barcode_scanned (id 2)
    abonnieren. Gibt die Verbindung zurück. Die Änderungen abgeglichener To-do-Listen bestellt
    _ha_ws_schleife() auf derselben Verbindung."""
    import websocket  # websocket-client
    ws = websocket.create_connection(url, timeout=10)
    try:
        erste = json.loads(ws.recv())
        if erste.get("type") == "auth_required":
            ws.send(json.dumps({"type": "auth", "access_token": token}))
            auth = json.loads(ws.recv())
            if auth.get("type") != "auth_ok":
                raise RuntimeError(f"Anmeldung fehlgeschlagen: {auth.get('type')}")
        for abo_id, event in ((1, SCAN_EVENT), (2, ESPHOME_SCAN_EVENT)):
            ws.send(json.dumps({"id": abo_id, "type": "subscribe_events", "event_type": event}))
            antwort = json.loads(ws.recv())
            if not antwort.get("success"):
                raise RuntimeError(f"Abonnieren von {event} fehlgeschlagen: {antwort}")
        return ws
    except Exception:
        ws.close()
        raise

def _ha_ws_schleife(token, url="ws://supervisor/core/websocket", stopp=None):
    """EINE Websocket-Verbindung zu HA für alles, was die App von dort hören muss:
    - das Event vorrat_scan (Scanner über HA, Abo id 1) → scan_event_annehmen()
    - das Event esphome.barcode_scanned (ESPHome-Scanner direkt, Abo id 2) → esphome_scan_annehmen()
    - Änderungen der abgeglichenen To-do-Listen (je Liste ein todo/item/subscribe) → ha_todo_anstossen().
      Wird in den Einstellungen eine Liste dazu-, ab- oder umgestellt, wird auf derselben Verbindung umbestellt.
    Verbindet nach HA-Neustarts von selbst neu; hängt die Verbindung (keine Antwort auf ping), ebenso."""
    import websocket
    pause = 5
    while not (stopp and stopp.is_set()):
        ws = None
        try:
            ws = _ha_ws_verbinden(token, url)
            SCAN_STATUS["verbunden"] = True
            pause = 5
            print(f"Scan-Event: lausche auf {SCAN_EVENT} und {ESPHOME_SCAN_EVENT}", flush=True)
            ws.settimeout(30)
            naechste_id, offener_ping = 3, False
            abos = {}                      # abonnierte To-do-Liste → id ihres Abos
            while not (stopp and stopp.is_set()):
                soll = _ha_todo_entities_lesen()
                if soll != set(abos):      # frisch verbunden oder Einstellungen geändert
                    for ent in [e for e in abos if e not in soll]:
                        ws.send(json.dumps({"id": naechste_id, "type": "unsubscribe_events",
                                            "subscription": abos.pop(ent)}))
                        naechste_id += 1
                        HA_TODO_STATUS["abos"].pop(ent, None)
                        HA_TODO_STATUS["abo_fehler"].pop(ent, None)
                    for ent in sorted(soll - set(abos)):
                        abos[ent], naechste_id = naechste_id, naechste_id + 1
                        HA_TODO_STATUS["abos"][ent] = False
                        ws.send(json.dumps({"id": abos[ent], "type": "todo/item/subscribe", "entity_id": ent}))
                    ha_todo_anstossen()    # beim (Wieder-)Verbinden und nach Umstellen einmal komplett abgleichen
                try:
                    nachricht = json.loads(ws.recv())
                except websocket.WebSocketTimeoutException:
                    if offener_ping:
                        raise RuntimeError("keine Antwort auf ping")
                    ws.send(json.dumps({"id": naechste_id, "type": "ping"}))
                    naechste_id, offener_ping = naechste_id + 1, True
                    continue
                offener_ping = False
                typ, nid = nachricht.get("type"), nachricht.get("id")
                todo_ent = next((e for e, i in abos.items() if i == nid), None)
                if todo_ent:
                    if typ == "result":
                        HA_TODO_STATUS["abos"][todo_ent] = bool(nachricht.get("success"))
                        if nachricht.get("success"):
                            HA_TODO_STATUS["abo_fehler"].pop(todo_ent, None)
                        else:
                            grund = (nachricht.get("error") or {}).get("message") or "unbekannter Fehler"
                            HA_TODO_STATUS["abo_fehler"][todo_ent] = str(grund)[:200]
                            print(f"HA-Einkaufsliste: Änderungen von {todo_ent} nicht abonnierbar ({grund}) – "
                                  f"abgeglichen wird dann alle 5 Minuten", flush=True)
                    elif typ == "event":
                        ha_todo_anstossen()
                elif typ == "event" and nid in (1, 2):
                    daten = (nachricht.get("event") or {}).get("data") or {}
                    with app.app_context():
                        if nid == 1:
                            scan_event_annehmen(daten)
                        else:
                            esphome_scan_annehmen(daten)
        except Exception as e:
            if not (stopp and stopp.is_set()):
                print(f"Verbindung zu Home Assistant weg ({e}) – neuer Versuch in {pause} s", flush=True)
        finally:
            SCAN_STATUS["verbunden"] = False
            HA_TODO_STATUS["abos"].clear()
            HA_TODO_STATUS["abo_fehler"].clear()
            if ws:
                try: ws.close()
                except Exception: pass
        if stopp:
            stopp.wait(pause)
        else:
            time.sleep(pause)
        pause = min(pause * 2, 60)

def ha_websocket_starten():
    """Startet die Websocket-Verbindung zu HA (Scan-Event und Änderungen der To-do-Listen) – nur
    innerhalb von Home Assistant."""
    token = os.environ.get("SUPERVISOR_TOKEN", "")
    if not token:
        return None
    t = threading.Thread(target=_ha_ws_schleife, args=(token,), daemon=True, name="ha-websocket")
    t.start()
    return t

# ── Abgleich der Einkaufslisten mit To-do-Listen in Home Assistant (#7) ────────
# Je Einkaufsliste höchstens eine To-do-Liste (EinkaufsListe.ha_todo_entity), jede To-do-Liste gehört
# höchstens einer Einkaufsliste. Die App-Liste ist führend, die HA-To-do-Liste ihr Spiegel – Änderungen auf
# beiden Seiten kommen an:
#   App → HA: neue/geänderte/erledigte/gelöschte Einträge
#   HA → App: abgehakt (optional einbuchen), wieder geöffnet, umbenannt, gelöscht, neu hinzugefügt
#             (z. B. per Sprachassistent „Milch auf die Einkaufsliste“)
# Ein Hintergrund-Thread gleicht ab, sobald sich in der App etwas ändert (nach jedem POST, nach Scans)
# oder HA eine Änderung meldet (Websocket todo/item/subscribe) – und zur Sicherheit alle 5 Minuten.

HA_TODO_NOETIG = 1 | 2 | 4  # TodoListEntityFeature: CREATE_TODO_ITEM, DELETE_TODO_ITEM, UPDATE_TODO_ITEM
HA_TODO_ENTITY_RE = re.compile(r"^todo\.[a-z0-9_]{1,100}$")
# abos: To-do-Liste → Abo bestätigt (Websocket); abo_fehler: To-do-Liste → Grund, wenn HA das Abo ablehnt
HA_TODO_STATUS = {"abos": {}, "zeit": None, "fehler": None, "abo_fehler": {}, "aenderungen": 0}
_ha_todo_anstoss = threading.Event()
_ha_todo_lock = threading.Lock()
_MASS_EINHEITEN = {"g", "kg", "mg", "ml", "l", "cl", "dl"}

def ha_todo_listen():
    """To-do-Listen der jeweiligen HA, die anlegen, ändern und löschen können – live gelesen."""
    api, hdr = _ha_api()
    if not api:
        return []
    try:
        r = requests.get(f"{api}/states", headers=hdr, timeout=(3, 7))
        r.raise_for_status()
        return sorted([
            {"entity_id": s["entity_id"],
             "name": s.get("attributes", {}).get("friendly_name", s["entity_id"])}
            for s in r.json()
            if s["entity_id"].startswith("todo.")
            and (int(s.get("attributes", {}).get("supported_features") or 0) & HA_TODO_NOETIG) == HA_TODO_NOETIG
        ], key=lambda d: d["name"].lower())
    except Exception as e:
        print(f"HA To-do-Listen Fehler: {e}", flush=True)
        return []

def ha_todo_anstossen():
    """Abgleich bald ausführen (der Hintergrund-Thread fasst mehrere Anstöße zusammen)."""
    _ha_todo_anstoss.set()

def ha_todo_text(e):
    """So steht ein App-Eintrag in HA: „Milch“, „Milch (2 Packung)“, „Mehl (1 kg)“ – die Menge nur,
    wenn sie etwas aussagt (nicht bei 1 Stück/Packung …). Nicht jede To-do-Liste hat ein Beschreibungsfeld
    (die Einkaufsliste von HA z. B. nicht), darum steht die Menge im Text."""
    menge, einheit = e.menge or 1, (e.einheit or "").strip()
    if menge == 1 and einheit.lower() not in _MASS_EINHEITEN:
        return e.name[:200]
    return f"{e.name} ({zahl_de(menge, 3)} {einheit})".replace(" )", ")")[:200]

_HA_TODO_MENGE_RE = re.compile(r"^(.*?)\s*\((\d+(?:[.,]\d+)?)\s*([^()]*)\)\s*$")

def ha_todo_text_lesen(text):
    """Umkehrung von ha_todo_text(): (Name, Menge oder None, Einheit oder None)."""
    text = (text or "").strip()
    m = _HA_TODO_MENGE_RE.match(text)
    if m and m.group(1).strip():
        return m.group(1).strip()[:100], float(m.group(2).replace(",", ".")), (m.group(3).strip()[:20] or None)
    return text[:100], None, None

def _ha_todo_dienst(dienst, daten, antwort=False):
    """Ruft todo.<dienst> in HA auf. Wirft bei Fehlern."""
    api, hdr = _ha_api()
    url = f"{api}/services/todo/{dienst}" + ("?return_response" if antwort else "")
    r = requests.post(url, headers=hdr, json=daten, timeout=(3, 15))
    r.raise_for_status()
    return r.json() if antwort else None

def ha_todo_eintraege(entity_id):
    """Alle Einträge der HA-Liste: [{uid, summary, status}, …]. Wirft bei Fehlern – dann darf NICHT
    abgeglichen werden (sonst sähe eine nicht erreichbare Liste aus wie eine leere)."""
    antwort = _ha_todo_dienst("get_items", {"entity_id": entity_id}, antwort=True)
    eintraege = ((antwort.get("service_response") or {}).get(entity_id) or {}).get("items")
    if not isinstance(eintraege, list):
        raise RuntimeError("unerwartete Antwort von todo.get_items")
    return [i for i in eintraege if isinstance(i, dict) and i.get("uid")]

def _ha_todo_abhaken(e, einbuchen):
    """In HA abgehakt → in der App erledigt; auf Wunsch einbuchen, aber nur fest verknüpfte Einträge
    (Freitext wird nie automatisch gebucht)."""
    e.erledigt = True
    if einbuchen and e.produkt_id and not e.in_bestand:
        eintrag_in_bestand(e)

def _ha_todo_paar_abgleichen(ent, z, e, h, einbuchen):
    """Ein bekanntes Paar (App-Eintrag e ↔ HA-Eintrag h, Zuordnung z) abgleichen: Erledigt-Status und Text
    in beide Richtungen. Wer vom zuletzt abgeglichenen Stand abweicht, hat geändert; ändern beide, gewinnt
    HA. Gibt die Zahl der Änderungen zurück – ohne Commit."""
    aenderungen = 0
    ha_erledigt = h.get("status") == "completed"
    if ha_erledigt != z.erledigt_stand:          # in HA abgehakt / wieder geöffnet
        if ha_erledigt and not e.erledigt:
            _ha_todo_abhaken(e, einbuchen)
        elif not ha_erledigt and e.erledigt:
            e.erledigt = False
        z.erledigt_stand = ha_erledigt; aenderungen += 1
    elif bool(e.erledigt) != z.erledigt_stand:   # in der App abgehakt / zurückgenommen
        _ha_todo_dienst("update_item", {"entity_id": ent, "item": z.uid,
                                        "status": "completed" if e.erledigt else "needs_action"})
        z.erledigt_stand = bool(e.erledigt); aenderungen += 1
    if (h.get("summary") or "") != z.text_stand:  # in HA umbenannt
        name, menge, einheit = ha_todo_text_lesen(h.get("summary"))
        if name and _einkauf_name_schluessel(name) != _einkauf_name_schluessel(e.name):
            e.name = name
            e.produkt_id = None          # neuer Name → Verknüpfung neu bestimmen
            p = produkt_fuer_eintrag(e)
            e.produkt_id = p.id if p else None
        if menge:
            e.menge, e.einheit = menge, (einheit or e.einheit)
        z.text_stand = h.get("summary") or ""
        aenderungen += 1
    soll = ha_todo_text(e)
    if soll != z.text_stand:                      # in der App geändert (oder Text normalisieren)
        _ha_todo_dienst("update_item", {"entity_id": ent, "item": z.uid, "rename": soll})
        z.text_stand = soll; aenderungen += 1
    return aenderungen

def ha_todo_abgleich_einmal():
    """Ein Abgleich-Durchlauf über alle Einkaufslisten, die eine To-do-Liste in HA haben (braucht einen
    App-Kontext). Gibt die Zahl der Änderungen zurück. Scheitert eine Liste (z. B. To-do-Liste in HA
    gelöscht), werden die anderen trotzdem abgeglichen; danach RuntimeError mit den Fehlern.
    Läuft unter _ha_todo_lock – das Umstellen in den Einstellungen nimmt dieselbe Sperre, darum liest ein
    Durchlauf erst darin, welche Liste zu welcher To-do-Liste gehört."""
    if not _ha_api()[0]:
        return 0
    with _ha_todo_lock:
        einbuchen = bool(get_settings().ha_todo_einbuchen)
        _ha_todo_zuordnungen_aufraeumen()
        db.session.commit()
        paare = [(l.id, l.name, l.ha_todo_entity) for l in EinkaufsListe.query
                 .filter(EinkaufsListe.ha_todo_entity != "").order_by(EinkaufsListe.id).all()]
        aenderungen, fehler, warten = 0, [], False
        for liste_id, name, ent in paare:
            try:
                n, w = _ha_todo_liste_abgleichen(liste_id, ent, einbuchen)
                aenderungen, warten = aenderungen + n, warten or w
            except Exception as e:
                db.session.rollback()
                fehler.append(f"{name}: {e}")
        if warten and aenderungen:
            ha_todo_anstossen()  # Einträge, die eben erst von einer anderen To-do-Liste frei wurden: gleich nachschicken
        if fehler:
            raise RuntimeError("; ".join(fehler))
        return aenderungen

def _ha_todo_liste_abgleichen(liste_id, ent, einbuchen):
    """Gleicht eine Einkaufsliste mit ihrer To-do-Liste ent ab. Gibt (Änderungen, warten) zurück – warten:
    offene Einträge hängen noch an einer anderen To-do-Liste (die Liste wurde umgestellt) und kommen erst
    nach deren Abgleich hierher. Festgehalten (commit) wird nach jedem Paar, das sich geändert hat, und vor
    den Aufrufen in Schritt 3: so hält der Abgleich während der Aufrufe an HA keine Schreibsperre der
    Datenbank, und was HA schon übernommen hat, steht auch dann in der Datenbank, wenn später etwas schiefgeht."""
    ha_items = ha_todo_eintraege(ent)
    nach_uid = {i["uid"]: i for i in ha_items}
    eintraege = {e.id: e for e in Einkaufsliste.query.filter_by(liste_id=liste_id).all()}
    zuordnungen = HaTodoZuordnung.query.filter_by(entity_id=ent).all()
    eigene_e = {z.eintrag_id for z in zuordnungen}
    zugeordnet_e = {eid for (eid,) in db.session.query(HaTodoZuordnung.eintrag_id).all()}  # auch andere Listen
    zugeordnet_u = {z.uid for z in zuordnungen}
    warten = any(e.id in zugeordnet_e and e.id not in eigene_e and not e.erledigt for e in eintraege.values())
    aenderungen = 0

    # 1) bekannte Paare: Löschungen, Erledigt-Status und Text in beide Richtungen
    for z in zuordnungen:
        e, h = eintraege.get(z.eintrag_id), nach_uid.get(z.uid)
        if e is None and h is None:
            db.session.delete(z)
        elif e is None:                     # in der App gelöscht (oder die To-do-Liste gehört jetzt dieser Liste)
            _ha_todo_dienst("remove_item", {"entity_id": ent, "item": [z.uid]})
            db.session.delete(z); aenderungen += 1
        elif h is None:                     # in HA gelöscht
            del eintraege[e.id]
            # Abgehakt, aber noch nicht eingebucht (z. B. „Abgehakte entfernen“ in HA, nachdem im Laden
            # abgehakt wurde): Eintrag bleibt für „📦 Alle buchen“ in der App, nur die Zuordnung geht.
            if not (e.erledigt and not e.in_bestand):
                db.session.delete(e)
            db.session.delete(z); aenderungen += 1
        else:
            aenderungen += _ha_todo_paar_abgleichen(ent, z, e, h, einbuchen)
        if db.session.new or db.session.dirty or db.session.deleted:
            db.session.commit()

    # 2) neue offene HA-Einträge: zu einem gleichnamigen offenen App-Eintrag ohne Partner legen,
    #    sonst in der App anlegen (z. B. per Sprachassistent hinzugefügt). Erledigte neue ignorieren.
    offen_ohne = [e for e in eintraege.values() if e.id not in zugeordnet_e and not e.erledigt]
    for h in ha_items:
        if h["uid"] in zugeordnet_u or h.get("status") == "completed":
            continue
        name, menge, einheit = ha_todo_text_lesen(h.get("summary"))
        if not name:
            continue
        e = next((x for x in offen_ohne
                  if _einkauf_name_schluessel(x.name) == _einkauf_name_schluessel(name)), None)
        if e:
            offen_ohne.remove(e)
        else:
            e = Einkaufsliste(liste_id=liste_id, name=name, menge=menge or 1, einheit=einheit or "Stück")
            p = produkt_fuer_eintrag(e)
            if p:
                e.produkt_id = p.id
                if not einheit:
                    e.einheit = p.einheit or e.einheit
                e.einzelpreis = preis_fuer_eintrag(p, e.einheit)
            db.session.add(e)
            db.session.flush()
        db.session.add(HaTodoZuordnung(eintrag_id=e.id, entity_id=ent, uid=h["uid"], erledigt_stand=False,
                                       text_stand=h.get("summary") or ""))
        zugeordnet_u.add(h["uid"]); aenderungen += 1

    # 3) offene App-Einträge ohne Partner nach HA schicken. todo.add_item liefert keine uid –
    #    danach neu lesen und die neuen Einträge über ihren Text zuordnen. Geht dabei etwas schief,
    #    ordnet der nächste Durchlauf die schon angelegten HA-Einträge in Schritt 2 per Namen zu.
    senden = [(e.id, ha_todo_text(e)) for e in offen_ohne]
    db.session.commit()  # Schritt 1–2 festhalten, bevor HA aufgerufen wird
    if senden:
        vorher = set(nach_uid)
        for _, text in senden:
            _ha_todo_dienst("add_item", {"entity_id": ent, "item": text})
        neu = [i for i in ha_todo_eintraege(ent) if i["uid"] not in vorher and i["uid"] not in zugeordnet_u]
        for eintrag_id, text in senden:
            h = next((i for i in neu if (i.get("summary") or "") == text), None)
            if h:
                neu.remove(h)
                db.session.add(HaTodoZuordnung(eintrag_id=eintrag_id, entity_id=ent, uid=h["uid"],
                                               erledigt_stand=False, text_stand=text))
                aenderungen += 1
        db.session.commit()
    return aenderungen, warten

def _ha_todo_zuordnungen_aufraeumen():
    """Zuordnungen zu To-do-Listen verwerfen, die keiner Einkaufsliste mehr gehören (abgewählt, Liste
    gelöscht) – ohne Commit. Ihre Einträge bleiben dort in HA stehen. Gehört die To-do-Liste jetzt einer
    anderen Einkaufsliste, bleiben die Zuordnungen: Deren Abgleich nimmt dann die Einträge der bisherigen
    Liste aus HA heraus, statt sie in die neue Liste zu kopieren."""
    zugewiesen = {ent for (ent,) in db.session.query(EinkaufsListe.ha_todo_entity).all() if ent}
    for z in HaTodoZuordnung.query.all():
        if (z.entity_id or "") not in zugewiesen:
            db.session.delete(z)

def ha_todo_einstellungen_setzen(s, zuordnung, einbuchen):
    """Speichert, welche Einkaufsliste mit welcher To-do-Liste in HA abgeglichen wird ({liste_id: entity_id
    oder ""}), und die Einbuchen-Einstellung – mit Commit und unter der Sperre des Abgleichs, damit kein
    laufender Durchlauf danach noch Zuordnungen nach altem Stand schreibt."""
    with _ha_todo_lock:
        for l in EinkaufsListe.query.filter(EinkaufsListe.id.in_(list(zuordnung))).all():
            l.ha_todo_entity = zuordnung[l.id]
        s.ha_todo_einbuchen = einbuchen
        db.session.flush()
        _ha_todo_zuordnungen_aufraeumen()
        db.session.commit()

def _ha_todo_arbeiter(stopp=None):
    """Hintergrund-Thread: gleicht ab, wenn angestoßen – sonst alle 5 Minuten."""
    while not (stopp and stopp.is_set()):
        _ha_todo_anstoss.wait(300)
        _ha_todo_anstoss.clear()
        time.sleep(1)  # kurz sammeln: mehrere Änderungen hintereinander = ein Durchlauf
        _ha_todo_anstoss.clear()
        try:
            with app.app_context():
                n = ha_todo_abgleich_einmal()
                HA_TODO_STATUS.update(zeit=datetime.now().strftime("%d.%m. %H:%M"), fehler=None)
                if n:
                    HA_TODO_STATUS["aenderungen"] += n
                    print(f"HA-Einkaufsliste: {n} Änderung(en) abgeglichen", flush=True)
        except Exception as e:
            try:
                with app.app_context():
                    db.session.rollback()
            except Exception:
                pass
            HA_TODO_STATUS["fehler"] = str(e)[:200]
            print(f"HA-Einkaufsliste: Abgleich fehlgeschlagen ({e})", flush=True)

def _ha_todo_entities_lesen():
    """Alle To-do-Listen in HA, die gerade einer Einkaufsliste gehören."""
    with app.app_context():
        return {ent for (ent,) in db.session.query(EinkaufsListe.ha_todo_entity).all() if ent}

def ha_todo_starten():
    """Startet den Abgleich-Thread (nur innerhalb von Home Assistant). Änderungen in HA meldet die
    gemeinsame Websocket-Verbindung (_ha_ws_schleife)."""
    if not os.environ.get("SUPERVISOR_TOKEN"):
        return None
    t = threading.Thread(target=_ha_todo_arbeiter, daemon=True, name="ha-todo-abgleich")
    t.start()
    return t

@app.after_request
def ha_todo_nach_aenderung(resp):
    """Nach jeder Änderung in der App (POST) den Abgleich anstoßen – billig, falls er aus ist."""
    if request.method == "POST" and os.environ.get("SUPERVISOR_TOKEN"):
        ha_todo_anstossen()
    return resp

def ha_sensoren_aktualisieren():
    """Schreibt Vorrats-Statistiken als Sensoren in Home Assistant."""
    import threading, time

    SUPERVISOR_TOKEN = os.environ.get("SUPERVISOR_TOKEN", "")
    HA_URL = "http://supervisor/core/api"

    if not SUPERVISOR_TOKEN:
        return  # Nicht in HA-Umgebung

    def sensor_setzen(entity_id, state, attributes=None):
        try:
            resp = requests.post(
                f"{HA_URL}/states/{entity_id}",
                headers={
                    "Authorization": f"Bearer {SUPERVISOR_TOKEN}",
                    "Content-Type": "application/json"
                },
                json={"state": str(state), "attributes": attributes or {}},
                timeout=5
            )
            resp.raise_for_status()  # Wirft Exception bei HTTP 4xx/5xx
        except requests.HTTPError as e:
            print(f"HA Sensor HTTP-Fehler ({entity_id}): {e.response.status_code} {e.response.text[:200]}", flush=True)
        except Exception as e:
            print(f"HA Sensor Fehler ({entity_id}): {e}", flush=True)

    def update_loop():
        time.sleep(10)  # Warten bis Flask gestartet ist
        while True:
            try:
                with app.app_context():
                    heute = date.today()
                    in_7_tagen = heute + timedelta(days=7)
                    in_3_tagen = heute + timedelta(days=3)

                    alle = Produkt.query.all()

                    # Abgelaufen
                    abgelaufen = [p for p in alle if p.mhd and p.mhd < heute]
                    # Bald ablaufend (≤7 Tage)
                    bald = [p for p in alle if p.mhd and heute <= p.mhd <= in_7_tagen]
                    # Kritisch (≤3 Tage)
                    kritisch = [p for p in alle if p.mhd and heute <= p.mhd <= in_3_tagen]
                    # Unter Mindestmenge
                    unter_min = unter_mindest_gruppen(alle)

                    # Einkaufsliste (offene Artikel)
                    einkauf_offen = Einkaufsliste.query.filter_by(erledigt=False).count()

                    # Tiefkühl-/Eingekocht-Bestand – Raw-SQL, da nicht im ORM
                    try:
                        _c = sqlite3.connect(DB_PATH)
                        tiefkuehl = _c.execute(
                            "SELECT COUNT(*) FROM produkt WHERE eingefroren=1 "
                            "OR lagerort IN (SELECT name FROM stammdaten WHERE typ='lagerort' AND ist_frost=1)"
                        ).fetchone()[0]
                        eingekocht_n = _c.execute("SELECT COUNT(*) FROM produkt WHERE eingekocht=1").fetchone()[0]
                        _c.close()
                    except Exception:
                        tiefkuehl = 0
                        eingekocht_n = 0

                    # Sensor: Abgelaufen
                    sensor_setzen("sensor.vorrat_abgelaufen", len(abgelaufen), {
                        "friendly_name": "Vorrat: Abgelaufen",
                        "unit_of_measurement": "Produkte",
                        "state_class": "measurement",
                        "icon": "mdi:food-off",
                        "produkte": [{"name": p.name, "mhd": str(p.mhd)} for p in abgelaufen[:10]]
                    })

                    # Sensor: Bald ablaufend
                    sensor_setzen("sensor.vorrat_bald_ablaufend", len(bald), {
                        "friendly_name": "Vorrat: Bald ablaufend",
                        "unit_of_measurement": "Produkte",
                        "state_class": "measurement",
                        "icon": "mdi:food-clock",
                        "produkte": [{"name": p.name, "mhd": str(p.mhd), "tage": (p.mhd - heute).days} for p in bald[:10]]
                    })

                    # Sensor: Kritisch (≤3 Tage)
                    sensor_setzen("sensor.vorrat_kritisch", len(kritisch), {
                        "friendly_name": "Vorrat: Kritisch (≤3 Tage)",
                        "unit_of_measurement": "Produkte",
                        "state_class": "measurement",
                        "icon": "mdi:food-alert",
                        "produkte": [{"name": p.name, "mhd": str(p.mhd), "tage": (p.mhd - heute).days} for p in kritisch[:10]]
                    })

                    # Sensor: Unter Mindestmenge
                    sensor_setzen("sensor.vorrat_unter_mindestmenge", len(unter_min), {
                        "friendly_name": "Vorrat: Unter Mindestmenge",
                        "unit_of_measurement": "Produkte",
                        "state_class": "measurement",
                        "icon": "mdi:package-down",
                        "produkte": [{"name": p.name, "menge": p.gruppe_menge, "mindestmenge": p.mindestmenge, "einheit": p.einheit} for p in unter_min[:10]]
                    })

                    # Sensor: Gesamt Produkte
                    sensor_setzen("sensor.vorrat_gesamt", len(alle), {
                        "friendly_name": "Vorrat: Gesamt",
                        "unit_of_measurement": "Produkte",
                        "state_class": "measurement",
                        "icon": "mdi:food-apple",
                    })

                    # Sensor: Einkaufsliste (offene Artikel)
                    sensor_setzen("sensor.vorrat_einkaufsliste", einkauf_offen, {
                        "friendly_name": "Vorrat: Einkaufsliste offen",
                        "unit_of_measurement": "Artikel",
                        "state_class": "measurement",
                        "icon": "mdi:cart",
                    })

                    # Sensor: Tiefkühl-Bestand
                    sensor_setzen("sensor.vorrat_tiefkuehl", tiefkuehl, {
                        "friendly_name": "Vorrat: Tiefkühl",
                        "unit_of_measurement": "Produkte",
                        "state_class": "measurement",
                        "icon": "mdi:snowflake",
                    })

                    # Sensor: Eingekocht-Bestand
                    sensor_setzen("sensor.vorrat_eingekocht", eingekocht_n, {
                        "friendly_name": "Vorrat: Eingekocht",
                        "unit_of_measurement": "Produkte",
                        "state_class": "measurement",
                        "icon": "mdi:food-variant",
                    })

                    # Kochtimer-Sensor mitziehen (idle/läuft/fertig) – so existiert er immer,
                    # auch nach einem HA-Neustart (REST-States sind sonst flüchtig)
                    kochtimer_sensor_aktualisieren()

                    print(f"HA Sensoren aktualisiert: {len(abgelaufen)} abgelaufen, {len(bald)} bald, {len(unter_min)} unter Min., {einkauf_offen} Einkauf offen, {tiefkuehl} TK, {eingekocht_n} EK.", flush=True)

            except Exception as e:
                print(f"HA Update Fehler: {e}", flush=True)

            time.sleep(300)  # alle 5 Minuten aktualisieren

    t = threading.Thread(target=update_loop, daemon=True)
    t.start()

def db_migrieren():
    """Erstellt fehlende Tabellen und Spalten ohne Datenverlust."""
    with app.app_context():
        db.create_all()
        import sqlite3 as _sq
        conn = _sq.connect(DB_PATH)
        cur = conn.cursor()

        def spalte_existiert(tabelle, spalte):
            cur.execute(f"PRAGMA table_info({tabelle})")
            return any(row[1] == spalte for row in cur.fetchall())

        def tabelle_existiert(tabelle):
            cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (tabelle,))
            return cur.fetchone() is not None

        # einkaufs_liste
        if not tabelle_existiert("einkaufs_liste"):
            cur.execute("""CREATE TABLE einkaufs_liste (
                id INTEGER PRIMARY KEY,
                name VARCHAR(100) NOT NULL,
                erstellt DATETIME DEFAULT CURRENT_TIMESTAMP
            )""")
            cur.execute("INSERT INTO einkaufs_liste (name) VALUES ('Einkauf')")
            conn.commit()

        # einkaufsliste neue Spalten
        if tabelle_existiert("einkaufsliste"):
            for spalte, typ in [
                ("liste_id", "INTEGER"),
                ("einzelpreis", "FLOAT"),
                ("in_bestand", "BOOLEAN DEFAULT 0"),
                ("position", "INTEGER DEFAULT 0"),
                ("produkt_id", "INTEGER"),
            ]:
                if not spalte_existiert("einkaufsliste", spalte):
                    cur.execute(f"ALTER TABLE einkaufsliste ADD COLUMN {spalte} {typ}")
                    if spalte == "liste_id":
                        cur.execute("UPDATE einkaufsliste SET liste_id = (SELECT id FROM einkaufs_liste LIMIT 1)")
                    if spalte == "produkt_id":
                        einkauf_produkte_verknuepfen(cur)
                    conn.commit()

        # einstellungen
        if not tabelle_existiert("einstellungen"):
            cur.execute("""CREATE TABLE einstellungen (
                id INTEGER PRIMARY KEY,
                sprache VARCHAR(5) DEFAULT 'de',
                waehrung VARCHAR(5) DEFAULT 'EUR',
                theme VARCHAR(20) DEFAULT 'light',
                farbe VARCHAR(20) DEFAULT 'blau'
            )""")
            cur.execute("INSERT INTO einstellungen (sprache, waehrung, theme, farbe) VALUES ('de','EUR','light','blau')")
            conn.commit()

        for spalte, typ in [
            ("theme", "VARCHAR(20) DEFAULT 'light'"),
            ("farbe", "VARCHAR(20) DEFAULT 'blau'"),
            ("kalender_entity", "VARCHAR(100) DEFAULT ''"),
            ("timer_notify", "VARCHAR(100) DEFAULT ''"),
            ("timer_text", "VARCHAR(200) DEFAULT ''"),
            ("mindest_auto_liste", "BOOLEAN DEFAULT 0"),
            ("scan_liste_id", "INTEGER"),
            ("ha_todo_einbuchen", "BOOLEAN DEFAULT 0"),
            ("scan_modus_hand", "VARCHAR(10) DEFAULT ''"),
            ("scan_modus_kamera", "VARCHAR(10) DEFAULT ''"),
            ("ki_task_entity", "VARCHAR(100) DEFAULT ''"),
        ]:
            if tabelle_existiert("einstellungen") and not spalte_existiert("einstellungen", spalte):
                cur.execute(f"ALTER TABLE einstellungen ADD COLUMN {spalte} {typ}")
                conn.commit()

        if tabelle_existiert("scan_quelle") and not spalte_existiert("scan_quelle", "esphome"):
            cur.execute("ALTER TABLE scan_quelle ADD COLUMN esphome BOOLEAN DEFAULT 0")
            conn.commit()

        # Abgleich mit To-do-Listen in HA: je Einkaufsliste eine To-do-Liste, Zuordnungen kennen ihre Liste
        if not spalte_existiert("einkaufs_liste", "ha_todo_entity"):
            cur.execute("ALTER TABLE einkaufs_liste ADD COLUMN ha_todo_entity VARCHAR(100) DEFAULT ''")
            conn.commit()
        if tabelle_existiert("ha_todo_zuordnung") and not spalte_existiert("ha_todo_zuordnung", "entity_id"):
            cur.execute("ALTER TABLE ha_todo_zuordnung ADD COLUMN entity_id VARCHAR(100) DEFAULT ''")
            conn.commit()
        # Teststand von PR #14 (nie veröffentlicht): EINE abgeglichene Liste in den Einstellungen
        # (ha_todo_entity + ha_todo_liste_id, sonst die Ziel-Liste für Scans, sonst die älteste) → an die Liste
        if spalte_existiert("einstellungen", "ha_todo_entity"):
            cur.execute("SELECT ha_todo_entity, ha_todo_liste_id, scan_liste_id FROM einstellungen "
                        "WHERE ha_todo_entity IS NOT NULL AND ha_todo_entity != '' LIMIT 1")
            alt = cur.fetchone()
            if alt:
                ent, ziel, kandidat = alt[0], None, alt[1] or alt[2]   # wie standard_einkaufsliste()
                if kandidat:
                    cur.execute("SELECT id FROM einkaufs_liste WHERE id = ?", (kandidat,))
                    gefunden = cur.fetchone()
                    ziel = gefunden[0] if gefunden else None
                if ziel is None:
                    cur.execute("SELECT id FROM einkaufs_liste ORDER BY erstellt, id LIMIT 1")
                    gefunden = cur.fetchone()
                    ziel = gefunden[0] if gefunden else None
                cur.execute("SELECT COUNT(*) FROM einkaufs_liste WHERE ha_todo_entity = ?", (ent,))
                if ziel is not None and cur.fetchone()[0] == 0:
                    cur.execute("UPDATE einkaufs_liste SET ha_todo_entity = ? WHERE id = ?", (ent, ziel))
                    cur.execute("UPDATE ha_todo_zuordnung SET entity_id = ? "
                                "WHERE entity_id IS NULL OR entity_id = ''", (ent,))
                cur.execute("UPDATE einstellungen SET ha_todo_entity = ''")
                conn.commit()

        # produkt neue Spalten
        if tabelle_existiert("produkt") and not spalte_existiert("produkt", "angebrochen"):
            cur.execute("ALTER TABLE produkt ADD COLUMN angebrochen BOOLEAN DEFAULT 0")
            conn.commit()
        if tabelle_existiert("produkt") and not spalte_existiert("produkt", "gebinde"):
            cur.execute("ALTER TABLE produkt ADD COLUMN gebinde INTEGER DEFAULT 0")
            conn.commit()
        if tabelle_existiert("produkt") and not spalte_existiert("produkt", "angebrochen_prozent"):
            cur.execute("ALTER TABLE produkt ADD COLUMN angebrochen_prozent INTEGER DEFAULT 100")
            conn.commit()
        for spalte, typ in [
            ("notiz", "TEXT DEFAULT ''"),
            ("bild", "VARCHAR(200) DEFAULT ''"),
            ("barcode", "VARCHAR(50) DEFAULT ''"),
            ("kcal", "FLOAT"),
            ("eiweiss", "FLOAT"),
            ("fett", "FLOAT"),
            ("kohlenhydrate", "FLOAT"),
            ("eingefroren", "BOOLEAN DEFAULT 0"),
            ("einfrierdatum", "DATE"),
            ("herkunft", "VARCHAR(30) DEFAULT ''"),
            ("behaelter", "VARCHAR(60) DEFAULT ''"),
            ("markierung", "VARCHAR(30) DEFAULT ''"),
            ("eingekocht", "BOOLEAN DEFAULT 0"),
            ("einkochdatum", "DATE"),
            ("inhalt", "FLOAT"),
            ("inhalt_einheit", "VARCHAR(10) DEFAULT ''"),
            ("preis", "FLOAT"),
            ("liste_id", "INTEGER"),
        ]:
            if tabelle_existiert("produkt") and not spalte_existiert("produkt", spalte):
                cur.execute(f"ALTER TABLE produkt ADD COLUMN {spalte} {typ}")
                conn.commit()

        # Bisher ein Barcode je Produkt → Liste der Barcodes. Läuft bei jedem Start und ergänzt nur Fehlendes
        # (auch einen Barcode, den zwischendurch eine ältere Version der App eingetragen hat).
        cur.execute("""INSERT INTO produkt_barcode (produkt_id, code, bezeichnung)
                       SELECT p.id, p.barcode, '' FROM produkt p
                       WHERE p.barcode IS NOT NULL AND p.barcode != '' AND NOT EXISTS
                             (SELECT 1 FROM produkt_barcode b WHERE b.produkt_id = p.id AND b.code = p.barcode)""")
        cur.execute("DELETE FROM produkt_barcode WHERE produkt_id NOT IN (SELECT id FROM produkt)")
        conn.commit()

        # stammdaten: Frost-Flag für Lagerorte
        if tabelle_existiert("stammdaten") and not spalte_existiert("stammdaten", "ist_frost"):
            cur.execute("ALTER TABLE stammdaten ADD COLUMN ist_frost BOOLEAN DEFAULT 0")
            conn.commit()

        # rezept neue Spalten
        if tabelle_existiert("rezept") and not spalte_existiert("rezept", "quell_url"):
            cur.execute("ALTER TABLE rezept ADD COLUMN quell_url VARCHAR(500) DEFAULT ''")
            conn.commit()
        for _rz_spalte in ("vorbereitungszeit", "kochzeit", "gesamtzeit"):
            if tabelle_existiert("rezept") and not spalte_existiert("rezept", _rz_spalte):
                cur.execute(f"ALTER TABLE rezept ADD COLUMN {_rz_spalte} INTEGER")
                conn.commit()
        for _rz_spalte, _rz_typ in (("zuletzt_gekocht", "DATE"), ("koch_zaehler", "INTEGER DEFAULT 0"),
                                    ("anlaesse", "TEXT DEFAULT ''"), ("bild", "VARCHAR(200) DEFAULT ''")):
            if tabelle_existiert("rezept") and not spalte_existiert("rezept", _rz_spalte):
                cur.execute(f"ALTER TABLE rezept ADD COLUMN {_rz_spalte} {_rz_typ}")
                conn.commit()

        # essensplan
        if not tabelle_existiert("essensplan"):
            cur.execute("""CREATE TABLE essensplan (
                id INTEGER PRIMARY KEY,
                datum DATE NOT NULL,
                mahlzeit VARCHAR(20) NOT NULL,
                rezept_id INTEGER,
                freitext VARCHAR(200) DEFAULT '',
                erstellt DATETIME DEFAULT CURRENT_TIMESTAMP,
                cal_synced_at DATETIME,
                UNIQUE(datum, mahlzeit)
            )""")
            conn.commit()
        if tabelle_existiert("essensplan") and not spalte_existiert("essensplan", "cal_synced_at"):
            cur.execute("ALTER TABLE essensplan ADD COLUMN cal_synced_at DATETIME")
            conn.commit()
        if tabelle_existiert("essensplan") and not spalte_existiert("essensplan", "personen"):
            cur.execute("ALTER TABLE essensplan ADD COLUMN personen INTEGER")
            conn.commit()

        # stammdaten (Lagerorte / Kategorien / Einheiten) – Tabelle legt db.create_all() an,
        # hier nur befüllen, wenn noch leer (Erstmigration)
        def _stammdaten_leer():
            if not tabelle_existiert("stammdaten"):
                return False
            return cur.execute("SELECT COUNT(*) FROM stammdaten").fetchone()[0] == 0
        if _stammdaten_leer():
            def _add(typ, werte):
                for w in werte:
                    w = (w or "").strip()
                    if w:
                        cur.execute("INSERT OR IGNORE INTO stammdaten (typ, name) VALUES (?,?)", (typ, w))

            # Werte aus vorhandenen Produkten übernehmen
            if tabelle_existiert("produkt"):
                _add("lagerort",  [r[0] for r in cur.execute("SELECT DISTINCT lagerort FROM produkt").fetchall()])
                _add("kategorie", [r[0] for r in cur.execute("SELECT DISTINCT kategorie FROM produkt").fetchall()])
                _add("einheit",   [r[0] for r in cur.execute("SELECT DISTINCT einheit FROM produkt").fetchall()])
            # Standard-Vorgaben ergänzen
            _add("kategorie", ['Obst & Gemüse','Milchprodukte','Fleisch & Fisch','Backwaren',
                               'Tiefkühl','Getränke','Konserven','Gewürze','Süßes','Haushalt','Sonstiges'])
            _add("einheit",   ['Stück','g','kg','ml','l','Packung','Dose','Flasche','Tüte'])
            conn.commit()

        conn.close()

def _sauber_beenden(signum, frame):
    """SIGTERM sauber abfangen → Exit-Code 0 (sonst meldet der Supervisor 143)."""
    print("SIGTERM empfangen – Vorratsverwaltung beendet sauber.", flush=True)
    os._exit(0)

if __name__ == "__main__":
    print(">>> Vorratsverwaltung START – Build v1.5.8 (SIGTERM-Handler + threaded aktiv) <<<", flush=True)
    # Als PID 1 im Container: SIGTERM/SIGINT abfangen für sauberen Stop/Neustart
    signal.signal(signal.SIGTERM, _sauber_beenden)
    signal.signal(signal.SIGINT, _sauber_beenden)

    db_migrieren()
    with app.app_context():
        db.engine.dispose()
    ha_sensoren_aktualisieren()
    ha_websocket_starten()  # Scan-Event und Änderungen der To-do-Liste – eine Verbindung
    ha_todo_starten()
    # threaded=True: mehrere Anfragen gleichzeitig – sonst blockiert ein langsamer
    # Request (z.B. HA-Kalender-Aufruf) das ganze Add-on → 503 bei anderen Seiten
    app.run(host="0.0.0.0", port=5000, debug=False, threaded=True)
