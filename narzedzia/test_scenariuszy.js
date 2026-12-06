// Test scenariuszy SmartTour (wariant A) bez Node-RED i bez Dockera.
// Wczytuje flows.json, uruchamia kod blokow function i laczy je prostym brokerem MQTT w pamieci
// (te same tematy co w Mosquitto). Dla obu profili uklada plan i odpala 8 scenariuszy z Symulatora.
// Uzycie:  node Lab6/narzedzia/test_scenariuszy.js Lab3/smarttour-lite/flows.json
// Przyda sie tez w Czesci 2: ten sam zestaw scenariuszy do porownania wariantu A z B.
const fs = require('fs');
const flows = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const byId = {}; flows.forEach(n => byId[n.id] = n);
const tabs = {}; flows.filter(n => n.type === 'tab').forEach(t => tabs[t.id] = t);

function match(filter, topic) {
  const f = filter.split('/'), t = topic.split('/');
  for (let i = 0; i < f.length; i++) {
    if (f[i] === '#') return true;
    if (t[i] === undefined) return false;
    if (f[i] !== '+' && f[i] !== t[i]) return false;
  }
  return f.length === t.length;
}

const ctxs = {};
const subs = []; // {filter, fnId}
flows.filter(n => n.type === 'mqtt in' && !(tabs[n.z] && tabs[n.z].disabled) && tabs[n.z] && !['Podgląd', 'Użytkownik', 'Panel (UI)'].includes(tabs[n.z].label))
  .forEach(n => (n.wires[0] || []).forEach(w => { if (byId[w] && byId[w].type === 'function') subs.push({ filter: n.topic, fn: w }); }));

const queue = []; let log = [];
function publish(m) { queue.push({ topic: m.topic, payload: JSON.parse(JSON.stringify(m.payload)), retain: false }); }
function runFn(id, msg) {
  const n = byId[id];
  ctxs[id] = ctxs[id] || {};
  const c = ctxs[id];
  const context = { get: k => c[k], set: (k, v) => { c[k] = v; } };
  const node = { send: out => emit(out), status: s => { node._s = s; lastStatus[n.name] = s.text; }, warn: console.warn, error: console.error };
  const f = new Function('msg', 'node', 'context', n.func);
  emit(f(msg, node, context));
}
function emit(out) {
  if (out == null) return;
  if (Array.isArray(out)) { out.forEach(o => { if (Array.isArray(o)) o.forEach(x => x && publish(x)); else if (o) publish(o); }); }
  else publish(out);
}
const lastStatus = {};
function drain() {
  let count = 0;
  while (queue.length) {
    const m = queue.shift(); count++;
    log.push(m);
    subs.filter(s => match(s.filter, m.topic)).forEach(s => runFn(s.fn, { topic: m.topic, payload: JSON.parse(JSON.stringify(m.payload)), retain: m.retain }));
  }
  return count;
}
const fnByName = name => flows.find(n => n.type === 'function' && n.name === name).id;
function user(profile) { runFn(fnByName('prośba o plan'), { payload: profile }); return drain(); }
function sim(s) { runFn(fnByName('scenariusz'), { payload: s }); return drain(); }
function lastPlan() { const p = log.filter(m => m.topic === 'smarttour/user/u1/plan').pop(); return p && p.payload.payload.items.map(x => x.start + '-' + x.end + ' ' + x.name + (x.indoor ? '' : ' (plener)')); }
function lastNotify() { const p = log.filter(m => m.topic === 'smarttour/user/u1/notify').pop(); return p && p.payload.payload.text; }

const scen = ['deszcz', 'upal', 'smog', 'wiatr', 'plaza', 'tlok', 'zamkniecie', 'festiwal'];
for (const prof of ['rodzina', 'para']) {
  sim('reset'); log = [];
  const n = user(prof);
  console.log(`\n##### PROFIL ${prof}: plan bazowy (${n} wiadomosci MQTT)`);
  console.log(lastPlan().join('\n'));
  for (const s of scen) {
    sim('reset'); user(prof); log = [];
    const k = sim(s);
    console.log(`\n--- ${prof} / ${s}  (${k} wiadomosci) | Monitor: ${lastStatus['agent monitorujący']}`);
    const pl = log.some(m => m.topic === 'smarttour/user/u1/plan');
    if (pl) { console.log(lastPlan().join('\n')); console.log('NOTIFY: ' + lastNotify()); } else console.log('(brak zmiany planu)');
  }
}
