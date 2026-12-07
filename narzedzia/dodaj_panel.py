# Wstawia panel HTML (zakladka "Panel (UI)") i metryki planu do Lab6/smarttour-v1/flows.json.
# Uzycie (z glownego folderu projektu):  python Lab6/narzedzia/dodaj_panel.py
# Skrypt jest idempotentny: mozna go odpalac wiele razy (np. po zmianie panel.html).
# Zrodlem flows jest zawsze Lab3/smarttour-lite/flows.json (archiwum), wynik idzie do Lab6/smarttour-v1/.
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "Lab3" / "smarttour-lite" / "flows.json"
DST = ROOT / "Lab6" / "smarttour-v1" / "flows.json"
HTML = Path(__file__).with_name("panel.html").read_text(encoding="utf-8")

flows = json.loads(SRC.read_text(encoding="utf-8"))
by_id = {n["id"]: n for n in flows}

# ---------- 1. Uzytkownik + Profil + Pogoda + Koordynator: transport, custom weights, godziny, obiad, zegar ----------
user_fn = next(n for n in flows if n.get("name") == "prośba o plan")
user_fn["func"] = """// Prosba o plan dnia: string ('rodzina'/'para' z inject) albo obiekt { profile, weights, transport, from, to, want_lunch, now }.
const src = typeof msg.payload === 'string' ? { profile: msg.payload } : (msg.payload || {});
if (src.cmd === 'clock' && src.now) {
    msg.topic = 'smarttour/user/u1/clock';
    msg.payload = { from: 'user', to: 'coordinator', type: 'clock', payload: { now: src.now } };
    return msg;
}
msg.topic = 'smarttour/user/u1/request';
msg.payload = {
    from: 'user', to: 'coordinator', type: 'request',
    payload: {
        from: src.from || '10:00',
        to: src.to || '18:00',
        profile: src.profile || 'rodzina',
        weights: src.weights || null,
        transport: ['walk', 'bike', 'car'].includes(src.transport) ? src.transport : 'car',
        want_lunch: src.want_lunch !== false,
        lunch_hour: Number.isFinite(Number(src.lunch_hour)) ? Number(src.lunch_hour) : 13,
        now: src.now || src.from || '10:00'
    }
};
return msg;
"""

pog_fn = next(n for n in flows if n.get("name") == "agent pogody")
pf_pog = pog_fn["func"]
pf_pog = pf_pog.replace(
    "    const comfort = [];   // ocena warunków na zewnątrz dla każdej godziny, od 0 do 1\n"
    "    const beach = [];     // czy w danej godzinie jest pogoda na plażę",
    "    const comfort = [];\n"
    "    const beach = [];\n"
    "    const cold_beach = []; // kara dla plazy przy chlodzie (<=10C)"
)
pf_pog = pf_pog.replace(
    "if (f.temperature[h] >= 30 || f.pm10[h] >= 100 || f.wind[h] >= 50) c = Math.min(c, 0.1);",
    "if (f.temperature[h] >= 35) c = Math.min(c, 0.05);\n"
    "        else if (f.temperature[h] >= 30) c = Math.min(c, 0.25);\n"
    "        else if (f.temperature[h] <= -5) c = Math.min(c, 0.15);\n"
    "        else if (f.temperature[h] <= 4) c = Math.min(c, 0.50);\n"
    "        else if (f.temperature[h] <= 10) c = Math.min(c, 0.70);\n"
    "        if (f.pm10[h] >= 100 || f.wind[h] >= 50) c = Math.min(c, 0.1);\n"
    "        cold_beach.push(f.temperature[h] <= 4 ? 0.1 : (f.temperature[h] <= 10 ? 0.15 : 1));"
)
pf_pog = pf_pog.replace(
    "context.set('weather', { outdoor_comfort: comfort, beach: beach });",
    "context.set('weather', { outdoor_comfort: comfort, beach: beach, cold_beach: cold_beach });"
)
pf_pog = pf_pog.replace(
    "addAlert('beach', beach, Math.max(...f.temperature));",
    "addAlert('cold', f.temperature.map(v => v <= -5), Math.min(...f.temperature));\n"
    "    addAlert('beach', beach, Math.max(...f.temperature));"
)
pf_pog = pf_pog.replace(
    "const w = context.get('weather') || { outdoor_comfort: new Array(24).fill(1), beach: new Array(24).fill(false) };",
    "const w = context.get('weather') || { outdoor_comfort: new Array(24).fill(1), beach: new Array(24).fill(false), cold_beach: new Array(24).fill(1) };"
)
pog_fn["func"] = pf_pog

prof_fn = next(n for n in flows if n.get("name") == "agent profilu")
prof_fn["func"] = """// Dane: gotowe profile (rodzina, para) lub wlasne wagi z suwakow (0-1).
const PROFILES = {
    rodzina: { historia: 0.8, sztuka: 0.5, natura: 0.6, plaza: 0.5, gastronomia: 0.6, rozrywka: 0.4 },
    para:    { historia: 0.5, sztuka: 0.7, natura: 0.5, plaza: 0.8, gastronomia: 0.8, rozrywka: 0.9 }
};
const req = msg.payload.payload || {};
let name = PROFILES[req.profile] ? req.profile : 'rodzina';
let weights = PROFILES[name];
if (req.weights && typeof req.weights === 'object') {
    const clean = {};
    for (const k of Object.keys(PROFILES.rodzina)) {
        const v = Number(req.weights[k]);
        clean[k] = Number.isFinite(v) ? Math.max(0, Math.min(1, Math.round(v * 10) / 10)) : PROFILES.rodzina[k];
    }
    weights = clean;
    name = req.profile || 'własny';
}
node.status({ text: 'profil: ' + name });
return {
    topic: 'smarttour/agent/profile/res',
    payload: {
        from: 'profile', to: 'coordinator', type: 'response', correlation_id: msg.payload.correlation_id,
        payload: { profile: name, weights: weights }
    }
};
"""

koord = by_id["st_fn027"] if "st_fn027" in by_id else next(n for n in flows if n.get("name") == "koordynator")
f = koord["func"]
f = f.replace(
    "function start(window, profile, fixed, reason) {\n"
    "    const nr = (context.get('nr') || 0) + 1;   // kolejny numer planowania\n"
    "    context.set('nr', nr);\n"
    "    const id = 'run-' + nr;\n"
    "    runs[id] = { window: window, fixed: fixed, reason: reason, parts: {} };\n"
    "    ask('profile', { profile: profile }, id);",
    "function start(window, profile, fixed, reason, weights, transport, wantLunch, lunchHour) {\n"
    "    const nr = (context.get('nr') || 0) + 1;\n"
    "    context.set('nr', nr);\n"
    "    const id = 'run-' + nr;\n"
    "    runs[id] = { window: window, fixed: fixed, reason: reason, transport: transport || 'car', want_lunch: wantLunch !== false, lunch_hour: lunchHour || 13, parts: {}, t0: Date.now() };\n"
    "    ask('profile', { profile: profile, weights: weights || null }, id);"
)
f = f.replace(
    "if (msg.topic.endsWith('/request')) {\n"
    "    // prośba użytkownika: planujemy cały dzień\n"
    "    context.set('request', m.payload);\n"
    "    start({ from: m.payload.from, to: m.payload.to }, m.payload.profile, [], null);\n"
    "}",
    "if (msg.topic.endsWith('/clock')) {\n"
    "    context.set('now', m.payload.now);\n"
    "    node.status({ text: 'zegar: ' + m.payload.now });\n"
    "    return null;\n"
    "}\n"
    "else if (msg.topic.endsWith('/request')) {\n"
    "    context.set('request', m.payload);\n"
    "    context.set('now', m.payload.now || m.payload.from);\n"
    "    start({ from: m.payload.from, to: m.payload.to }, m.payload.profile, [], null, m.payload.weights, m.payload.transport, m.payload.want_lunch, m.payload.lunch_hour);\n"
    "}"
)
f = f.replace(
    "        const fixed = old.items.filter(x => toMin(x.end) <= toMin(r.from) && !r.affected.includes(x.id));\n"
    "        const from = fixed.length ? fixed[fixed.length - 1].end : request.from;\n"
    "        start({ from: from, to: request.to }, request.profile, fixed, r);",
    "        const nowMin = toMin(context.get('now') || request.from);\n"
    "        const cutMin = Math.max(toMin(r.from), nowMin);\n"
    "        const fixed = old.items.filter(x => toMin(x.end) <= cutMin && (toMin(x.end) <= nowMin || !r.affected.includes(x.id)));\n"
    "        const from = fixed.length ? fixed[fixed.length - 1].end : (nowMin > toMin(request.from) ? (context.get('now') || request.from) : request.from);\n"
    "        start({ from: from, to: request.to }, request.profile, fixed, r, request.weights, request.transport, request.want_lunch, request.lunch_hour);"
)
f = f.replace(
    "ask('crowd', { attractions: p.attractions.attractions }, id);",
    "ask('crowd', { attractions: p.attractions.attractions, transport: run.transport }, id);"
)
f = f.replace(
    "        ask('recommend', {\n"
    "            weights: p.profile.weights, outdoor_comfort: p.weather.outdoor_comfort, beach: p.weather.beach,\n"
    "            attractions: p.attractions.attractions, crowd: p.crowd.crowd\n"
    "        }, id);",
    "        ask('recommend', {\n"
    "            weights: p.profile.weights, outdoor_comfort: p.weather.outdoor_comfort, beach: p.weather.beach, cold_beach: p.weather.cold_beach,\n"
    "            attractions: p.attractions.attractions, crowd: p.crowd.crowd, crowdByHour: p.crowd.crowdByHour\n"
    "        }, id);"
)
f = f.replace(
    "ask('planner', {\n"
    "            ranking: p.recommend.ranking, attractions: p.attractions.attractions, travel: p.crowd.travel,\n"
    "            from: run.window.from, to: run.window.to, fixed: run.fixed\n"
    "        }, id);",
    "ask('planner', {\n"
    "            ranking: p.recommend.ranking, attractions: p.attractions.attractions, travel: p.crowd.travel,\n"
    "            dist_start: p.crowd.dist_start, transport: run.transport, want_lunch: run.want_lunch, lunch_hour: run.lunch_hour,\n"
    "            from: run.window.from, to: run.window.to, fixed: run.fixed\n"
    "        }, id);"
)
old_plan = "const plan = { profile: p.profile.profile, weights: p.profile.weights, items: p.planner.items };"
new_plan = """// Metryki planu + wspolrzedne + rozbicie oceny (why) + transport.
        const byId = {};
        p.attractions.attractions.forEach(a => byId[a.id] = a);
        const rankById = {};
        p.recommend.ranking.forEach(r => rankById[r.id] = r);
        const items = p.planner.items.map((x, idx) => {
            const a = byId[x.id];
            const r = rankById[x.id];
            const prev = p.planner.items[idx - 1];
            const walk = prev && p.crowd.travel[prev.id] && p.crowd.travel[prev.id][x.id] !== undefined
                ? p.crowd.travel[prev.id][x.id] : (prev ? toMin(x.start) - toMin(prev.end) : 0);
            let score = r ? 1 : 0, wMin = x.indoor ? 0.8 : 1, isBeach = false;
            const sMin = toMin(x.start), eMin = toMin(x.end);
            let crMax = p.crowd.crowd[x.id] !== undefined ? p.crowd.crowd[x.id] : 0.2;
            for (let h = Math.floor(sMin / 60); h * 60 < eMin; h++) {
                if (r) score = Math.min(score, r.byHour[h]);
                if (!x.indoor) wMin = Math.min(wMin, p.weather.outdoor_comfort[h]);
                if (x.type === 'plaza' && p.weather.beach[h]) isBeach = true;
                if (p.crowd.crowdByHour && p.crowd.crowdByHour[x.id]) crMax = Math.max(crMax, p.crowd.crowdByHour[x.id][h]);
            }
            const why = {
                score: Math.round(score * 100) / 100,
                pref: p.profile.weights[x.type] || 0.3,
                weather: Math.round(wMin * 100) / 100,
                crowd: Math.round(crMax * 100) / 100,
                walk: walk,
                beach: isBeach
            };
            return Object.assign({}, x, a ? { lat: a.lat, lon: a.lon } : {}, { why: why });
        });
        const catalog = p.attractions.attractions.map(a => ({
            id: a.id, name: a.name, type: a.type, indoor: a.indoor, lat: a.lat, lon: a.lon
        }));
        let travel = 0, busy = 0;
        items.forEach((x, i) => {
            busy += toMin(x.end) - toMin(x.start);
            const prev = items[i - 1];
            if (!prev) return;
            const t = p.crowd.travel[prev.id] && p.crowd.travel[prev.id][x.id];
            travel += t !== undefined ? t : toMin(x.start) - toMin(prev.end);
        });
        const req = context.get('request');
        const metrics = {
            count: items.length,
            travel_min: travel,
            indoor: items.filter(x => x.indoor).length,
            outdoor: items.filter(x => !x.indoor).length,
            free_min: toMin(req.to) - toMin(req.from) - busy - travel,
            ms: Date.now() - run.t0
        };
        const plan = { profile: p.profile.profile, transport: run.transport, from: req.from, to: req.to, now: context.get('now') || req.from, want_lunch: run.want_lunch, lunch_hour: run.lunch_hour, weights: p.profile.weights, items: items, catalog: catalog, metrics: metrics };"""
assert old_plan in f, "Kod Koordynatora sie zmienil, popraw dodaj_panel.py"
koord["func"] = f.replace(old_plan, new_plan)

# ---------- 1b. Dynamiczne zdarzenia z mapy (crowd:<id> i close:<id>) w Symulatorze ----------
sim = by_id["st_fn013"] if "st_fn013" in by_id else next(n for n in flows if n.get("name") == "scenariusz")
sf = sim["func"]
sf = sf.replace(
    "    case 'reset':\n"
    "        send('weather', weather, true);\n"
    "        send('crowd', []);\n"
    "        send('closures', []);\n"
    "        send('events', []);\n"
    "        break;",
    "    case 'reset':\n"
    "        context.set('zones', []);\n"
    "        send('weather', weather, true);\n"
    "        send('crowd', []);\n"
    "        send('closures', []);\n"
    "        send('events', []);\n"
    "        break;"
)
old_sim_end = "node.status({ text: 'ostatnio: ' + msg.payload });"
new_sim_end = """if (msg.payload === 'mroz') {
    weather.temperature = hours(20, -8, 12, 24);
    send('weather', weather, true);
} else if (msg.payload === 'impreza') {
    const zones = context.get('zones') || [];
    const ev = {
        id: 'impreza_centrum', name: 'Impreza na Długim Targu', crowd_only: true,
        crowd_radius_km: 0.35, crowd_boost: 0.65, lat: 54.3488, lon: 18.6535
    };
    const next = zones.filter(z => z.id !== ev.id).concat([ev]);
    context.set('zones', next);
    send('events', next);
} else if (typeof msg.payload === 'string' && msg.payload.startsWith('weather:')) {
    const parts = msg.payload.split(':');
    const fld = parts[1], val = Number(parts[2]), fh = Number(parts[3]), th = Number(parts[4]);
    const normals = { rain_probability: 5, temperature: 20, pm10: 30, wind: 10 };
    if (normals[fld] !== undefined && Number.isFinite(val)) {
        weather[fld] = hours(normals[fld], val, fh, th);
        send('weather', weather, true);
    }
} else if (typeof msg.payload === 'string' && msg.payload.startsWith('crowd:')) {
    const parts = msg.payload.split(':');
    const obj = { id: parts[1], level: 0.95 };
    if (parts[2] && parts[3]) { obj.from = parts[2].padStart(2, '0') + ':00'; obj.to = parts[3].padStart(2, '0') + ':00'; }
    send('crowd', [obj]);
} else if (typeof msg.payload === 'string' && msg.payload.startsWith('zone:')) {
    // dopisuje kolejna strefe tloku do listy aktywnych stref
    const parts = msg.payload.split(':');
    const zones = context.get('zones') || [];
    const ev = {
        id: 'z_' + Date.now(), name: parts.slice(6).join(':') || 'Impreza masowa', crowd_only: true,
        lat: Number(parts[1]), lon: Number(parts[2]), crowd_radius_km: Number(parts[3]) || 0.35, crowd_boost: 0.65
    };
    if (parts[4] && parts[5] && parts[4] !== 'all') { ev.from = parts[4].padStart(2, '0') + ':00'; ev.to = parts[5].padStart(2, '0') + ':00'; }
    const next = zones.concat([ev]);
    context.set('zones', next);
    send('events', next);
} else if (typeof msg.payload === 'string' && msg.payload.startsWith('zone_del:')) {
    const id = msg.payload.slice(9);
    const next = (context.get('zones') || []).filter(z => z.id !== id);
    context.set('zones', next);
    send('events', next);
} else if (typeof msg.payload === 'string' && msg.payload.startsWith('close:')) {
    send('closures', [msg.payload.slice(6)]);
}
node.status({ text: 'ostatnio: ' + msg.payload });"""
assert old_sim_end in sf, "Kod Symulatora sie zmienil, popraw dodaj_panel.py"
sim["func"] = sf.replace(old_sim_end, new_sim_end)

# ---------- 1c. Rozszerzenie katalogu atrakcji Gdanska (z 10 do 18 realnych miejsc) ----------
atr = next(n for n in flows if n.get("name") == "agent atrakcji")
af = atr["func"]
old_atr_end = "    { id: 'muzeum_narodowe', name: 'Muzeum Narodowe', type: 'sztuka', indoor: true, open: '10:00', close: '17:00', visit_min: 90, lat: 54.3443, lon: 18.6468 }\n];"
new_atr_end = """    { id: 'muzeum_narodowe', name: 'Muzeum Narodowe', type: 'sztuka', indoor: true, open: '10:00', close: '17:00', visit_min: 90, lat: 54.3443, lon: 18.6468 },
    { id: 'hevelianum', name: 'Hevelianum (Góra Gradowa)', type: 'rozrywka', indoor: true, open: '10:00', close: '18:00', visit_min: 75, lat: 54.3578, lon: 18.6416 },
    { id: 'muzeum_bursztynu', name: 'Muzeum Bursztynu (Wielki Młyn)', type: 'sztuka', indoor: true, open: '10:00', close: '18:00', visit_min: 60, lat: 54.3547, lon: 18.6502 },
    { id: 'katedra_oliwska', name: 'Katedra Oliwska', type: 'historia', indoor: true, open: '09:00', close: '17:30', visit_min: 45, lat: 54.4112, lon: 18.5590 },
    { id: 'zoo_oliwa', name: 'Gdański Ogród Zoologiczny', type: 'natura', indoor: false, open: '09:00', close: '17:00', visit_min: 120, lat: 54.4126, lon: 18.5326 },
    { id: 'plaza_stogi', name: 'Plaża Stogi', type: 'plaza', indoor: false, open: '00:00', close: '23:59', visit_min: 90, lat: 54.3775, lon: 18.7235 },
    { id: 'stocznia_100cznia', name: '100cznia (Stocznia)', type: 'gastronomia', indoor: false, open: '11:00', close: '22:00', visit_min: 60, lat: 54.3652, lon: 18.6484 },
    { id: 'ambersky', name: 'Koło widokowe AmberSky', type: 'rozrywka', indoor: false, open: '10:00', close: '21:00', visit_min: 30, lat: 54.3519, lon: 18.6597 },
    { id: 'dwor_artusa', name: 'Dwór Artusa', type: 'sztuka', indoor: true, open: '10:00', close: '18:00', visit_min: 45, lat: 54.3489, lon: 18.6535 },
    { id: 'ulica_mariacka', name: 'Ulica Mariacka', type: 'sztuka', indoor: false, open: '00:00', close: '23:59', visit_min: 45, lat: 54.3496, lon: 18.6552 },
    { id: 'wyspa_spichrzow', name: 'Wyspa Spichrzów (bulwar)', type: 'gastronomia', indoor: false, open: '10:00', close: '22:00', visit_min: 60, lat: 54.3480, lon: 18.6572 },
    { id: 'filharmonia_olowianka', name: 'Filharmonia Bałtycka', type: 'rozrywka', indoor: true, open: '10:00', close: '20:00', visit_min: 75, lat: 54.3524, lon: 18.6593 },
    { id: 'park_motlawa', name: 'Bastion Żubr (Park nad Motławą)', type: 'natura', indoor: false, open: '06:00', close: '22:00', visit_min: 45, lat: 54.3422, lon: 18.6550 },
    { id: 'ratusz_glowny', name: 'Ratusz Głównego Miasta', type: 'historia', indoor: true, open: '10:00', close: '18:00', visit_min: 60, lat: 54.3488, lon: 18.6528 },
    { id: 'kosciol_katarzyny', name: 'Kościół św. Katarzyny', type: 'historia', indoor: true, open: '09:00', close: '17:30', visit_min: 45, lat: 54.3540, lon: 18.6508 },
    { id: 'rest_gdanska', name: 'Restauracja Gdańska', type: 'gastronomia', subtype: 'restaurant', indoor: true, open: '12:00', close: '22:00', visit_min: 75, lat: 54.3490, lon: 18.6512 },
    { id: 'gdanski_bowke', name: 'Gdański Bowke', type: 'gastronomia', subtype: 'restaurant', indoor: true, open: '12:00', close: '22:00', visit_min: 75, lat: 54.3507, lon: 18.6570 },
    { id: 'goldwasser', name: 'Restauracja Goldwasser', type: 'gastronomia', subtype: 'restaurant', indoor: true, open: '12:00', close: '22:00', visit_min: 75, lat: 54.3495, lon: 18.6573 },
    { id: 'piwna_47', name: 'Piwna 47', type: 'gastronomia', subtype: 'restaurant', indoor: true, open: '12:00', close: '22:00', visit_min: 70, lat: 54.3498, lon: 18.6505 },
    { id: 'mercato', name: 'Restauracja Mercato', type: 'gastronomia', subtype: 'restaurant', indoor: true, open: '12:00', close: '22:00', visit_min: 75, lat: 54.3526, lon: 18.6578 },
    { id: 'rest_oliwa', name: 'Tu Można Marzyć (Oliwa)', type: 'gastronomia', subtype: 'restaurant', indoor: true, open: '12:00', close: '21:00', visit_min: 70, lat: 54.4095, lon: 18.5625 },
    { id: 'slony_spichlerz', name: 'Słony Spichlerz (Food Hall)', type: 'gastronomia', subtype: 'snack', indoor: true, open: '11:00', close: '22:00', visit_min: 45, lat: 54.3485, lon: 18.6565 },
    { id: 'bar_pod_ryba', name: 'Bar Pod Rybą', type: 'gastronomia', subtype: 'snack', indoor: true, open: '11:00', close: '20:00', visit_min: 40, lat: 54.3496, lon: 18.6518 },
    { id: 'drukarnia_kawa', name: 'Drukarnia Kawiarnia', type: 'gastronomia', subtype: 'snack', indoor: true, open: '09:00', close: '20:00', visit_min: 35, lat: 54.3494, lon: 18.6545 },
    { id: 'flisak_76', name: 'Flisak 76 (Koktajlbar)', type: 'gastronomia', subtype: 'snack', indoor: true, open: '15:00', close: '23:00', visit_min: 45, lat: 54.3492, lon: 18.6558 },
    { id: 'montownia_food', name: 'Montownia Food Hall', type: 'gastronomia', subtype: 'snack', indoor: true, open: '11:00', close: '22:00', visit_min: 45, lat: 54.3618, lon: 18.6530 },
    { id: 'dom_uphagena', name: 'Dom Uphagena', type: 'historia', indoor: true, open: '10:00', close: '18:00', visit_min: 50, lat: 54.3484, lon: 18.6498 },
    { id: 'muzeum_morskie', name: 'Narodowe Muzeum Morskie', type: 'historia', indoor: true, open: '10:00', close: '18:00', visit_min: 75, lat: 54.3512, lon: 18.6589 },
    { id: 'park_reagana', name: 'Park im. Ronalda Reagana', type: 'natura', indoor: false, open: '00:00', close: '23:59', visit_min: 60, lat: 54.4105, lon: 18.6100 },
    { id: 'molo_brzezno', name: 'Molo w Brzeźnie', type: 'plaza', indoor: false, open: '00:00', close: '23:59', visit_min: 45, lat: 54.4148, lon: 18.6258 },
    { id: 'papugarnia', name: 'Papugarnia Gdańsk', type: 'rozrywka', indoor: true, open: '10:00', close: '19:00', visit_min: 50, lat: 54.3712, lon: 18.6120 },
    { id: 'garnizon_wrzeszcz', name: 'Garnizon Kultury (Wrzeszcz)', type: 'rozrywka', indoor: true, open: '10:00', close: '21:00', visit_min: 60, lat: 54.3847, lon: 18.6004 },
    { id: 'ul_wajdeloty', name: 'Ulica Wajdeloty (Wrzeszcz)', type: 'gastronomia', subtype: 'snack', indoor: false, open: '09:00', close: '22:00', visit_min: 45, lat: 54.3806, lon: 18.6102 },
    { id: 'park_kuzniczki', name: 'Park Kuźniczki (Wrzeszcz)', type: 'natura', indoor: false, open: '06:00', close: '22:00', visit_min: 45, lat: 54.3801, lon: 18.6068 },
    { id: 'browar_gdanski', name: 'Browar Gdański (Wrzeszcz)', type: 'gastronomia', subtype: 'restaurant', indoor: true, open: '12:00', close: '22:00', visit_min: 75, lat: 54.3822, lon: 18.6088 },
    { id: 'wzgorze_pacholek', name: 'Wzgórze Pachołek (wieża)', type: 'natura', indoor: false, open: '06:00', close: '21:00', visit_min: 45, lat: 54.4092, lon: 18.5494 },
    { id: 'palac_opatow', name: 'Pałac Opatów (Oliwa)', type: 'sztuka', indoor: true, open: '10:00', close: '17:00', visit_min: 60, lat: 54.4110, lon: 18.5608 },
    { id: 'oliwski_ratusz', name: 'Oliwski Ratusz Kultury', type: 'sztuka', indoor: true, open: '10:00', close: '20:00', visit_min: 50, lat: 54.4084, lon: 18.5622 },
    { id: 'murale_zaspa', name: 'Szlak Murali na Zaspie', type: 'sztuka', indoor: false, open: '00:00', close: '23:59', visit_min: 60, lat: 54.3945, lon: 18.6015 },
    { id: 'plaza_jelitkowo', name: 'Plaża Jelitkowo', type: 'plaza', indoor: false, open: '00:00', close: '23:59', visit_min: 90, lat: 54.4265, lon: 18.5960 },
    { id: 'park_jelitkowski', name: 'Park Jelitkowski', type: 'natura', indoor: false, open: '00:00', close: '23:59', visit_min: 50, lat: 54.4240, lon: 18.5915 },
    { id: 'bar_przystan', name: 'Bar nad morzem (Jelitkowo)', type: 'gastronomia', subtype: 'snack', indoor: false, open: '11:00', close: '21:00', visit_min: 45, lat: 54.4258, lon: 18.5950 },
    { id: 'ul_elektrykow', name: 'Ulica Elektryków (Stocznia)', type: 'rozrywka', indoor: false, open: '12:00', close: '23:00', visit_min: 60, lat: 54.3645, lon: 18.6512 },
    { id: 'zuraw_m3', name: 'Punkt widokowy Żuraw M3', type: 'rozrywka', indoor: false, open: '10:00', close: '20:00', visit_min: 35, lat: 54.3662, lon: 18.6535 },
    { id: 'sala_bhp', name: 'Historyczna Sala BHP', type: 'historia', indoor: true, open: '10:00', close: '18:00', visit_min: 60, lat: 54.3622, lon: 18.6502 },
    { id: 'park_orunski', name: 'Park Oruński', type: 'natura', indoor: false, open: '06:00', close: '22:00', visit_min: 60, lat: 54.3248, lon: 18.6275 },
    { id: 'csw_laznia', name: 'CSW Łaźnia (Dolne Miasto)', type: 'sztuka', indoor: true, open: '12:00', close: '18:00', visit_min: 60, lat: 54.3435, lon: 18.6658 },
    { id: 'latarnia_nowy_port', name: 'Latarnia Morska (Nowy Port)', type: 'historia', indoor: true, open: '10:00', close: '18:00', visit_min: 45, lat: 54.4073, lon: 18.6627 },
    { id: 'twierdza_wisloujscie', name: 'Twierdza Wisłoujście', type: 'historia', indoor: false, open: '10:00', close: '18:00', visit_min: 75, lat: 54.3958, lon: 18.6798 },
    { id: 'gdanska_galeria_miejska', name: 'Gdańska Galeria Miejska', type: 'sztuka', indoor: true, open: '11:00', close: '18:00', visit_min: 50, lat: 54.3492, lon: 18.6524 },
    { id: 'teatr_szekspirowski', name: 'Gdański Teatr Szekspirowski', type: 'sztuka', indoor: true, open: '10:00', close: '19:00', visit_min: 60, lat: 54.3474, lon: 18.6476 },
    { id: 'spichlerz_blekitny', name: 'Spichlerz Błękitny Baranek', type: 'historia', indoor: true, open: '10:00', close: '17:00', visit_min: 50, lat: 54.3467, lon: 18.6579 },
    { id: 'wielka_zbrojownia', name: 'Wielka Zbrojownia (ASP)', type: 'sztuka', indoor: true, open: '10:00', close: '18:00', visit_min: 45, lat: 54.3502, lon: 18.6487 },
    { id: 'kuznia_wodna_oliwa', name: 'Kuźnia Wodna w Oliwie', type: 'historia', indoor: true, open: '10:00', close: '16:00', visit_min: 45, lat: 54.4158, lon: 18.5465 },
    { id: 'taras_olivia_star', name: 'Olivia Star (taras 32. piętro)', type: 'rozrywka', indoor: true, open: '10:00', close: '22:00', visit_min: 60, lat: 54.4032, lon: 18.5705 },
    { id: 'stadion_polsat_plus', name: 'Polsat Plus Arena (Fun Arena)', type: 'rozrywka', indoor: true, open: '10:00', close: '20:00', visit_min: 75, lat: 54.3901, lon: 18.6403 },
    { id: 'plaza_sobieszewo', name: 'Plaża Sobieszewo (Ptasi Raj)', type: 'plaza', indoor: false, open: '00:00', close: '23:59', visit_min: 105, lat: 54.3545, lon: 18.8180 },
    { id: 'gorka_siedlecka', name: 'Park Bema / Góra Gradowa Zach.', type: 'natura', indoor: false, open: '06:00', close: '22:00', visit_min: 45, lat: 54.3555, lon: 18.6345 },
    { id: 'fino_restauracja', name: 'Restauracja Fino (Śródmieście)', type: 'gastronomia', subtype: 'restaurant', indoor: true, open: '12:00', close: '22:00', visit_min: 75, lat: 54.3521, lon: 18.6515 },
    { id: 'rest_canis', name: 'Restauracja Canis (ul. Ogarna)', type: 'gastronomia', subtype: 'restaurant', indoor: true, open: '12:00', close: '22:00', visit_min: 75, lat: 54.3477, lon: 18.6519 },
    { id: 'rest_ping_pong', name: 'Ping Pong (Garnizon Wrzeszcz)', type: 'gastronomia', subtype: 'restaurant', indoor: true, open: '12:00', close: '22:00', visit_min: 70, lat: 54.3842, lon: 18.6012 },
    { id: 'kawiarnia_le_delice', name: 'Le Délice (Kawiarnia Oliwa)', type: 'gastronomia', subtype: 'snack', indoor: true, open: '09:00', close: '20:00', visit_min: 35, lat: 54.4079, lon: 18.5635 },
    { id: 'pub_jozef_k', name: 'Józef K. (ul. Piwna)', type: 'gastronomia', subtype: 'snack', indoor: true, open: '13:00', close: '23:00', visit_min: 45, lat: 54.3497, lon: 18.6511 }
];"""
assert old_atr_end in af, "Kod agenta atrakcji sie zmienil, popraw dodaj_panel.py"
af = af.replace(old_atr_end, new_atr_end)
af = af.replace(
    "return [msg.payload.map(e => alertMsg({ alert: 'event', id: e.id, name: e.name, type: e.type, from: e.open, to: e.close }))];",
    "return [msg.payload.filter(e => !e.crowd_only).map(e => alertMsg({ alert: 'event', id: e.id, name: e.name, type: e.type, from: e.open, to: e.close }))];"
)
af = af.replace(
    "const open = ATTRACTIONS.concat(events).filter(a =>\n    !closed.includes(a.id) && toMin(a.open) < toMin(w.to) && toMin(a.close) > toMin(w.from));",
    "const open = ATTRACTIONS.concat(events.filter(e => !e.crowd_only)).filter(a =>\n    !closed.includes(a.id) && toMin(a.open) < toMin(w.to) && toMin(a.close) > toMin(w.from));"
)
atr["func"] = af

# Wstrzykniecie pelnego katalogu 56 atrakcji na start panelu (do kwadratowej mapy w tabie Symulator)
_m = re.search(r"const ATTRACTIONS = (\[.*?\]);", af, re.S)
_init_cat = []
if _m:
    for line in _m.group(1).splitlines():
        if "id:" not in line:
            continue
        _get = lambda pat: (re.search(pat, line).group(1) if re.search(pat, line) else None)
        _init_cat.append({
            "id": _get(r"id:\s*'([^']+)'"),
            "name": _get(r"name:\s*'([^']+)'"),
            "type": _get(r"type:\s*'([^']+)'"),
            "subtype": _get(r"subtype:\s*'([^']+)'"),
            "indoor": "indoor: true" in line,
            "lat": float(_get(r"lat:\s*([0-9.]+)")),
            "lon": float(_get(r"lon:\s*([0-9.]+)")),
        })
HTML = HTML.replace("/*__INITIAL_CATALOG__*/[]", json.dumps(_init_cat, ensure_ascii=False))
PANEL_DST = DST.with_name("panel.html")
PANEL_DST.write_text(HTML, encoding="utf-8")

crowd = next(n for n in flows if n.get("name") == "agent tłumu i transportu")
cf = crowd["func"]
old_crowd_end = "    plaza_brzezno: 0.3, park_oliwski: 0.1, hala_targowa: 0.3, muzeum_narodowe: 0.1\n};"
new_crowd_end = """    plaza_brzezno: 0.3, park_oliwski: 0.1, hala_targowa: 0.3, muzeum_narodowe: 0.1,
    hevelianum: 0.3, muzeum_bursztynu: 0.3, katedra_oliwska: 0.25, zoo_oliwa: 0.35,
    plaza_stogi: 0.2, stocznia_100cznia: 0.35, ambersky: 0.4, dwor_artusa: 0.25,
    ulica_mariacka: 0.35, wyspa_spichrzow: 0.4, filharmonia_olowianka: 0.2,
    park_motlawa: 0.15, ratusz_glowny: 0.3, kosciol_katarzyny: 0.2,
    rest_gdanska: 0.35, gdanski_bowke: 0.35, goldwasser: 0.4, piwna_47: 0.3, mercato: 0.25, rest_oliwa: 0.2,
    slony_spichlerz: 0.4, bar_pod_ryba: 0.3, drukarnia_kawa: 0.25, flisak_76: 0.25, montownia_food: 0.3,
    dom_uphagena: 0.2, muzeum_morskie: 0.25, park_reagana: 0.15, molo_brzezno: 0.3, papugarnia: 0.25,
    garnizon_wrzeszcz: 0.3, ul_wajdeloty: 0.3, park_kuzniczki: 0.15, browar_gdanski: 0.3,
    wzgorze_pacholek: 0.2, palac_opatow: 0.15, oliwski_ratusz: 0.15, murale_zaspa: 0.1,
    plaza_jelitkowo: 0.25, park_jelitkowski: 0.15, bar_przystan: 0.3,
    ul_elektrykow: 0.35, zuraw_m3: 0.25, sala_bhp: 0.2, park_orunski: 0.1, csw_laznia: 0.15,
    latarnia_nowy_port: 0.2, twierdza_wisloujscie: 0.2, gdanska_galeria_miejska: 0.15,
    teatr_szekspirowski: 0.25, spichlerz_blekitny: 0.15, wielka_zbrojownia: 0.2,
    kuznia_wodna_oliwa: 0.15, taras_olivia_star: 0.35, stadion_polsat_plus: 0.3,
    plaza_sobieszewo: 0.1, gorka_siedlecka: 0.1, fino_restauracja: 0.3, rest_canis: 0.35,
    rest_ping_pong: 0.3, kawiarnia_le_delice: 0.25, pub_jozef_k: 0.35
};
const START_PT = { lat: 54.3505, lon: 18.6530 }; // centrum Gdanska (Srodmiescie)
function distKm(a, b) {
    const dx = (a.lon - b.lon) * 65, dy = (a.lat - b.lat) * 111;
    return Math.sqrt(dx * dx + dy * dy);
}
function inHourWindow(obj, h) {
    if (!obj.from || !obj.to) return true;
    const fh = Number(obj.from.slice(0, 2)), th = Number(obj.to.slice(0, 2));
    return h >= fh && h < th;
}
function eventBoostAt(a, events, h) {
    let add = 0;
    for (const e of events) {
        if (e.crowd_radius_km && e.crowd_boost && inHourWindow(e, h) && distKm(a, e) <= e.crowd_radius_km) add += e.crowd_boost;
    }
    return add;
}
function levelAt(a, measured, events, h) {
    const m = measured.find(x => x.id === a.id && inHourWindow(x, h));
    const base = m ? m.level : (BASE[a.id] !== undefined ? BASE[a.id] : 0.2);
    return Math.min(0.95, Math.round((base + eventBoostAt(a, events, h)) * 100) / 100);
}
function byHourFor(a, measured, events) {
    const arr = [];
    for (let h = 0; h < 24; h++) arr.push(levelAt(a, measured, events, h));
    return arr;
}"""
assert old_crowd_end in cf, "Kod agenta tlumu sie zmienil, popraw dodaj_panel.py"
cf = cf.replace(old_crowd_end, new_crowd_end)
cf = cf.replace(
    "    return [crowded.map(x => ({\n"
    "        topic: 'smarttour/crowd/alert',\n"
    "        payload: { from: 'crowd', to: 'monitor', type: 'alert', payload: { alert: 'crowd', id: x.id, level: x.level } }\n"
    "    }))];",
    "    return [crowded.map(x => ({\n"
    "        topic: 'smarttour/crowd/alert',\n"
    "        payload: { from: 'crowd', to: 'monitor', type: 'alert', payload: { alert: 'crowd', id: x.id, level: x.level, from: x.from || null, to: x.to || null } }\n"
    "    }))];"
)
cf = cf.replace(
    "// Pytanie od Koordynatora: obłożenie i czasy przejść dla podanych atrakcji.\n"
    "const list = msg.payload.payload.attractions;\n"
    "const measured = context.get('measured') || [];\n"
    "const crowd = {};\n"
    "for (const a of list) {\n"
    "    const m = measured.find(x => x.id === a.id);\n"
    "    crowd[a.id] = m ? m.level : (BASE[a.id] !== undefined ? BASE[a.id] : 0.2);\n"
    "}",
    "// Zdarzenia z promieniem tloku (np. impreza na Dlugim Targu, opcjonalnie w godzinach from-to).\n"
    "if (msg.topic === 'smarttour/src/events') {\n"
    "    context.set('events', msg.payload);\n"
    "    const last = context.get('last_list') || [];\n"
    "    const measured = context.get('measured') || [];\n"
    "    const zones = msg.payload.filter(e => e.crowd_radius_km);\n"
    "    const hitSet = new Set();\n"
    "    for (const z of zones) {\n"
    "        const testH = z.from ? Number(z.from.slice(0, 2)) : 12;\n"
    "        for (const a of last) {\n"
    "            if (eventBoostAt(a, [z], testH) > 0 && levelAt(a, measured, msg.payload, testH) >= CROWD_LIMIT) hitSet.add(a.id);\n"
    "        }\n"
    "    }\n"
    "    const hit = Array.from(hitSet);\n"
    "    node.status({ text: hit.length ? 'strefy tłoku (' + zones.length + '): ' + hit.length + ' atrakcji' : 'tłok: 0' });\n"
    "    if (!hit.length) return null;\n"
    "    const lastZ = zones[zones.length - 1];\n"
    "    return { topic: 'smarttour/crowd/alert', payload: { from: 'crowd', to: 'monitor', type: 'alert', payload: { alert: 'crowd_zone', name: lastZ.name, ids: hit, from: lastZ.from || null, to: lastZ.to || null } } };\n"
    "}\n\n"
    "// Pytanie od Koordynatora: obłożenie (per godzina) i czasy przejść dla podanych atrakcji.\n"
    "const list = msg.payload.payload.attractions;\n"
    "const mode = msg.payload.payload.transport || 'car';\n"
    "context.set('last_list', list);\n"
    "const measured = context.get('measured') || [];\n"
    "const events = context.get('events') || [];\n"
    "const crowd = {};\n"
    "const crowdByHour = {};\n"
    "const dist_start = {};\n"
    "for (const a of list) {\n"
    "    crowdByHour[a.id] = byHourFor(a, measured, events);\n"
    "    crowd[a.id] = Math.max(...crowdByHour[a.id]);\n"
    "    dist_start[a.id] = Math.round(distKm(START_PT, a) * 1.3 * 10) / 10;\n"
    "}"
)
cf = cf.replace(
    "// Czas przejścia w minutach: do 2,5 km pieszo (4,5 km/h), dalej komunikacją (20 km/h + 10 min na dojście).\n"
    "function travelMin(a, b) {\n"
    "    const dx = (a.lon - b.lon) * 65;    // 1 stopień długości geograficznej w Gdańsku to ok. 65 km\n"
    "    const dy = (a.lat - b.lat) * 111;   // 1 stopień szerokości to ok. 111 km\n"
    "    const km = Math.sqrt(dx * dx + dy * dy) * 1.3;   // ulice nie biegną w linii prostej\n"
    "    const min = km <= 2.5 ? km / 4.5 * 60 : 10 + km / 20 * 60;\n"
    "    return Math.ceil(min / 5) * 5;      // zaokrąglenie w górę do 5 minut\n"
    "}\n"
    "const travel = {};\n"
    "for (const a of list) {\n"
    "    travel[a.id] = {};\n"
    "    for (const b of list) travel[a.id][b.id] = a.id === b.id ? 0 : travelMin(a, b);\n"
    "}\n"
    "return {\n"
    "    topic: 'smarttour/agent/crowd/res',\n"
    "    payload: { from: 'crowd', to: 'coordinator', type: 'response', correlation_id: msg.payload.correlation_id, payload: { crowd: crowd, travel: travel } }\n"
    "};",
    "// Czas przejscia/przejazdu wg trybu + staly bufor 5 min na odpoczynek/wejscie.\n"
    "function travelMin(a, b) {\n"
    "    const km = distKm(a, b) * 1.3;\n"
    "    let min;\n"
    "    if (mode === 'walk') min = km / 4.5 * 60;\n"
    "    else if (mode === 'bike') min = km / 15 * 60;\n"
    "    else min = km <= 1.5 ? km / 4.5 * 60 : 5 + km / 25 * 60;\n"
    "    return Math.ceil(min / 5) * 5 + 5;\n"
    "}\n"
    "const travel = { _start: {} };\n"
    "for (const a of list) {\n"
    "    travel._start[a.id] = travelMin(START_PT, a);\n"
    "    travel[a.id] = {};\n"
    "    for (const b of list) travel[a.id][b.id] = a.id === b.id ? 0 : travelMin(a, b);\n"
    "}\n"
    "return {\n"
    "    topic: 'smarttour/agent/crowd/res',\n"
    "    payload: { from: 'crowd', to: 'coordinator', type: 'response', correlation_id: msg.payload.correlation_id, payload: { crowd: crowd, crowdByHour: crowdByHour, travel: travel, dist_start: dist_start } }\n"
    "};"
)
crowd["func"] = cf

# ---------- 1c2. Rekomendacje korzystaja z godzinowego tloku crowdByHour + kary dla plazy w chlodzie ----------
rec = next(n for n in flows if n.get("name") == "agent rekomendacji")
rec["func"] = rec["func"].replace(
    "const weather = a.indoor ? 0.8 : p.outdoor_comfort[h];\n"
    "        let score = pref * weather * (1 - p.crowd[a.id]);",
    "let weather = a.indoor ? 0.8 : p.outdoor_comfort[h];\n"
    "        if (a.type === 'plaza' && p.cold_beach && p.cold_beach[h] < 1) weather *= p.cold_beach[h];\n"
    "        const cr = (p.crowdByHour && p.crowdByHour[a.id]) ? p.crowdByHour[a.id][h] : p.crowd[a.id];\n"
    "        let score = pref * weather * (1 - cr);"
)

# ---------- 1d. Zasieg i kara startowa w Planowaniu (zeby pierwszy punkt nie byl 7 km dalej w trybie pieszym) ----------
planner = next(n for n in flows if n.get("name") == "agent planowania")
pf = planner["func"]
pf = pf.replace(
    "const MIN_SCORE = 0.15;   // słabszych atrakcji nie proponujemy",
    "const MIN_SCORE = 0.15;\n"
    "const mode = p.transport || 'car';\n"
    "const wantLunch = p.want_lunch !== false;\n"
    "const lunchMin = (Number.isFinite(Number(p.lunch_hour)) ? Number(p.lunch_hour) : 13) * 60;\n"
    "const MAX_KM = mode === 'walk' ? 3.0 : (mode === 'bike' ? 8.5 : 999);"
)
pf = pf.replace(
    "        const walk = prev && p.travel[prev] && p.travel[prev][a.id] !== undefined ? p.travel[prev][a.id] : (prev ? 15 : 0);\n"
    "        const start = t + walk;",
    "        if (p.dist_start && p.dist_start[a.id] > MAX_KM) continue;\n"
    "        const hasRestaurant = items.some(x => info[x.id] && info[x.id].subtype === 'restaurant');\n"
    "        const snackCount = items.filter(x => info[x.id] && info[x.id].type === 'gastronomia' && info[x.id].subtype !== 'restaurant').length;\n"
    "        // Zakaz 2 miejsc gastronomicznych pod rzad + limit max 1 lzejczego gastro (snack/bar/bulwar) dziennie\n"
    "        if (prev && info[prev] && info[prev].type === 'gastronomia' && a.type === 'gastronomia') continue;\n"
    "        if (a.type === 'gastronomia' && a.subtype !== 'restaurant' && snackCount >= 1) continue;\n"
    "        const startWalk = !prev && p.travel._start && p.travel._start[a.id] !== undefined ? p.travel._start[a.id] : 0;\n"
    "        const walk = prev && p.travel[prev] && p.travel[prev][a.id] !== undefined ? p.travel[prev][a.id] : (prev ? 15 : startWalk);\n"
    "        const start = prev ? t + walk : t;\n"
    "        if (a.subtype === 'restaurant' && (!wantLunch || hasRestaurant || Math.abs(start - lunchMin) > 90)) continue;"
)
pf = pf.replace(
    "        const value = score - walk / 100;",
    "        const lunchBonus = (a.subtype === 'restaurant' && wantLunch && !hasRestaurant && Math.abs(start - lunchMin) <= 90) ? 0.28 : 0;\n"
    "        const value = score + lunchBonus - walk / 100;"
)
pf = pf.replace(
    "items.push({ id: best.a.id, name: best.a.name, type: best.a.type, indoor: best.a.indoor, start: hhmm(best.start), end: hhmm(best.end) });",
    "items.push({ id: best.a.id, name: best.a.name, type: best.a.type, subtype: best.a.subtype || null, indoor: best.a.indoor, start: hhmm(best.start), end: hhmm(best.end) });"
)
planner["func"] = pf

# ---------- 1e. Monitor: horyzont <= 2h dla biezacego tloku + okna od-do + zbiorczy crowd_zone ----------
mon = next(n for n in flows if n.get("name") == "agent monitorujący")
mf = mon["func"]
mf = mf.replace(
    "if (msg.topic === 'smarttour/user/u1/plan') {\n"
    "    if (!msg.retain) context.set('plan', msg.payload.payload);   // stary plan zapamiętany przez broker pomijamy\n"
    "    return null;\n"
    "}",
    "if (msg.topic.endsWith('/clock')) {\n"
    "    context.set('now', msg.payload.payload.now);\n"
    "    return null;\n"
    "}\n"
    "if (msg.topic === 'smarttour/user/u1/plan') {\n"
    "    if (!msg.retain) {\n"
    "        context.set('plan', msg.payload.payload);\n"
    "        if (msg.payload.payload && msg.payload.payload.now) context.set('now', msg.payload.payload.now);\n"
    "    }\n"
    "    return null;\n"
    "}"
)
mf = mf.replace(
    "else if (a.alert === 'crowd' || a.alert === 'closed') {\n"
    "    // tłok albo zamknięcie: dotyczy jednej atrakcji, jeśli jest w planie\n"
    "    affected = plan.items.filter(x => x.id === a.id);\n"
    "    replan = affected.length > 0;\n"
    "    if (replan) {\n"
    "        from = affected[0].start;\n"
    "        text = (a.alert === 'crowd' ? 'Duży tłok: ' : 'Zamknięte: ') + affected[0].name + '.';\n"
    "    }\n"
    "}",
    "else if (a.alert === 'crowd_zone' || a.alert === 'crowd') {\n"
    "    const nowMin = toMin(context.get('now') || plan.from || '10:00');\n"
    "    const ids = a.alert === 'crowd_zone' ? (a.ids || []) : [a.id];\n"
    "    affected = plan.items.filter(x => {\n"
    "        if (!ids.includes(x.id)) return false;\n"
    "        if (a.from && a.to) return toMin(x.end) > toMin(a.from) && toMin(x.start) < toMin(a.to);\n"
    "        // Tlok biezacy (bez godzin): reagujemy tylko gdy punkt jest w ciagu <= 2h od Teraz\n"
    "        return toMin(x.end) > nowMin && toMin(x.start) <= nowMin + 120;\n"
    "    });\n"
    "    replan = affected.length > 0;\n"
    "    if (replan) {\n"
    "        from = affected[0].start;\n"
    "        text = a.alert === 'crowd_zone' ? ('Strefa tłoku (' + a.name + ').') : ('Duży tłok: ' + affected[0].name + '.');\n"
    "    }\n"
    "}\n"
    "else if (a.alert === 'closed') {\n"
    "    affected = plan.items.filter(x => x.id === a.id);\n"
    "    replan = affected.length > 0;\n"
    "    if (replan) {\n"
    "        from = affected[0].start;\n"
    "        text = 'Zamknięte: ' + affected[0].name + '.';\n"
    "    }\n"
    "}"
)
mf = mf.replace(
    "if (['rain', 'heat', 'smog', 'wind'].includes(a.alert)) {",
    "if (['rain', 'heat', 'smog', 'wind', 'cold'].includes(a.alert)) {"
)
mf = mf.replace(
    "        wind: 'Od ' + a.from + ' będzie silny wiatr.'",
    "        wind: 'Od ' + a.from + ' będzie silny wiatr.',\n"
    "        cold: 'Od ' + a.from + ' będzie silny mróz.'"
)
mon["func"] = mf

# ---------- 2. Zakladka Panel (UI) ----------
TAB = "st_ui_tab"
nodes = [
    {"id": TAB, "type": "tab", "label": "Panel (UI)", "disabled": False,
     "info": "Strona demo: http://localhost:1880/smarttour\n\n"
             "Panel to cienki klient: przyciski na stronie uruchamiaja te same bloki co przyciski inject "
             "(przez link do zakladek Uzytkownik i Symulator), a strona dostaje kazda wiadomosc z brokera.\n"
             "Blok mqtt in ma WLASNE polaczenie z brokerem (Mosquitto (panel)). Nie zmieniac na wspolne, "
             "bo agenci dostaliby kazda wiadomosc dwa razy.\n"
             "HTML strony jest w bloku 'strona panelu' (zrodlo: Lab6/narzedzia/panel.html)."},
    {"id": "st_broker_ui", "type": "mqtt-broker", "name": "Mosquitto (panel)", "broker": "localhost", "port": "1883",
     "clientid": "", "autoConnect": True, "usetls": False, "protocolVersion": "4", "keepalive": "60",
     "cleansession": True, "autoUnsubscribe": True, "birthTopic": "", "closeTopic": "", "willTopic": ""},
    {"id": "st_ui_wsl", "type": "websocket-listener", "path": "/ws/smarttour", "wholemsg": "false"},
    {"id": "st_ui_c1", "type": "comment", "z": TAB, "name": "1. Strona: http://localhost:1880/smarttour (czyta /import/panel.html na zywo)", "info": "", "x": 300, "y": 40, "wires": []},
    {"id": "st_ui_http", "type": "http in", "z": TAB, "name": "GET /smarttour", "url": "/smarttour", "method": "get",
     "upload": False, "swaggerDoc": "", "x": 160, "y": 80, "wires": [["st_ui_file"]]},
    {"id": "st_ui_file", "type": "file in", "z": TAB, "name": "czytaj panel.html", "filename": "/import/panel.html",
     "filenameType": "str", "format": "utf8", "chunk": False, "sendError": False, "encoding": "utf8",
     "allProps": False, "x": 380, "y": 80, "wires": [["st_ui_hres"]]},
    {"id": "st_ui_hres", "type": "http response", "z": TAB, "name": "", "statusCode": "",
     "headers": {"content-type": "text/html; charset=utf-8"}, "x": 580, "y": 80, "wires": []},

    {"id": "st_ui_c2", "type": "comment", "z": TAB, "name": "2. Przyciski ze strony -> te same bloki co inject", "info": "", "x": 250, "y": 140, "wires": []},
    {"id": "st_ui_wsin", "type": "websocket in", "z": TAB, "name": "komendy z panelu", "server": "st_ui_wsl", "client": "",
     "x": 170, "y": 200, "wires": [["st_ui_cmd"]]},
    {"id": "st_ui_cmd", "type": "function", "z": TAB, "name": "komenda", "outputs": 3, "noerr": 0,
     "initialize": "", "finalize": "", "libs": [],
     "func": "// Komenda ze strony: { cmd: 'plan', profile }, { cmd: 'sim', scenario }, { cmd: 'crowd'|'close', id } albo { cmd: 'openmeteo' }.\n"
             "// Wyjscie 1 -> Uzytkownik, wyjscie 2 -> Symulator, wyjscie 3 -> Open-Meteo (prawdziwe API).\n"
             "const SCENARIOS = ['reset', 'deszcz', 'upal', 'mroz', 'smog', 'wiatr', 'plaza', 'tlok', 'zamkniecie', 'festiwal', 'impreza'];\n"
             "let c;\n"
             "try { c = JSON.parse(msg.payload); } catch (e) { return null; }\n"
             "if (c.cmd === 'plan') {\n"
             "    const prof = typeof c.profile === 'string' && c.profile.length <= 24 ? c.profile : 'rodzina';\n"
             "    const tr = ['walk', 'bike', 'car'].includes(c.transport) ? c.transport : 'car';\n"
             "    const hh = s => typeof s === 'string' && /^\\d{2}:\\d{2}$/.test(s) ? s : null;\n"
             "    node.status({ text: 'plan: ' + prof + ' (' + tr + ')' });\n"
             "    return [{ payload: { profile: prof, weights: c.weights || null, transport: tr, from: hh(c.from) || '10:00', to: hh(c.to) || '18:00', want_lunch: c.want_lunch !== false, lunch_hour: Number(c.lunch_hour) || 13, now: hh(c.now) || hh(c.from) || '10:00' } }, null, null];\n"
             "}\n"
             "if (c.cmd === 'clock' && typeof c.now === 'string' && /^\\d{2}:\\d{2}$/.test(c.now)) {\n"
             "    node.status({ text: 'zegar: ' + c.now });\n"
             "    return [{ payload: { cmd: 'clock', now: c.now } }, null, null];\n"
             "}\n"
             "if (c.cmd === 'weather' && ['rain_probability', 'temperature', 'pm10', 'wind'].includes(c.field)) {\n"
             "    const tag = 'weather:' + c.field + ':' + Number(c.value) + ':' + Number(c.fromH) + ':' + Number(c.toH);\n"
             "    node.status({ text: tag });\n"
             "    return [null, { payload: tag }, null];\n"
             "}\n"
             "if (c.cmd === 'zone' && Number.isFinite(Number(c.lat)) && Number.isFinite(Number(c.lon))) {\n"
             "    const nm = String(c.name || 'Impreza').replace(/:/g, ' ').slice(0, 40);\n"
             "    const fh = c.fromH !== undefined && c.fromH !== '' ? Number(c.fromH) : 'all';\n"
             "    const th = c.toH !== undefined && c.toH !== '' ? Number(c.toH) : 'all';\n"
             "    const tag = 'zone:' + Number(c.lat) + ':' + Number(c.lon) + ':' + (Number(c.radiusKm) || 0.35) + ':' + fh + ':' + th + ':' + nm;\n"
             "    node.status({ text: 'strefa: ' + nm });\n"
             "    return [null, { payload: tag }, null];\n"
             "}\n"
             "if (c.cmd === 'zone_del' && typeof c.id === 'string' && /^[a-z0-9_]+$/.test(c.id)) {\n"
             "    node.status({ text: 'usuwam strefę: ' + c.id });\n"
             "    return [null, { payload: 'zone_del:' + c.id }, null];\n"
             "}\n"
             "if (c.cmd === 'sim' && SCENARIOS.includes(c.scenario)) {\n"
             "    node.status({ text: 'scenariusz: ' + c.scenario });\n"
             "    return [null, { payload: c.scenario }, null];\n"
             "}\n"
             "if ((c.cmd === 'crowd' || c.cmd === 'close') && typeof c.id === 'string' && /^[a-z0-9_]+$/.test(c.id)) {\n"
             "    const extra = (c.cmd === 'crowd' && c.fromH !== undefined && c.toH !== undefined && c.fromH !== '') ? (':' + Number(c.fromH) + ':' + Number(c.toH)) : '';\n"
             "    const tag = c.cmd + ':' + c.id + extra;\n"
             "    node.status({ text: 'mapa: ' + tag });\n"
             "    return [null, { payload: tag }, null];\n"
             "}\n"
             "if (c.cmd === 'openmeteo') {\n"
             "    node.status({ text: 'pobieram Open-Meteo...' });\n"
             "    return [null, null, { payload: 'openmeteo' }];\n"
             "}\n"
             "return null;\n",
     "x": 380, "y": 200, "wires": [["st_ui_lo_user"], ["st_ui_lo_sim"], ["st_ui_lo_om"]]},
    {"id": "st_ui_lo_user", "type": "link out", "z": TAB, "name": "do: Użytkownik", "mode": "link",
     "links": ["st_ui_li_user"], "x": 555, "y": 170, "wires": []},
    {"id": "st_ui_lo_sim", "type": "link out", "z": TAB, "name": "do: Symulator", "mode": "link",
     "links": ["st_ui_li_sim"], "x": 555, "y": 205, "wires": []},
    {"id": "st_ui_lo_om", "type": "link out", "z": TAB, "name": "do: Open-Meteo", "mode": "link",
     "links": ["st_ui_li_om"], "x": 555, "y": 240, "wires": []},
    {"id": "st_ui_li_user", "type": "link in", "z": "st_tab001", "name": "z panelu (UI)", "links": ["st_ui_lo_user"],
     "x": 115, "y": 190, "wires": [["st_fn003"]]},
    {"id": "st_ui_li_sim", "type": "link in", "z": "st_tab011", "name": "z panelu (UI)", "links": ["st_ui_lo_sim"],
     "x": 115, "y": 600, "wires": [["st_fn013"]]},

    # Prawdziwe zrodlo pogody (Open-Meteo, Gdansk) w zakladce Symulator -> ten sam temat smarttour/src/weather!
    {"id": "st_om_c", "type": "comment", "z": "st_tab011",
     "name": "Prawdziwe API (Open-Meteo, Gdansk) -> publikuje na ten sam temat smarttour/src/weather bez zmian w agentach",
     "info": "", "x": 390, "y": 660, "wires": []},
    {"id": "st_om_inj", "type": "inject", "z": "st_tab011", "name": "prawdziwa pogoda: Open-Meteo (Gdańsk)",
     "props": [{"p": "payload"}], "repeat": "", "crontab": "", "once": False, "onceDelay": 1,
     "topic": "", "payload": "openmeteo", "payloadType": "str", "x": 220, "y": 700, "wires": [["st_om_http"]]},
    {"id": "st_ui_li_om", "type": "link in", "z": "st_tab011", "name": "Open-Meteo z panelu", "links": ["st_ui_lo_om"],
     "x": 145, "y": 750, "wires": [["st_om_http"]]},
    {"id": "st_om_http", "type": "http request", "z": "st_tab011", "name": "GET Open-Meteo",
     "method": "GET", "ret": "obj", "paytoqs": "ignore",
     "url": "https://api.open-meteo.com/v1/forecast?latitude=54.352&longitude=18.6466&hourly=temperature_2m,precipitation_probability,wind_speed_10m&forecast_days=1&timezone=Europe/Warsaw",
     "tls": "", "persist": False, "proxy": "", "insecureHTTPParser": False, "authType": "",
     "senderr": False, "headers": [], "x": 470, "y": 720, "wires": [["st_om_fn"]]},
    {"id": "st_om_fn", "type": "function", "z": "st_tab011", "name": "Open-Meteo -> src/weather", "outputs": 1, "noerr": 0,
     "initialize": "", "finalize": "", "libs": [],
     "func": "// Zamienia odpowiedz Open-Meteo na ten sam format co Symulator (smarttour/src/weather).\n"
             "// Zaden z 8 agentow nie wie, czy pogoda przyszla z Symulatora, czy z prawdziwego API.\n"
             "const h = msg.payload && msg.payload.hourly;\n"
             "if (!h || !Array.isArray(h.temperature_2m)) {\n"
             "    node.status({ fill: 'red', shape: 'dot', text: 'błąd połączenia z Open-Meteo' });\n"
             "    return null;\n"
             "}\n"
             "const weather = {\n"
             "    rain_probability: (h.precipitation_probability || []).slice(0, 24).map(v => Number(v) || 0),\n"
             "    temperature: h.temperature_2m.slice(0, 24).map(v => Number(v) || 0),\n"
             "    pm10: new Array(24).fill(25),\n"
             "    wind: (h.wind_speed_10m || []).slice(0, 24).map(v => Number(v) || 0),\n"
             "    source: 'Open-Meteo (Gdańsk)'\n"
             "};\n"
             "while (weather.rain_probability.length < 24) weather.rain_probability.push(0);\n"
             "while (weather.temperature.length < 24) weather.temperature.push(15);\n"
             "while (weather.wind.length < 24) weather.wind.push(10);\n"
             "const maxT = Math.max(...weather.temperature).toFixed(1);\n"
             "const maxR = Math.max(...weather.rain_probability);\n"
             "node.status({ fill: 'green', shape: 'dot', text: 'Open-Meteo: max ' + maxT + '°C, opady ' + maxR + '%' });\n"
             "return { topic: 'smarttour/src/weather', payload: weather, retain: true };\n",
     "x": 690, "y": 720, "wires": [["st_out012"]]},

    {"id": "st_ui_c3", "type": "comment", "z": TAB, "name": "3. Kazda wiadomosc z brokera -> strona (osobne polaczenie!)", "info": "", "x": 280, "y": 280, "wires": []},
    {"id": "st_ui_mqin", "type": "mqtt in", "z": TAB, "name": "", "topic": "smarttour/#", "qos": "1", "datatype": "json",
     "broker": "st_broker_ui", "nl": False, "rap": True, "rh": 0, "inputs": 0, "x": 160, "y": 340, "wires": [["st_ui_fwd"]]},
    {"id": "st_ui_fwd", "type": "function", "z": TAB, "name": "do przeglądarki", "outputs": 1, "noerr": 0,
     "initialize": "", "finalize": "", "libs": [],
     "func": "// Przekazuje wiadomosc MQTT do wszystkich otwartych stron panelu.\n"
             "msg.payload = JSON.stringify({ topic: msg.topic, retain: msg.retain === true, data: msg.payload });\n"
             "delete msg._session;   // bez _session websocket wysyla do wszystkich polaczonych stron\n"
             "return msg;\n",
     "x": 380, "y": 340, "wires": [["st_ui_wsout"]]},
    {"id": "st_ui_wsout", "type": "websocket out", "z": TAB, "name": "do panelu", "server": "st_ui_wsl", "client": "",
     "x": 580, "y": 340, "wires": []},

    # Sprzezenie przestrzenne: agent Tlum i Transport slucha tez smarttour/src/events (bez laczenia z agentem Atrakcje)
    {"id": "st_crowd_in_ev", "type": "mqtt in", "z": "st_tab047", "name": "", "topic": "smarttour/src/events",
     "qos": "1", "datatype": "json", "broker": "st_broker", "nl": False, "rap": True, "rh": 0, "inputs": 0,
     "x": 240, "y": 200, "wires": [["st_fn049"]]},
    # Zegar reczny (+30m / +1h): Koordynator i Monitor sluchaja smarttour/user/+/clock
    {"id": "st_koord_in_clk", "type": "mqtt in", "z": "st_tab026", "name": "", "topic": "smarttour/user/+/clock",
     "qos": "1", "datatype": "json", "broker": "st_broker", "nl": False, "rap": True, "rh": 0, "inputs": 0,
     "x": 200, "y": 240, "wires": [["st_fn027"]]},
    {"id": "st_mon_in_clk", "type": "mqtt in", "z": "st_tab060", "name": "", "topic": "smarttour/user/+/clock",
     "qos": "1", "datatype": "json", "broker": "st_broker", "nl": False, "rap": True, "rh": 0, "inputs": 0,
     "x": 200, "y": 200, "wires": [["st_fn062"]]},
]

ui_ids = {n["id"] for n in nodes}
flows = [n for n in flows if n["id"] not in ui_ids]
# zakladka panelu zaraz po Symulatorze, zeby byla na poczatku paska zakladek
tab_pos = next(i for i, n in enumerate(flows) if n["id"] == "st_tab011") + 1
flows[tab_pos:tab_pos] = [nodes[0]]
flows.extend(nodes[1:])

# Usuniecie blokow comment i dlugich opisow info zakladek (dokumentacja jest w .md, Node-RED ma byc czysty)
flows = [n for n in flows if n.get("type") != "comment"]
for n in flows:
    if n.get("type") == "tab":
        n["info"] = ""

DST.write_text(json.dumps(flows, ensure_ascii=False, indent=4), encoding="utf-8")
print("OK:", DST, "| wezlow:", len(flows))
