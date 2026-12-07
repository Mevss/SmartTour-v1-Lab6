# Jak dziala SmartTour v1 (dokumentacja techniczna bez czytania kodu)

Ten dokument jest napisany dla programisty z zespolu, ktory **nie pisal tego projektu**, ale po 1-2 przeczytaniach ma rozumiec cala architekture, wzory, reguly i umiec odpowiedziec na pytania prowadzacego ("jak to robicie?", "dlaczego tak?", "a co jesli...?").

---

## 1. Architektura w skrocie

System realizuje **Wariant A (deterministyczny, bez LLM)** inteligentnego planowania dnia w Gdansku.
Zamiast monolitu sklada sie z **8 niezaleznych agentow** w Node-RED, polaczonych wylacznie przez **broker MQTT (Mosquitto)** (wzorzec *loose coupling* / *message bus*).

```mermaid
flowchart LR
  subgraph OT["Otoczenie (nie agenci)"]
    UI["Panel HTML (UI)<br/>cienki klient na WebSocket"]
    USR["Uzytkownik"]
    SYM["Symulator + Open-Meteo<br/>surowe tematy src/*"]
  end
  BR(("Broker MQTT<br/>Mosquitto"))
  subgraph ST["Sterowanie"]
    KO["Koordynator"]
    MO["Monitor"]
  end
  subgraph DE["Decyzje"]
    RE["Rekomendacje"]
    PL["Planowanie"]
  end
  subgraph DA["Dane"]
    PR["Profil"]
    PO["Pogoda"]
    AT["Atrakcje (72)"]
    TT["Tlum i Transport"]
  end
  UI <--> USR
  UI --> SYM
  USR <--> BR
  SYM --> BR
  UI -. "osobne polaczenie smarttour/#" .-> BR
  BR <--> ST
  BR <--> DE
  BR <--> DA
```

### Kluczowe zasady architektoniczne
1. **1 zakladka Node-RED = 1 agent** (`mqtt in -> function -> mqtt out`). Kazdy agent trzyma tylko swoj lokalny stan (`context.get/set`).
2. **Brak wywolan bezposrednich:** agenci nie znaja swoich adresow ani implementacji. W Czesci 2 (Wariant B) wylaczamy zakladki `Profil`, `Rekomendacje`, `Planowanie`, `Monitor` i podpinamy w ich miejsce agentow LLM w Pythonie (LangGraph) na **tych samych tematach MQTT**.
3. **Cienki klient UI:** strona `http://localhost:1880/smarttour` jest serwowana wbudowanymi blokami Node-RED (`http in -> file in (/import/panel.html) -> http response` + `websocket in/out`, zero zewnetrznych paczek). Dzieki temu `smarttour-v1/panel.html` mozna edytowac na zywo i odswiezac `F5` bez restartu Dockera. Panel nic nie liczy - tylko wysyla komendy i renderuje to, co przeleci przez Mosquitto.
4. **Osobne polaczenie MQTT dla podgladu:** zakladki `Panel (UI)` i `Podglad` subskrybuja `smarttour/#` na **oddzielnych klientach brokera** (`Mosquitto (panel)` i `Mosquitto (podglad)`). Wspolne polaczenie z agentami powoduje w Node-RED dublowanie wiadomosci.

---

## 2. Kontrakt komunikacji MQTT

### Wspolna koperta JSON
Wszystkie wiadomosci miedzy agentami maja stala 5-polowa strukture:
```json
{
  "from": "coordinator",
  "to": "weather",
  "type": "request",
  "correlation_id": "run-1",
  "payload": {}
}
```
- `type`: `request | response | alert | replan | plan | notify | clock`.
- `correlation_id`: unikalny identyfikator przebiegu (`run-1`, `run-2`, ...). Gwarantuje, ze Koordynator nie pomiesza odpowiedzi ze starego i nowego planowania.

### Tematy MQTT (dwa wzorce na jednej szynie)

| Wzorzec | Temat | Nadawca -> Odbiorca | Uwagi |
|---|---|---|---|
| **Request / Response** | `smarttour/agent/{nazwa}/req` i `/res` | Koordynator <-> agent | `profile`, `weather`, `attractions`, `crowd`, `recommend`, `planner` |
| **Event-Driven (Pub/Sub)** | `smarttour/{weather,crowd,attractions}/alert` | agenci danych -> Monitor | Monitor nasluchuje `smarttour/+/alert` |
| **Event-Driven** | `smarttour/monitor/replan` | Monitor -> Koordynator | uruchamia ten sam pipeline dla reszty dnia |
| **Interfejs uzytkownika** | `smarttour/user/u1/{request,plan,notify,clock}` | Uzytkownik <-> Koordynator | `/plan` i `/clock` czyta tez Monitor |
| **Surowe zrodla** | `smarttour/src/{weather,crowd,closures,events}` | Symulator / Open-Meteo -> agenci danych | **bez koperty** - udaja zewnetrzne API |

Dlaczego `src/*` nie maja koperty? Zeby podpiecie prawdziwego API (np. **Open-Meteo**) wymagalo tylko 3 blokow (`http request -> function -> mqtt out`) w zakladce zrodla, **bez zmiany ani jednej linijki u 8 agentow**.

---

## 3. Dwa glowne przeplywy wiadomosci

### Przeplyw 1: "Zaplanuj dzien" (15 wiadomosci)
1. `Uzytkownik -> Koordynator` (`user/u1/request`, `1` wiad.): okno `from-to`, profil/wagi, `transport`, `want_lunch`, `lunch_hour`, `now`.
2. **Krok 1 (rownolegle, `6` wiad.):** Koordynator zaklada `run-X` i wysyla 3 niezalezne pytania naraz do `Profil`, `Pogoda` i `Atrakcje`, a potem czeka na komplet 3 odpowiedzi.
3. **Krok 2 (`2` wiad.):** `Koordynator -> Tlum i Transport` (wysyla liste otwartych atrakcji + wybrany `transport`; dostaje `crowd`, godzinowe `crowdByHour`, macierz `travel` z buforem i `dist_start`).
4. **Krok 3 (`2` wiad.):** `Koordynator -> Rekomendacje` (komplet danych -> dostaje godzinowy `ranking`).
5. **Krok 4 (`2` wiad.):** `Koordynator -> Planowanie` (ranking, czasy przejsc, zasieg, `fixed`, obiad -> dostaje harmonogram `items`).
6. **Krok 5 (`2` wiad.):** Koordynator dokleja do kazdego punktu `lat/lon`, rozbicie wzoru `why` oraz obiekt `metrics` (`count`, `travel_min`, `indoor`, `outdoor`, `free_min`, `ms`) i publikuje `plan` + `notify`.

### Przeplyw 2: Proaktywnosc po zmianie w swiecie (2 lub 17 wiadomosci)
1. Zmiana wpada na `smarttour/src/*` (`1` wiad.).
2. Agent danych (`Pogoda`, `Atrakcje` lub `Tlum`) sprawdza progi i wysyla `alert` do Monitora (`+1` wiad.).
3. **Monitor** sprawdza, czy alert dotyczy zapamietanego planu / profilu / horyzontu czasu:
   - **NIE:** cisza (lacznie `2` wiadomosci, zero spamu dla uzytkownika).
   - **TAK:** wysyla `monitor/replan` (`+1` wiad.) do Koordynatora, ktory **zamraza punkty skonczone przed `max(now, reason.from)`** (`fixed`) i odpala **dokladnie ten sam pipeline** dla reszty dnia (`+14` wiad. -> lacznie **`17` wiadomosci**).

---

## 4. Dokladna logika kazdego agenta (wzory, progi, reguly)

### 1) Profil
- Zna 2 gotowe presety wag `0-1` dla 6 kategorii (`historia`, `sztuka`, `natura`, `plaza`, `gastronomia`, `rozrywka`):
  - `rodzina`: historia `0.8`, natura/gastronomia `0.6`, sztuka/plaza `0.5`, rozrywka `0.4`,
  - `para`: rozrywka `0.9`, plaza/gastronomia `0.8`, sztuka `0.7`, historia/natura `0.5`.
- Jesli z panelu przyjda wlasne wagi z suwakow (`weights`), waliduje je do `[0, 1]` i zwraca profil `wlasny`.

### 2) Pogoda
- Dostaje 24-godzinne tablice: `rain_probability` (%), `temperature` (C), `pm10` (ug/m3), `wind` (km/h).
- Liczy godzinowy komfort pleneru `outdoor_comfort[0..23]` w skali `0-1`:
  - baza: `1 - rain_probability / 100` (wiec mzawka 35% = `0.65`, deszcz 70% = `0.30`, ulewa 95% = `0.05`),
  - upal: `>= 35 C` -> max `0.05`; `>= 30 C` -> max `0.25`,
  - zimno / mroz: `<= -5 C` -> max `0.15`; `<= 4 C` -> max `0.50`; `<= 10 C` -> max `0.70`,
  - smog / wiatr: `PM10 >= 100` lub `wind >= 50 km/h` -> max `0.10`.
- Liczy tez:
  - `beach[h]`: `true` gdy `24 <= temp < 30`, opady `< 20%`, wiatr `< 30`, smog `< 100`,
  - `cold_beach[h]`: kara dla plazy w chlodzie (`temp <= 4 C` -> `0.10`, `temp <= 10 C` -> `0.15`, inaczej `1.0`).
- **Progi alertow:** deszcz `>= 60%`, upal `>= 30 C`, mroz `<= -5 C` (`cold`), smog `>= 100`, wiatr `>= 50 km/h`, pogoda plazowa (`beach`). Mzawka (35%) i zwykle zimno (2 C) **nie wysylaja alertu**, tylko plynnie obnizaja komfort pleneru.

### 3) Atrakcje
- Baza **72 realnych miejsc w Gdansku** (Srodmiescie, Stocznia/Mlode Miasto, Wrzeszcz, Oliwa, Zaspa, Brzezno, Jelitkowo, Stogi, Sobieszewo, Nowy Port, Westerplatte, Dolne Miasto, Orunia) ze wspolrzednymi `lat/lon`, godzinami otwarcia, czasem zwiedzania `visit_min`, flaga `indoor` i opcjonalnym `subtype`:
  - `restaurant` (pelne restauracje obiadowe),
  - `snack` (kawiarnie, bary, food halle).
- Odbiera `src/closures` (wysyla alert `closed`) i `src/events`:
  - zwykle wydarzenia (np. Festiwal, zlot food truckow) dokleja do listy atrakcji i wysyla alert `event`,
  - strefy z flaga `crowd_only: true` (np. impreza masowa) **pomija** z listy do zwiedzania (obsluguje je agent `Tlum`).

### 4) Tlum i Transport
- Trzyma bazowe oblozenie `BASE[id]` (`0.10-0.40`). Próg alertu: `CROWD_LIMIT = 0.85`.
- **Godzinowy tlok (`crowdByHour[id][0..23]`):** laczy `BASE`, pomiary z `src/crowd` (opcjonalnie w oknie `from-to`) oraz **sprzezenie przestrzenne** ze wszystkimi aktywnymi strefami z `src/events` (nasluchuje ten sam temat `src/events` co `Atrakcje`, bez bezposredniego laczenia miedzy nimi!). Jesli odleglosc atrakcji od srodka strefy `<= crowd_radius_km` w danej godzinie, dodaje `+crowd_boost` (sufit `0.95`).
- Przy strefach z `src/events` wysyla **jeden zbiorczy alert `crowd_zone`** (lista wszystkich dotknietych `ids`), dzieki czemu Monitor robi 1 przeplanowanie (`17` wiadomosci) zamiast N osobnych.
- **Czasy przejsc (`travel`) i dystans od centrum (`dist_start`):**
  - dystans = odleglosc w linii prostej `x 1.3` (korekta na siatke ulic),
  - predkosci: `walk` (pieszo) `4.5 km/h`, `bike` (rower) `15 km/h`, `car` (auto/komunikacja) `25 km/h + 5 min` powyzej `1.5 km`,
  - zaokraglenie w gore do 5 min **+ staly bufor `+5 min`** na wejscie/odpoczynek.
  - liczy tez `travel._start[id]` i `dist_start[id]` od punktu startowego w centrum (`54.3505, 18.6530`).

### 5) Rekomendacje
- Dla kazdej atrakcji i kazdej godziny `h = 0..23` liczy:
  `ocena = waga_profilu * dopasowanie_pogody * (1 - tlok[h])`
- Pod dachem `dopasowanie_pogody = 0.80`; w plenerze `outdoor_comfort[h]`; dla plazy w chlodzie dodatkowo `* cold_beach[h]`; w godzinach plazowych dla `plaza` ocena = `1.0`.
- Skladnik `(1 - tlok)` **stale rozprasza ruch** po miescie nawet bez alertow.

### 6) Planowanie (algorytm zachlanny z regulami domenowymi)
- Zaczyna od zamrozonych punktow `fixed` i idzie krok po kroku do konca okna `to`.
- **Twarde ograniczenia (constraints):**
  1. Okna otwarcia atrakcji (`open <= start` i `end <= close` i `end <= dayEnd`).
  2. Zasieg wg transportu: `Pieszo <= 3.0 km` od centrum, `Rower <= 8.5 km`, `Auto` bez limitu.
  3. **Najgorsza godzina wizyty:** ocena wizyty to minimum z `byHour[h]` w trakcie jej trwania (chroni przed wejsciem w plener tuz przed deszczem). Jesli `< MIN_SCORE (0.15)`, punkt odpada.
  4. **Obiad (`want_lunch`):** jesli wlaczony -> max **1** pelna restauracja (`subtype: 'restaurant'`) w oknie `lunch_hour +- 90 min` (z lekkim bonusem `+0.28`, zeby obiad faktycznie wszedl w wybranej porze). Jesli wylaczony -> zero pelnych restauracji.
  5. **Higiena gastronomii:** zakaz 2 miejsc `gastronomia` pod rzad (np. kawiarnia -> bar; miedzy nimi musi wejsc inna atrakcja) + limit max **1** lzejczego punktu `snack` dziennie (czyli lacznie max 1 obiad + max 1 kawiarnia/bar).
- **Kryterium wyboru kroku:** `wartosc = ocena + bonus_obiadu - czas_dojscia / 100` (czyli `-0.1` za kazde 10 min drogi). Dla pierwszego punktu czas dojscia z centrum tez jest uwzgledniany w karze, zeby plan nie zaczynal sie 7 km dalej.

### 7) Koordynator i 8) Monitor
- **Koordynator:** zarzadza `runs[correlation_id]`, pamieta ostatni plan, request i zegar `now`. Przy `replan` zamraza punkty konczace sie przed `max(now, r.from)` (punkty juz odbyte przed `now` sa nietykalne). Buduje jednozdaniowe powiadomienie (co wypadło, co w zamian), metryki i rozbicie `why`.
- **Monitor:** pamieta aktualny `plan` i zegar `now`. Reaguje tylko kontekstowo:
  - `rain / heat / cold / smog / wind`: gdy w planie jest plener w godzinach alertu,
  - `beach`: gdy w planie nie ma plazy,
  - `closed`: gdy zamknieta atrakcja jest w planie,
  - `event`: gdy waga kategorii w profilu `>= 0.6` i wydarzenia nie ma w planie,
  - `crowd` / `crowd_zone`: jesli alert ma godziny `from-to` -> gdy punkt z planu naklada sie na to okno; jesli alert jest biezacy (bez godzin) -> **tylko w horyzoncie `<= 2h` od `now`** (tlok o 10:00 nie przeplanowuje punktu o 17:00).

---

## 5. Zewnetrzne API i co dzieje sie po kliknieciu przyciskow w panelu

System korzysta z **3 darmowych, publicznych API** (zadne nie wymaga rejestracji ani klucza API). Kluczowe jest rozroznienie, co chodzi w **Node-RED (backend)**, a co w **przegladarce (frontend)**:

| API | Gdzie jest wywolywane | Adres / Endpoint | Po co i co jesli brak internetu |
|---|---|---|---|
| **Open-Meteo** (prawdziwa pogoda) | **Node-RED** (zakladka `Symulator`, blok `http request`) | `https://api.open-meteo.com/v1/forecast?latitude=54.352&longitude=18.6466&hourly=temperature_2m,precipitation_probability,wind_speed_10m&forecast_days=1&timezone=Europe/Warsaw` | Pobiera aktualna 24-godzinna prognoze dla Gdanska (temp, szansa opadow, wiatr). Bez sieci blok loguje blad, a Symulator lokalny dalej dziala normalnie. |
| **OSRM** (prawdziwe trasy ulicami) | **Przegladarka** (`panel.html`, `fetch()`) | `https://router.project-osrm.org/route/v1/{foot\|bike\|driving}/{lon1},{lat1};...?overview=full&geometries=geojson` | Zwraca ksztalt realnej trasy pieszej/rowerowej/samochodowej (GeoJSON) po ulicach Gdanska. Ma timeout `2.5 s` -> jesli nie odpowie, mapa rysuje przerywane odcinki proste (fallback). |
| **OpenStreetMap + Leaflet** (kafelki mapy) | **Przegladarka** (`panel.html`) | `https://tile.openstreetmap.org/{z}/{x}/{y}.png` + `unpkg.com/leaflet@1.9.4` | Rysuje mape Gdanska z 72 pinami i okregami stref tloku. Bez sieci mapa pokazuje komunikat offline, a os czasu, karty, metryki i log MQTT dzialaja bez zmian. |

*(Dodatkowo Open-Meteo ma tez darmowe API jakosci powietrza `air-quality-api.open-meteo.com` dla PM10; w obecnej wersji w bloku konwersji `pm10` jest ustawiane domyslnie na czyste `25`, zeby wystarczylo jedno szybkie zapytanie HTTP).*

### Co realistycznie robi kazda opcja pogody w Symulatorze?

Bazowy komfort pod dachem to zawsze **`0.80`**, a dla pleneru agent `Pogoda` wylicza `outdoor_comfort` z prognozy:

| Opcja w Symulatorze | `outdoor_comfort` (plener) | Alert do Monitora? | Realny efekt w planie |
|---|---|---|---|
| **Mzawka (`35%`)** | **`0.65`** | **Nie** (prog deszczu `>= 60%`) | Zero przerywania aktualnego planu (cisza, `1` wiad.). Przy nowym `Zaplanuj dzien` wnetrza lekko wygrywaja z plenerem (`0.80` vs `0.65`), ale plener nadal moze wejsc. |
| **Deszcz / Ulewa (`85%`)** | **`0.15`** | **Tak (`rain`)** | Jesli w tych godzinach masz punkt plenerowy, Monitor przeplanowuje reszte dnia (`17` wiad.) i chowa plan pod dach (punkty wczesniejsze sa zamrozone). Jesli juz jestes pod dachem -> cisza (`2` wiad.). |
| **Plazowo (`27°C`)** | **`0.95`** + flaga `beach` | **Tak (`beach`)** | Kazda plaza dostaje w `Rekomendacje` maksymalna ocene `1.0`. Jesli w planie nie ma plazy, Monitor przeplanowuje i wrzuca plaze (w zasiegu transportu). |
| **Upal (`33°C`)** | **`0.25`** | **Tak (`heat`, `>= 30°C`)** | Wyrzuca punkty plenerowe w godzinach upalu pod dach. Gdy w tych godzinach i tak jestes pod dachem -> cisza (`2` wiad.). |
| **Mroz (`-8°C`)** | **`0.15`** (plaza dodatkowo `x 0.10`) | **Tak (`cold`, `<= -5°C`)** | Monitor przenosi plener pod dach. *(Przy lagodniejszym zimnie z Open-Meteo: `0-4°C` daje `0.50`, `5-10°C` daje `0.70` bez alertu, z kara `x 0.10-0.15` dla plazy).* |
| **Smog (`PM10 140`)** | **`0.10`** | **Tak (`smog`, `>= 100`)** | Chowa plan pod dach. Poniewaz `0.10 < MIN_SCORE (0.15)`, plener w tych godzinach nie wejdzie nawet przy nowym planowaniu. |
| **Silny wiatr (`65 km/h`)** | **`0.10`** | **Tak (`wind`, `>= 50 km/h`)** | Jak smog - przenosi plener pod dach i blokuje plaze. |

### Co dokladnie dzieje sie, gdy klikniesz "Zastosuj pogode" (np. Deszcz / Ulewa 85%, 12:00-18:00)?
1. **Przegladarka (`panel.html`):** wysyla przez WebSocket (`/ws/smarttour`) maly JSON:
   `{ "cmd": "weather", "field": "rain_probability", "value": 85, "fromH": 12, "toH": 18 }`.
2. **Node-RED (`Panel (UI)` -> blok `komenda`):** waliduje pole i wysyla na wyjscie nr 2 (przez `link out` -> `link in` w zakladce `Symulator`) napis `'weather:rain_probability:85:12:18'`.
3. **Zakladka `Symulator` (blok `scenariusz`):** buduje standardowy obiekt prognozy 24h (4 tablice po 24 liczby), wstawia `85` w godzinach `12..17` (poza nimi bazowe `5`) i publikuje go na temat **`smarttour/src/weather`** (z flaga `retain: true`).
4. **Agent `Pogoda`:** odbiera `smarttour/src/weather`, przelicza 24-elementowe tablice `outdoor_comfort`, `beach` i `cold_beach`, zapisuje je w swoim stanie lokalnym (`context.set('weather', ...)`) i sprawdza progi alertow:
   - jesli prog jest przekroczony (np. deszcz `85% >= 60%`, upal `>= 30 C`, mroz `<= -5 C`, smog `>= 100`, wiatr `>= 50`) -> wysyla alert na **`smarttour/weather/alert`** do Monitora -> jesli psuje to aktualny plan, Monitor wysyla `replan` i uruchamia sie 17-wiadomosciowy przeplyw.
   - jesli prog **nie** jest przekroczony (np. `Mzawka 35%` albo `Zimno 2 C`) -> agent **nie wysyla alertu** (konczy sie na 1 wiadomosci `src/weather`), ale nowa prognoza siedzi juz w pamieci agenta `Pogoda` i obnizy oceny pleneru przy kolejnym `Zaplanuj dzien`!

### Jak dziala polaczenie z Open-Meteo ("Pobierz z Open-Meteo")?
1. **Przegladarka** wysyla przez WebSocket `{ "cmd": "openmeteo" }`.
2. **Node-RED (`Panel (UI)` -> blok `komenda`):** kieruje sygnal na **wyjscie nr 3** (`link out` -> `link in` w zakladce `Symulator`).
3. **Blok `GET Open-Meteo` (`http request`):** wykonuje prawdziwe zapytanie HTTPS GET do `api.open-meteo.com` dla wspolrzednych Gdanska (`54.352, 18.6466`) i parsuje odpowiedz JSON.
4. **Blok `Open-Meteo -> src/weather` (`function`):** wyciaga tablice `hourly.temperature_2m`, `hourly.precipitation_probability`, `hourly.wind_speed_10m` (pierwsze 24 godziny), dopisuje `pm10: [25, ...]` oraz znacznik `source: 'Open-Meteo (Gdańsk)'`, i publikuje na **`smarttour/src/weather`** przez ten sam `mqtt out`, z ktorego korzysta Symulator.
5. **Dalej dzieje sie dokladnie to samo co wyzej:** agent `Pogoda` odbiera `smarttour/src/weather` i nawet **nie wie**, czy prognoza przyszla z Symulatora, czy z prawdziwego serwera Open-Meteo! Panel podglada ta wiadomosc na `smarttour/#` i wyswietla w banerze podsumowanie (np. *Maks. 3.7 C, opady do 30%, wiatr do 10 km/h*).

### Co dzieje sie po kliknieciu "Dodaj strefe" albo "Zatlocz (95%)" na mapie?
1. Przegladarka wysyla przez WebSocket `{ cmd: 'zone', lat, lon, radiusKm, fromH, toH, name }` albo `{ cmd: 'crowd', id, fromH, toH }`.
2. `Symulator` dopisuje nowa strefe do swojej listy `zones` (wiec mozna miec **wiele stref naraz**) i publikuje cala tablice na `smarttour/src/events` (lub `smarttour/src/crowd`).
3. Agent `Tlum i Transport` (sluchajacy `src/events` i `src/crowd`) przelicza godzinowy tlok `crowdByHour`, zbiera wszystkie atrakcje `>= 0.85` i wysyla **jeden zbiorczy alert** `crowd_zone` (lub `crowd`) do Monitora.
4. `Monitor` sprawdza okno `from-to` (albo horyzont `<= 2h` od `now`, jesli tlok jest biezacy) i albo ignoruje, albo prosi Koordynatora o 1 przeplanowanie.

---

## 6. Pytania z serii "A co jesli...?" (gotowe odpowiedzi na obrone)

1. **Co jesli wszedzie jest tlok?**
   Przy umiarkowanym tloku (np. `0.7`) ranking nadal dziala i wybiera najmniej zatloczone miejsca. Przy ekstremalnym tloku wszedzie (`0.95`) oceny spadaja ponizej `MIN_SCORE = 0.15` i system swiadomie nie wciska miejsc na sile (zwraca krotszy lub pusty plan).
2. **Co jesli przyjda 2 alerty naraz albo 2 strefy tloku naraz?**
   Dla wielu stref tloku `Tlum` sumuje ich wplyw w `eventBoostAt` i wysyla jeden zbiorczy alert `crowd_zone`. Dla dwoch roznych alertow (np. deszcz + zamkniecie) kazdy uruchamia przeplanowanie z nowym `correlation_id`; poniewaz agenci danych pamietaja aktualny stan obu zdarzen, drugi przebieg uwzglednia oba, a `correlation_id` pilnuje, zeby stara odpowiedz nie nadpisala nowej.
3. **Co jesli klikne `Zatlocz` o 10:00 dla atrakcji zaplanowanej na 17:00?**
   Tlok biezacy jest chwilowy - za 7 godzin sie rozladuje. Monitor stosuje horyzont `<= 2h` od aktualnej godziny `now`, wiec ignoruje ten alert. Dopiero gdy zegar zblizy sie na `<= 2h` (albo gdy tlok jest zaplanowany na konkretne godziny `16:00-18:00`), Monitor przeplanowuje.
4. **Co jesli w sali nie ma internetu?**
   Calosc logiki dziala lokalnie w Dockerze (`Mosquitto + Node-RED`). Bez sieci nie dziala tylko przycisk `Open-Meteo` oraz kafelki mapy / routing OSRM - panel automatycznie przechodzi na fallback (proste odcinki lub komunikat offline), a os czasu, plan, metryki i ruch MQTT dzialaja w 100%.
5. **Co jesli jeden z agentow nie odpowie?**
   W Wariancie A (lokalny Node-RED) odpowiedzi sa natychmiastowe (kilka ms), wiec Koordynator czeka na komplet kroku 1. W Wariancie B (LLM w Pythonie) jest juz pelny lancuch timeoutow i fallback do regul Wariantu A.
6. **Dlaczego algorytm zachlanny, a nie optymalizacja globalna (TSP / ILP)?**
   Przy ocenach zmiennych godzinowo i oknach otwarcia algorytm zachlanny dziala w kilka milisekund, nigdy nie lamie ograniczen czasowych i pozwala wyjasnic kazdy wybor jednym wzorem (`why` na karcie). Stanowi prosty, deterministyczny punkt odniesienia (baseline) dla LLM.
7. **Dlaczego Koordynator nie jest waskim gardlem?**
   Przy jednym uzytkowniku centralny pipeline upraszcza diagnostyke i `correlation_id`. Przy skali miasta mozna uruchomic wiele bezstanowych instancji Koordynatora z partycjonowaniem po `user_id` w temacie MQTT (`smarttour/user/{user_id}/...`).
8. **Czym to sie rozni od zwyklego programu z funkcjami?**
   Komponenty sa rozdzielone procesowo/komunikacyjnie (nie znaja swoich adresow), maja wlasny stan wewnetrzny (Monitor pamieta plan, Pogoda prognoze, Tlum strefy), wykazuja proaktywnosc bez udzialu uzytkownika i kazdy modul mozna podmienic w locie na inna technologie (np. Python + LLM).

---

## 7. Gdzie jest kod (dla programisty)

- `smarttour-v1/flows.json` - logika wszystkich 8 agentow, Symulatora, Uzytkownika i zakladki `Panel (UI)` (Node-RED).
- `smarttour-v1/panel.html` - osobny plik z calym interfejsem (HTML + CSS + JS, mapy Leaflet/OSRM, 2 taby). Czytany przez kontener na zywo z `/import/panel.html` (po zmianie wystarczy `F5` w przegladarce).
- `smarttour-v1/docker-compose.yml` i `mosquitto.conf` - konfiguracja Dockera (Mosquitto na `1883`, Node-RED na `1880`).
- *(W repozytorium zrodlowym w `narzedzia/`: `panel.html` i `dodaj_panel.py` sluza do regeneracji obu plikow w `smarttour-v1/`.)*
