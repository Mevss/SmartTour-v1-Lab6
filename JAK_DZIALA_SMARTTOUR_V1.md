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
3. **Cienki klient UI:** strona `http://localhost:1880/smarttour` jest serwowana wbudowanymi blokami Node-RED (`http in -> template -> http response` + `websocket in/out`, zero zewnetrznych paczek). Panel nic nie liczy - tylko wysyla komendy i renderuje to, co przeleci przez Mosquitto.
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
  5. **Higiena gastronomii:** zakaz 2 miejsc `gastronomia` pod rzad (np. kawiarnia -> bar; miedzy nimi musi wejsc inna atrakcja) + limit max **2** lzejczych punktow `snack` dziennie.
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

## 5. Pytania z serii "A co jesli...?" (gotowe odpowiedzi na obrone)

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

## 6. Gdzie jest kod (dla programisty)

- `smarttour-v1/flows.json` - caly gotowy system uruchamiany przez Node-RED (wszystkie 8 agentow + Symulator + Uzytkownik + zakładka `Panel (UI)`).
- `smarttour-v1/docker-compose.yml` i `mosquitto.conf` - konfiguracja Dockera (Mosquitto na `1883`, Node-RED na `1880`).
- *(W repozytorium zrodlowym w `narzedzia/`: `panel.html` to zrodlo UI, a `dodaj_panel.py` generuje `flows.json`.)*
