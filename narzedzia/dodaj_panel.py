# Wstawia panel HTML (zakladka "Panel (UI)") i metryki planu do Lab6/smarttour-v1/flows.json.
# Uzycie (z glownego folderu projektu):  python Lab6/narzedzia/dodaj_panel.py
# Skrypt jest idempotentny: mozna go odpalac wiele razy (np. po zmianie panel.html).
# Zrodlem flows jest zawsze Lab3/smarttour-lite/flows.json (archiwum), wynik idzie do Lab6/smarttour-v1/.
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "Lab3" / "smarttour-lite" / "flows.json"
DST = ROOT / "Lab6" / "smarttour-v1" / "flows.json"
HTML = Path(__file__).with_name("panel.html").read_text(encoding="utf-8")

flows = json.loads(SRC.read_text(encoding="utf-8"))
by_id = {n["id"]: n for n in flows}

# ---------- 1. Metryki planu + wspolrzedne do mapy w Koordynatorze (logika bez zmian) ----------
koord = by_id["st_fn027"] if "st_fn027" in by_id else next(n for n in flows if n.get("name") == "koordynator")
f = koord["func"]
old_run = "runs[id] = { window: window, fixed: fixed, reason: reason, parts: {} };"
new_run = "runs[id] = { window: window, fixed: fixed, reason: reason, parts: {}, t0: Date.now() };"
old_plan = "const plan = { profile: p.profile.profile, weights: p.profile.weights, items: p.planner.items };"
new_plan = """// Metryki planu (pod porownanie wariantu A z B) + wspolrzedne lat/lon pod mape w panelu.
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
            for (let h = Math.floor(sMin / 60); h * 60 < eMin; h++) {
                if (r) score = Math.min(score, r.byHour[h]);
                if (!x.indoor) wMin = Math.min(wMin, p.weather.outdoor_comfort[h]);
                if (x.type === 'plaza' && p.weather.beach[h]) isBeach = true;
            }
            const why = {
                score: Math.round(score * 100) / 100,
                pref: p.profile.weights[x.type] || 0.3,
                weather: Math.round(wMin * 100) / 100,
                crowd: p.crowd.crowd[x.id] !== undefined ? p.crowd.crowd[x.id] : 0.2,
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
        const plan = { profile: p.profile.profile, weights: p.profile.weights, items: items, catalog: catalog, metrics: metrics };"""
assert old_run in f and old_plan in f, "Kod Koordynatora sie zmienil, popraw dodaj_panel.py"
koord["func"] = f.replace(old_run, new_run).replace(old_plan, new_plan)

# ---------- 1b. Dynamiczne zdarzenia z mapy (crowd:<id> i close:<id>) w Symulatorze ----------
sim = by_id["st_fn013"] if "st_fn013" in by_id else next(n for n in flows if n.get("name") == "scenariusz")
sf = sim["func"]
old_sim_end = "node.status({ text: 'ostatnio: ' + msg.payload });"
new_sim_end = """if (msg.payload === 'impreza') {
    send('events', [{
        id: 'impreza_centrum', name: 'Impreza masowa w Śródmieściu', crowd_only: true,
        crowd_radius_km: 1.0, crowd_boost: 0.65, lat: 54.3510, lon: 18.6540
    }]);
} else if (typeof msg.payload === 'string' && msg.payload.startsWith('crowd:')) {
    send('crowd', [{ id: msg.payload.slice(6), level: 0.95 }]);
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
    { id: 'dwor_artusa', name: 'Dwór Artusa', type: 'sztuka', indoor: true, open: '10:00', close: '18:00', visit_min: 45, lat: 54.3489, lon: 18.6535 }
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

crowd = next(n for n in flows if n.get("name") == "agent tłumu i transportu")
cf = crowd["func"]
old_crowd_end = "    plaza_brzezno: 0.3, park_oliwski: 0.1, hala_targowa: 0.3, muzeum_narodowe: 0.1\n};"
new_crowd_end = """    plaza_brzezno: 0.3, park_oliwski: 0.1, hala_targowa: 0.3, muzeum_narodowe: 0.1,
    hevelianum: 0.3, muzeum_bursztynu: 0.3, katedra_oliwska: 0.25, zoo_oliwa: 0.35,
    plaza_stogi: 0.2, stocznia_100cznia: 0.35, ambersky: 0.4, dwor_artusa: 0.25
};
function distKm(a, b) {
    const dx = (a.lon - b.lon) * 65, dy = (a.lat - b.lat) * 111;
    return Math.sqrt(dx * dx + dy * dy);
}
function eventBoost(a, events) {
    let add = 0;
    for (const e of events) {
        if (e.crowd_radius_km && e.crowd_boost && distKm(a, e) <= e.crowd_radius_km) add += e.crowd_boost;
    }
    return add;
}
function levelFor(a, measured, events) {
    const m = measured.find(x => x.id === a.id);
    const base = m ? m.level : (BASE[a.id] !== undefined ? BASE[a.id] : 0.2);
    return Math.min(0.95, Math.round((base + eventBoost(a, events)) * 100) / 100);
}"""
assert old_crowd_end in cf, "Kod agenta tlumu sie zmienil, popraw dodaj_panel.py"
cf = cf.replace(old_crowd_end, new_crowd_end)
cf = cf.replace(
    "// Pytanie od Koordynatora: obłożenie i czasy przejść dla podanych atrakcji.\n"
    "const list = msg.payload.payload.attractions;\n"
    "const measured = context.get('measured') || [];\n"
    "const crowd = {};\n"
    "for (const a of list) {\n"
    "    const m = measured.find(x => x.id === a.id);\n"
    "    crowd[a.id] = m ? m.level : (BASE[a.id] !== undefined ? BASE[a.id] : 0.2);\n"
    "}",
    "// Zdarzenia z promieniem tloku (np. impreza masowa w Srodmiesciu podbija tlok w promieniu 1 km).\n"
    "if (msg.topic === 'smarttour/src/events') {\n"
    "    context.set('events', msg.payload);\n"
    "    const last = context.get('last_list') || [];\n"
    "    const measured = context.get('measured') || [];\n"
    "    const alerts = [];\n"
    "    for (const a of last) {\n"
    "        const boost = eventBoost(a, msg.payload);\n"
    "        if (boost <= 0) continue;\n"
    "        const lvl = levelFor(a, measured, msg.payload);\n"
    "        if (lvl >= CROWD_LIMIT) {\n"
    "            alerts.push({ topic: 'smarttour/crowd/alert', payload: { from: 'crowd', to: 'monitor', type: 'alert', payload: { alert: 'crowd', id: a.id, level: lvl } } });\n"
    "        }\n"
    "    }\n"
    "    node.status({ text: alerts.length ? 'strefa tłoku: ' + alerts.length + ' atrakcji' : 'tłok: 0' });\n"
    "    return [alerts];\n"
    "}\n\n"
    "// Pytanie od Koordynatora: obłożenie i czasy przejść dla podanych atrakcji.\n"
    "const list = msg.payload.payload.attractions;\n"
    "context.set('last_list', list);\n"
    "const measured = context.get('measured') || [];\n"
    "const events = context.get('events') || [];\n"
    "const crowd = {};\n"
    "for (const a of list) crowd[a.id] = levelFor(a, measured, events);"
)
crowd["func"] = cf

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
    {"id": "st_ui_c1", "type": "comment", "z": TAB, "name": "1. Strona: http://localhost:1880/smarttour", "info": "", "x": 230, "y": 40, "wires": []},
    {"id": "st_ui_http", "type": "http in", "z": TAB, "name": "GET /smarttour", "url": "/smarttour", "method": "get",
     "upload": False, "swaggerDoc": "", "x": 160, "y": 80, "wires": [["st_ui_tpl"]]},
    {"id": "st_ui_tpl", "type": "template", "z": TAB, "name": "strona panelu", "field": "payload", "fieldType": "msg",
     "format": "html", "syntax": "plain", "template": HTML, "output": "str", "x": 380, "y": 80, "wires": [["st_ui_hres"]]},
    {"id": "st_ui_hres", "type": "http response", "z": TAB, "name": "", "statusCode": "",
     "headers": {"content-type": "text/html; charset=utf-8"}, "x": 570, "y": 80, "wires": []},

    {"id": "st_ui_c2", "type": "comment", "z": TAB, "name": "2. Przyciski ze strony -> te same bloki co inject", "info": "", "x": 250, "y": 140, "wires": []},
    {"id": "st_ui_wsin", "type": "websocket in", "z": TAB, "name": "komendy z panelu", "server": "st_ui_wsl", "client": "",
     "x": 170, "y": 200, "wires": [["st_ui_cmd"]]},
    {"id": "st_ui_cmd", "type": "function", "z": TAB, "name": "komenda", "outputs": 3, "noerr": 0,
     "initialize": "", "finalize": "", "libs": [],
     "func": "// Komenda ze strony: { cmd: 'plan', profile }, { cmd: 'sim', scenario }, { cmd: 'crowd'|'close', id } albo { cmd: 'openmeteo' }.\n"
             "// Wyjscie 1 -> Uzytkownik, wyjscie 2 -> Symulator, wyjscie 3 -> Open-Meteo (prawdziwe API).\n"
             "const SCENARIOS = ['reset', 'deszcz', 'upal', 'smog', 'wiatr', 'plaza', 'tlok', 'zamkniecie', 'festiwal', 'impreza'];\n"
             "let c;\n"
             "try { c = JSON.parse(msg.payload); } catch (e) { return null; }\n"
             "if (c.cmd === 'plan' && ['rodzina', 'para'].includes(c.profile)) {\n"
             "    node.status({ text: 'plan: ' + c.profile });\n"
             "    return [{ payload: c.profile }, null, null];\n"
             "}\n"
             "if (c.cmd === 'sim' && SCENARIOS.includes(c.scenario)) {\n"
             "    node.status({ text: 'scenariusz: ' + c.scenario });\n"
             "    return [null, { payload: c.scenario }, null];\n"
             "}\n"
             "if ((c.cmd === 'crowd' || c.cmd === 'close') && typeof c.id === 'string' && /^[a-z0-9_]+$/.test(c.id)) {\n"
             "    const tag = c.cmd + ':' + c.id;\n"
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
]

ui_ids = {n["id"] for n in nodes}
flows = [n for n in flows if n["id"] not in ui_ids]
# zakladka panelu zaraz po Symulatorze, zeby byla na poczatku paska zakladek
tab_pos = next(i for i, n in enumerate(flows) if n["id"] == "st_tab011") + 1
flows[tab_pos:tab_pos] = [nodes[0]]
flows.extend(nodes[1:])

DST.write_text(json.dumps(flows, ensure_ascii=False, indent=4), encoding="utf-8")
print("OK:", DST, "| wezlow:", len(flows))
