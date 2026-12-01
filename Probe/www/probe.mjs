const KEY = 'clearnotes-probe';
const attempt = async fn => { try { return await fn(); } catch { return false; } };
const done = req => new Promise((ok, no) => { req.onsuccess = () => ok(req.result); req.onerror = () => no(req.error); });
async function store(mode, use) {
  const open = indexedDB.open(KEY, 1);
  open.onupgradeneeded = () => open.result.createObjectStore('m');
  const db = await done(open), tx = db.transaction('m', mode);
  const finished = new Promise((ok, no) => { tx.oncomplete = ok; tx.onabort = () => no(tx.error); });
  const value = await done(use(tx.objectStore('m')));
  await finished; db.close();
  return value;
}
async function read(fn) { try { return (await fn()) ?? null; } catch (e) { return 'error:' + e.name; } }
async function subtle() {
  const key = await crypto.subtle.generateKey({ name: 'AES-GCM', length: 256 }, false, ['encrypt', 'decrypt']);
  const iv = crypto.getRandomValues(new Uint8Array(12)), text = new TextEncoder().encode('clearnotes');
  const plain = await crypto.subtle.decrypt({ name: 'AES-GCM', iv }, key, await crypto.subtle.encrypt({ name: 'AES-GCM', iv }, key, text));
  return new TextDecoder().decode(plain) === 'clearnotes';
}
// Only the CSP event proves the block; a failed fetch alone could also be CORS or a missing connection.
async function cspBlocksNetwork() {
  const seen = new Promise(ok => {
    document.addEventListener('securitypolicyviolation', e => { if (e.effectiveDirective === 'connect-src') ok(true); });
    setTimeout(() => ok(false), 2000);
  });
  await fetch('https://probe.invalid/').catch(() => {});
  return seen;
}
const checks = {
  secureContext: window.isSecureContext === true,
  subtle: await attempt(subtle),
  module: await attempt(async () => (await import('./module.mjs')).answer === 42),
  font: await attempt(async () => (await document.fonts.load('16px ProbeInter')).length === 1),
  inlineBlocked: window.inlineRan !== true,
  networkBlocked: await cspBlocksNetwork(),
  persisted: await attempt(async () => (await navigator.storage?.persist?.()) === true)
};
const idb = await read(() => store('readonly', s => s.get(KEY)));
const local = await read(() => localStorage.getItem(KEY));
const report = await window.webkit.messageHandlers.probe.postMessage({ idb, localStorage: local, checks });
if (report.starts === 1 && report.markers.idb === 'missing') {
  await store('readwrite', s => s.put(report.id, KEY));
  localStorage.setItem(KEY, report.id);
}
const LABEL = { first: 'Erster Start: Prüfwerte angelegt', kept: 'ALLES VORHANDEN', lost: 'ES FEHLT ETWAS' };
document.getElementById('verdict').textContent = LABEL[report.verdict];
const rows = document.getElementById('rows');
const row = (k, v) => { const dt = document.createElement('dt'), dd = document.createElement('dd'); dt.textContent = k; dd.textContent = v; rows.append(dt, dd); };
row('Version', `${report.version} (${report.build})`); row('System', report.system); row('Starts', report.starts);
const firstRun = report.starts === 1;
for (const [k, v] of Object.entries(report.markers)) row(k, v === 'missing' ? (firstRun ? 'neu angelegt' : 'FEHLT') : v === report.id ? 'vorhanden' : v);
for (const [k, v] of Object.entries(report.checks)) row(k, v ? 'ja' : 'nein');
document.getElementById('history').textContent = report.history.join('\n');
