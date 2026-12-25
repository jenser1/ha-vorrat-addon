/* „Vorhandenem Produkt zuordnen“ – gemeinsam für Scan in der Übersicht, „Neues Produkt“ und Einkaufsliste.

   produktAuswahl(box, opt)   Suchfeld + passende Produkte als Knöpfe in box (ein Knopf je Produkt)
     opt.url        url_for('api_produkte_auswahl') – Liste kommt vom Server (Ingress-Präfix!)
     opt.titel      Frage über dem Suchfeld
     opt.vorschlag  vorbelegter Suchbegriff (z. B. Name des Listeneintrags oder aus Open Food Facts)
     opt.onWahl(p)  gewähltes Produkt {id, name, einheit, lagerort, menge_text, barcode}
     opt.extra      weitere Knöpfe darunter: [{text, klasse, onclick}]

   barcodeZuordnen(url, produktId, melden) → Promise: Antwort des Servers. Der Barcode kommt zu den
     vorhandenen des Produkts dazu */

function _zuordnenNorm(t) {
  return String(t || '').normalize('NFC').toLowerCase().replace(/ß/g, 'ss').replace(/\s+/g, ' ').trim();
}

// Wie gut passt ein Produktname zum Suchbegriff? 0 = gar nicht
function _zuordnenPunkte(name, q) {
  if (!q) return 1;
  var n = _zuordnenNorm(name);
  if (n === q) return 5;
  if (n.indexOf(q) === 0) return 4;
  if (n.indexOf(q) > -1) return 3;
  // Langer Vorschlag aus Open Food Facts („Weizenmehl Type 405“) enthält den kurzen Produktnamen („Mehl“)
  if (n.length > 2 && q.indexOf(n) > -1) return 2;
  var woerter = q.split(' ').filter(function (w) { return w.length > 2; });
  if (woerter.length && woerter.every(function (w) { return n.indexOf(w) > -1; })) return 1.5;
  if (woerter.some(function (w) { return n.indexOf(w) > -1 || (n.length > 2 && w.indexOf(n) > -1); })) return 1;
  return 0;
}

function produktAuswahl(box, opt) {
  var MAX = 12;
  box.textContent = '';
  box.style.display = '';
  if (opt.titel) {
    var titel = document.createElement('div');
    titel.textContent = opt.titel;
    titel.style.cssText = 'font-size:0.85rem; font-weight:600;';
    box.appendChild(titel);
  }
  var feld = document.createElement('input');
  feld.type = 'search'; feld.autocomplete = 'off'; feld.placeholder = 'Produkt suchen …';
  feld.value = opt.vorschlag || '';
  feld.setAttribute('aria-label', 'Produkt suchen');
  feld.style.cssText = 'width:100%; margin:6px 0;';
  var liste = document.createElement('div');
  liste.style.cssText = 'display:flex; gap:6px; flex-wrap:wrap; align-items:center; font-size:0.85rem; color:var(--muted);';
  liste.textContent = 'Lade Produkte …';
  var fuss = document.createElement('div');
  fuss.style.cssText = 'display:flex; gap:6px; flex-wrap:wrap; margin-top:8px;';
  (opt.extra || []).forEach(function (x) {
    var k = document.createElement('button');
    k.type = 'button'; k.className = 'btn btn-sm ' + (x.klasse || 'btn-ghost'); k.textContent = x.text;
    k.onclick = x.onclick;
    fuss.appendChild(k);
  });
  box.appendChild(feld); box.appendChild(liste);
  if (fuss.children.length) box.appendChild(fuss);

  var produkte = null;
  function zeigen() {
    if (!produkte) return;
    liste.textContent = '';
    var q = _zuordnenNorm(feld.value);
    var treffer = produkte.map(function (p) { return { p: p, punkte: _zuordnenPunkte(p.name, q) }; })
      .filter(function (t) { return t.punkte > 0; });
    treffer.sort(function (a, b) {
      return (b.punkte - a.punkte) || _zuordnenNorm(a.p.name).localeCompare(_zuordnenNorm(b.p.name), 'de');
    });
    if (!produkte.length) { liste.textContent = 'Noch keine Produkte im Vorrat.'; return; }
    if (!treffer.length) {
      // Nichts passt zum Namen (z. B. „Brot“) – dann eben alle zur Auswahl
      var hinweis = document.createElement('div');
      hinweis.style.cssText = 'width:100%;';
      hinweis.textContent = 'Kein Produkt passt zu „' + feld.value.trim() + '“ – alle Produkte:';
      liste.appendChild(hinweis);
      treffer = produkte.map(function (p) { return { p: p, punkte: 1 }; });
    }
    treffer.slice(0, MAX).forEach(function (t) {
      var p = t.p;
      var k = document.createElement('button');
      k.type = 'button'; k.className = 'btn btn-ghost btn-sm';
      k.textContent = p.name + ' · ' + p.menge_text + ' ' + p.einheit + (p.lagerort ? ' · 📍 ' + p.lagerort : '');
      k.onclick = function () { opt.onWahl(p, k); };
      liste.appendChild(k);
    });
    if (treffer.length > MAX) {
      var mehr = document.createElement('span');
      mehr.textContent = '… und ' + (treffer.length - MAX) + ' weitere – Suchbegriff eingeben';
      liste.appendChild(mehr);
    }
  }
  feld.addEventListener('input', zeigen);
  // Enter wählt den ersten Treffer (und schickt kein umgebendes Formular ab)
  feld.addEventListener('keydown', function (e) {
    if (e.key !== 'Enter') return;
    e.preventDefault();
    var erster = liste.querySelector('button');
    if (erster) erster.click();
  });
  fetch(opt.url).then(function (r) {
    if (!r.ok) throw new Error(r.status);
    return r.json();
  }).then(function (d) {
    produkte = d.produkte || [];
    zeigen();
  }).catch(function () {
    liste.textContent = 'Produkte konnten nicht geladen werden – bitte die Seite neu laden.';
  });
  feld.focus();
  return feld;
}

async function barcodeZuordnen(url, produktId, melden) {
  var body = 'produkt_id=' + encodeURIComponent(produktId) + (melden ? '&melden=1' : '');
  var csrf = document.querySelector('meta[name="csrf-token"]');
  var r = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded', 'X-CSRF-Token': csrf ? csrf.content : '' },
    body: body });
  var d = await r.json().catch(function () {
    throw new Error(r.status === 400 ? 'Sitzung abgelaufen – bitte die Seite neu laden.' : 'Serverfehler (' + r.status + ').');
  });
  if (!r.ok) throw new Error(d.fehler || 'Fehler');
  return d;
}
