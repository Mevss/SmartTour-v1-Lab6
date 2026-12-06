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
new_sim_end = """if (typeof msg.payload === 'string' && msg.payload.startsWith('crowd:')) {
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
atr["func"] = af.replace(old_atr_end, new_atr_end)

crowd = next(n for n in flows if n.get("name") == "agent tłumu i transportu")
cf = crowd["func"]
old_crowd_end = "    plaza_brzezno: 0.3, park_oliwski: 0.1, hala_targowa: 0.3, muzeum_narodowe: 0.1\n};"
new_crowd_end = """    plaza_brzezno: 0.3, park_oliwski: 0.1, hala_targowa: 0.3, muzeum_narodowe: 0.1,
    hevelianum: 0.3, muzeum_bursztynu: 0.3, katedra_oliwska: 0.25, zoo_oliwa: 0.35,
    plaza_stogi: 0.2, stocznia_100cznia: 0.35, ambersky: 0.4, dwor_artusa: 0.25
};"""
assert old_crowd_end in cf, "Kod agenta tlumu sie zmienil, popraw dodaj_panel.py"
crowd["func"] = cf.replace(old_crowd_end, new_crowd_end)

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
    {"id": "st_ui_cmd", "type": "function", "z": TAB, "name": "komenda", "outputs": 2, "noerr": 0,
     "initialize": "", "finalize": "", "libs": [],
     "func": "// Komenda ze strony: { cmd: 'plan', profile } albo { cmd: 'sim', scenario }.\n"
             "// Wyjscie 1 -> zakladka Uzytkownik (jak przycisk 'zaplanuj dzien'), wyjscie 2 -> Symulator.\n"
             "const SCENARIOS = ['reset', 'deszcz', 'upal', 'smog', 'wiatr', 'plaza', 'tlok', 'zamkniecie', 'festiwal'];\n"
             "let c;\n"
             "try { c = JSON.parse(msg.payload); } catch (e) { return null; }\n"
             "if (c.cmd === 'plan' && ['rodzina', 'para'].includes(c.profile)) {\n"
             "    node.status({ text: 'plan: ' + c.profile });\n"
             "    return [{ payload: c.profile }, null];\n"
             "}\n"
             "if (c.cmd === 'sim' && SCENARIOS.includes(c.scenario)) {\n"
             "    node.status({ text: 'scenariusz: ' + c.scenario });\n"
             "    return [null, { payload: c.scenario }];\n"
             "}\n"
             "if ((c.cmd === 'crowd' || c.cmd === 'close') && typeof c.id === 'string' && /^[a-z0-9_]+$/.test(c.id)) {\n"
             "    const tag = c.cmd + ':' + c.id;\n"
             "    node.status({ text: 'mapa: ' + tag });\n"
             "    return [null, { payload: tag }];\n"
             "}\n"
             "return null;\n",
     "x": 380, "y": 200, "wires": [["st_ui_lo_user"], ["st_ui_lo_sim"]]},
    {"id": "st_ui_lo_user", "type": "link out", "z": TAB, "name": "do: Użytkownik", "mode": "link",
     "links": ["st_ui_li_user"], "x": 555, "y": 180, "wires": []},
    {"id": "st_ui_lo_sim", "type": "link out", "z": TAB, "name": "do: Symulator", "mode": "link",
     "links": ["st_ui_li_sim"], "x": 555, "y": 220, "wires": []},
    {"id": "st_ui_li_user", "type": "link in", "z": "st_tab001", "name": "z panelu (UI)", "links": ["st_ui_lo_user"],
     "x": 115, "y": 190, "wires": [["st_fn003"]]},
    {"id": "st_ui_li_sim", "type": "link in", "z": "st_tab011", "name": "z panelu (UI)", "links": ["st_ui_lo_sim"],
     "x": 115, "y": 600, "wires": [["st_fn013"]]},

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
]

ui_ids = {n["id"] for n in nodes}
flows = [n for n in flows if n["id"] not in ui_ids]
# zakladka panelu zaraz po Symulatorze, zeby byla na poczatku paska zakladek
tab_pos = next(i for i, n in enumerate(flows) if n["id"] == "st_tab011") + 1
flows[tab_pos:tab_pos] = [nodes[0]]
flows.extend(nodes[1:])

DST.write_text(json.dumps(flows, ensure_ascii=False, indent=4), encoding="utf-8")
print("OK:", DST, "| wezlow:", len(flows))
