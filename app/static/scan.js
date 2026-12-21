/* Barcode-Scanner für alle Seiten – das HTML dazu liegt in templates/_scanner.html (einmal je Seite einbinden).

   var scanner = barcodeScanner(beiCode, beiEintippen, optionen);
     beiCode(code)     erkannter Barcode (6–14 Ziffern), Kamera und Scanner sind dann schon geschlossen
     beiEintippen()    „EAN eintippen“ im Scanner der Home-Assistant-App gewählt
     optionen.dauer    true = Live-Kamera bleibt nach einem Treffer offen und meldet jeden weiteren Code
                       (Scan-Station). Derselbe Code zählt erst wieder, wenn er 2 s nicht im Bild war –
                       eine liegen gelassene Packung bucht also nicht immer wieder. Scanner der HA-App
                       und Foto bleiben bei einem Code je starten().
   scanner.starten()   direkt im Klick aufrufen (Kamera-/Foto-Dialog braucht eine Nutzeraktion)
   scanner.status(text, fehler)
   scanner.nurFoto     true = hier gibt es keine Live-Kamera, starten() öffnet die Foto-Aufnahme

   Reihenfolge: Scanner der HA-App, Live-Kamera (BarcodeDetector, sonst ZXing), Foto. */
function barcodeScanner(beiCode, beiEintippen, optionen) {
  var $ = function (id) { return document.getElementById(id); };
  // Lokal mitgeliefert: im Ingress-iframe liefe ein fremdes Skript mit Zugriff auf die HA-Sitzung
  var ZXING_URL = $('scan-video-wrap').getAttribute('data-zxing');
  var stream = null, laeuft = false, zxingReader = null, zuletzt = '';
  var kameraLauf = 0, detectorDefekt = false;   // veraltete async-Ergebnisse erkennen
  var dauer = !!(optionen && optionen.dauer), gesehen = {};   // Dauerscan: Code → zuletzt im Bild (ms)

  // Dauerscan: Codes eines Kamerabilds melden – jeden erst wieder, nachdem er 2 s nicht im Bild war
  function dauerBild(codes) {
    var jetzt = Date.now();
    codes.forEach(function (c) {
      var neu = !(c in gesehen) || jetzt - gesehen[c] > 2000;
      gesehen[c] = jetzt;
      if (neu) beiCode(c);
    });
  }

  function status(text, fehler) {
    var s = $('scan-status');
    s.textContent = text || '';
    s.style.color = fehler ? 'var(--danger, #c0392b)' : 'var(--muted)';
  }

  // ── Kamera ──
  function stoppen() {
    kameraLauf++;
    laeuft = false;
    gesehen = {};
    if (stream) { stream.getTracks().forEach(function (t) { t.stop(); }); stream = null; }
    if (zxingReader) { try { zxingReader.reset(); } catch (e) {} zxingReader = null; }
    $('scan-video-wrap').style.display = 'none';
  }

  function gefunden(code) {
    if (code === zuletzt) return;       // gleiche Erkennung nicht mehrfach
    zuletzt = code;
    stoppen();
    status('');
    beiCode(code);
  }

  // ── Nativer Scanner der Companion-App ──
  // Läuft über den "External Bus" des HA-Frontends (Ingress-iframe = gleiche Origin) und braucht
  // kein HTTPS. Interne HA-Schnittstelle: fehlt sie, greifen Live-Kamera und Foto-Scan.
  var EAN_FORMATE = ['ean_13', 'ean_8', 'upc_a', 'upc_e'];
  var IST_EAN = /^\d{6,14}$/;
  var nativeBeenden = null;

  function nativeApp() {
    try {
      var t = window.top;
      var el = t.document.querySelector('home-assistant');
      var ext = el && el.hass && el.hass.auth && el.hass.auth.external;
      if (ext && ext.config && ext.config.hasBarCodeScanner && typeof t.externalBus === 'function') {
        return { top: t, ext: ext };
      }
    } catch (e) {}
    return null;
  }

  function nativeScannen(app) {
    if (nativeBeenden) nativeBeenden(true);
    var t = app.top, ext = app.ext, original = t.externalBus, weiche;

    function beenden(scannerSchliessen) {
      if (t.externalBus === weiche) t.externalBus = original;
      nativeBeenden = null;
      if (scannerSchliessen) {
        try { ext.fireMessage({ type: 'bar_code/close' }); } catch (e) {}
      }
    }

    // Nur Scanner-Antworten abfangen, alles andere normal ans HA-Frontend weitergeben
    weiche = function (msg) {
      var cmd = msg && msg.type === 'command' ? msg.command : '';
      if (cmd !== 'bar_code/scan_result' && cmd !== 'bar_code/aborted') return original(msg);
      ext.fireMessage({ id: msg.id, type: 'result', success: true, result: null });
      if (cmd === 'bar_code/aborted') {
        beenden(false);
        if (msg.payload && msg.payload.reason === 'alternative_options' && beiEintippen) beiEintippen();
        status('');
        return;
      }
      var wert = String((msg.payload && msg.payload.rawValue) || '');
      if (EAN_FORMATE.indexOf(msg.payload && msg.payload.format) < 0 || !IST_EAN.test(wert)) {
        // Scanner bleibt offen, z. B. wenn versehentlich ein QR-Code erfasst wurde
        ext.fireMessage({ type: 'bar_code/notify', payload: { message: 'Das ist kein Produkt-Barcode (EAN).' } });
        return;
      }
      beenden(true);
      zuletzt = '';
      gefunden(wert);
    };

    t.externalBus = weiche;
    nativeBeenden = beenden;
    try {
      ext.fireMessage({ type: 'bar_code/scan', payload: {
        title: 'Barcode scannen',
        description: 'Barcode des Produkts in den Rahmen halten',
        alternative_option_label: 'EAN eintippen'
      } });
      status('Scanner der App ist geöffnet …');
      return true;
    } catch (e) {
      beenden(false);
      return false;
    }
  }

  async function starten() {
    var app = nativeApp();
    if (app && nativeScannen(app)) return;
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia || !window.isSecureContext) {
      // Ohne HTTPS gibt es keine Live-Kamera: stattdessen Foto aufnehmen (direkt im Klick auslösen)
      $('scan-foto').click();
      return;
    }
    stoppen();                  // auch einen noch laufenden Start beenden
    var lauf = kameraLauf;
    zuletzt = '';
    $('scan-video-wrap').style.display = '';
    status('Kamera wird gestartet …');
    try {
      if ('BarcodeDetector' in window && !detectorDefekt) {
        var det = new BarcodeDetector({ formats: EAN_FORMATE });
        var neu = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' } });
        if (lauf !== kameraLauf) { neu.getTracks().forEach(function (t) { t.stop(); }); return; }
        stream = neu;
        var v = $('scan-video');
        v.srcObject = stream;
        await v.play();
        if (lauf !== kameraLauf) return;
        laeuft = true;
        status('Barcode in den Bildausschnitt halten …');
        (async function schleife() {
          var fehler = 0;
          while (laeuft && lauf === kameraLauf) {
            try {
              var res = await det.detect(v);
              fehler = 0;
              if (lauf === kameraLauf && dauer) {
                dauerBild(res.map(function (r) { return String(r.rawValue); })
                             .filter(function (c) { return IST_EAN.test(c); }));
              } else if (lauf === kameraLauf && res.length) { gefunden(res[0].rawValue); return; }
            } catch (e) {
              // Erkennungsdienst fehlt auf manchen Geräten: auf ZXing wechseln
              if (++fehler >= 10 && lauf === kameraLauf) { detectorDefekt = true; starten(); return; }
            }
            await new Promise(function (r) { setTimeout(r, 200); });
          }
        })();
      } else {
        // Fallback (z. B. iOS/Firefox): ZXing erst bei Bedarf nachladen
        await zxingLaden();
        if (lauf !== kameraLauf) return;
        var reader = new ZXing.BrowserMultiFormatReader();
        zxingReader = reader;
        laeuft = true;
        await reader.decodeFromVideoDevice(null, 'scan-video', function (res) {
          // ZXing liest auch QR-Codes u. Ä. – weiter suchen, bis ein Produkt-Barcode im Bild ist
          if (!laeuft || lauf !== kameraLauf) return;
          var c = res ? res.getText() : '';
          if (dauer) dauerBild(IST_EAN.test(c) ? [c] : []);
          else if (IST_EAN.test(c)) gefunden(c);
        });
        if (lauf !== kameraLauf) { try { reader.reset(); } catch (e) {} return; }
        status('Barcode in den Bildausschnitt halten …');
      }
    } catch (e) {
      if (lauf !== kameraLauf) return;
      stoppen();
      $('scan-foto-btn').style.display = '';
      status('Live-Kamera nicht möglich (' + (e && e.message ? e.message : e) + '). Bitte „Foto aufnehmen“ nutzen.', true);
    }
  }

  function zxingLaden() {
    if (window.ZXing) return Promise.resolve();
    return new Promise(function (ok, fail) {
      var s = document.createElement('script');
      s.src = ZXING_URL; s.onload = ok;
      s.onerror = function () { fail(new Error('Scanner-Bibliothek nicht ladbar')); };
      document.head.appendChild(s);
    });
  }

  // ── Foto-Scan ──
  async function fotoLesen(datei) {
    status('Foto wird gelesen …');
    var url = URL.createObjectURL(datei);
    try {
      await zxingLaden();
      var bild = new Image();
      await new Promise(function (ok, fail) { bild.onload = ok; bild.onerror = function () { fail(new Error('Die Datei ist kein lesbares Bild.')); }; bild.src = url; });
      var hints = new Map();
      hints.set(ZXing.DecodeHintType.POSSIBLE_FORMATS, [ZXing.BarcodeFormat.EAN_13, ZXing.BarcodeFormat.EAN_8,
                                                        ZXing.BarcodeFormat.UPC_A, ZXing.BarcodeFormat.UPC_E]);
      hints.set(ZXing.DecodeHintType.TRY_HARDER, true);
      var reader = new ZXing.BrowserMultiFormatReader(hints);
      // Handyfotos sind groß: mehrere Stufen probieren, kleinere lesen sich oft besser und schneller
      var groesste = Math.max(bild.naturalWidth, bild.naturalHeight);
      var stufen = [1600, 1000, 2400].filter(function (s) { return s <= groesste; });
      if (!stufen.length) stufen = [groesste];
      for (var i = 0; i < stufen.length; i++) {
        var f = stufen[i] / groesste;
        var c = document.createElement('canvas');
        c.width = Math.round(bild.naturalWidth * f); c.height = Math.round(bild.naturalHeight * f);
        c.getContext('2d').drawImage(bild, 0, 0, c.width, c.height);
        try {
          var res = await reader.decodeFromImageUrl(c.toDataURL('image/jpeg', 0.92));
          zuletzt = '';
          gefunden(res.getText());
          return;
        } catch (e) {
          if (!(e instanceof ZXing.NotFoundException) && !(e && e.name === 'NotFoundException')) throw e;
        }
      }
      status('Kein Barcode erkannt. Bitte näher und scharf fotografieren, Barcode möglichst bildfüllend.', true);
    } catch (e) {
      status('Foto konnte nicht gelesen werden: ' + (e && e.message ? e.message : e), true);
    } finally {
      URL.revokeObjectURL(url);
    }
  }

  $('scan-foto').addEventListener('change', function () {
    var datei = this.files && this.files[0];
    this.value = '';        // gleiches Foto/nächster Scan löst wieder "change" aus
    if (datei) fotoLesen(datei);
  });
  $('scan-stop').onclick = function () { stoppen(); status(''); };
  window.addEventListener('pagehide', function () {
    stoppen();
    if (nativeBeenden) nativeBeenden(true);
  });

  return { starten: starten, status: status, nurFoto: !window.isSecureContext && !nativeApp() };
}
