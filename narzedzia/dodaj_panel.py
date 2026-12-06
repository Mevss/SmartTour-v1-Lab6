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

# ---------- 1. Metryki planu w Koordynatorze (plan bez zmian, dochodzi pole metrics) ----------
koord = by_id["st_fn027"] if "st_fn027" in by_id else next(n for n in flows if n.get("name") == "koordynator")
f = koord["func"]
old_run = "runs[id] = { window: window, fixed: fixed, reason: reason, parts: {} };"
new_run = "runs[id] = { window: window, fixed: fixed, reason: reason, parts: {}, t0: Date.now() };"
old_plan = "const plan = { profile: p.profile.profile, weights: p.profile.weights, items: p.planner.items };"
new_plan = """// Metryki planu (pod porownanie wariantu A z B): liczba punktow, przejscia, plener, wolny czas, czas liczenia.
        const items = p.planner.items;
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
        const plan = { profile: p.profile.profile, weights: p.profile.weights, items: items, metrics: metrics };"""
assert old_run in f and old_plan in f, "Kod Koordynatora sie zmienil, popraw dodaj_panel.py"
koord["func"] = f.replace(old_run, new_run).replace(old_plan, new_plan)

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
