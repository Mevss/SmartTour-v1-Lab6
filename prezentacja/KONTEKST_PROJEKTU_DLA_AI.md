# SmartTour - skrocony kontekst projektu (dla AI, stan finalny na Lab 6)

Wklej ten plik razem z `PLAN_PREZENTACJI_V2.md` do generatora prezentacji (np. Gemini / Google Slides). Zawiera aktualne, twarde fakty o ukonczonej Czesci 1 projektu (Wariant A, bez LLM).

---

## 1. O projekcie
- **Temat:** SmartTour - wieloagentowy system inteligentnej turystyki dla Gdanska (przedmiot: Systemy Inteligentne, zespol 3-osobowy).
- **Cel:** system uklada plan dnia (wlasny zakres godzin, domyslnie 10:00-18:00) na podstawie profilu (presety lub 6 suwakow wag), wybranego transportu (`Pieszo`, `Rower`, `Auto`), prognozy pogody i tloku. Gdy warunki w miescie sie zmienia (deszcz, mroz, upal, smog, wiatr, tlok, strefa imprezy, zamkniecie atrakcji, nowe wydarzenie), **sam przeplanowuje reszte dnia** i wysyla powiadomienie.
- **Efekt dla miasta:** rozpraszanie ruchu turystycznego poza przeciazone miejsca i strefy imprez masowych.
- **Dwa warianty na tej samej architekturze:**
  - **Wariant A (Czesc 1 - skonczony, temat tej prezentacji):** klasyczny, deterministyczny (reguly, wzor oceny, algorytm zachlanny z ograniczeniami domenowymi, bez LLM).
  - **Wariant B (Czesc 2 - w toku):** podmiana 4 agentow na modele LLM (LangGraph + Python) na tych samych tematach MQTT, z porownaniem A vs B.

## 2. Architektura i stos technologiczny
- **Narzedia:** Node-RED + broker MQTT (Mosquitto), uruchamiane w Dockerze (`docker compose up`), **zero zewnetrznych paczek Node-RED**.
- **Zasada:** 1 zakladka Node-RED = 1 agent (`mqtt in -> function -> mqtt out`) z wlasnym stanem lokalnym. Brak bezposrednich polaczen miedzy agentami - cala komunikacja idzie przez Mosquitto (luzne powiazanie).
- **8 agentow w 3 warstwach** (kolory warstw spojne z panelem HTML):
  - **Dane (niebieski):**
    - `Profil` (2 presety `rodzina`/`para` lub wlasne 6 wag `0-1` z suwakow),
    - `Pogoda` (godzinowy komfort pleneru `0-1` na 24h: opady, upal `30/35 C`, zima/chlod `10/4/-5 C` + kara dla plazy, smog, wiatr + alerty),
    - `Atrakcje` (**72 realne miejsca w Gdansku** - Srodmiescie, Stocznia, Wrzeszcz, Oliwa, Zaspa, Brzezno, Jelitkowo, Stogi, Sobieszewo, Nowy Port, Orunia - w tym restauracje `restaurant` i bary/kawiarnie `snack` + zamkniecia i wydarzenia),
    - `Tlum i Transport` (godzinowe oblozenie `crowdByHour[0..23]`, sprzezenie przestrzenne z wieloma strefami tloku z `src/events`, czasy przejsc dla `Pieszo/Rower/Auto` z buforem `+5 min`, dystans od centrum).
  - **Decyzje (zielony):** `Rekomendacje` (godzinowy ranking atrakcji), `Planowanie` (algorytm zachlanny z regulami domenowymi).
  - **Sterowanie (pomaranczowy):** `Koordynator` (staly pipeline + agregacja + metryki + rozbicie oceny `why`), `Monitor` (agent proaktywny filtrujacy alerty z horyzontem `<= 2h` dla biezacego tloku).
- **Otoczenie i 3 darmowe API (bez kluczy):**
  - `Panel (UI)`: cienki klient HTML w przegladarce (`http://localhost:1880/smarttour`, 2 taby: `Plan dnia` z toggle ukladu + `Konfiguracja i Symulator`, mapa **Leaflet + OpenStreetMap**, prawdziwe trasy ulicami **OSRM** z fallbackiem offline, reczny zegar `+30m/+1h/Reset dnia`, animowana fala lampek agentow i rozwijany JSON w `Ruch MQTT`). Podpiety na osobnym polaczeniu MQTT `smarttour/#` (brak dublowania wiadomosci).
  - `Symulator + Open-Meteo`: surowe tematy `smarttour/src/*` bez koperty - przycisk `Open-Meteo` pobiera w Node-RED prawdziwa 24h prognoze dla Gdanska i wrzuca ja na `smarttour/src/weather` bez ani jednej zmiany u 8 agentow.

## 3. Komunikacja MQTT i oba przeplywy
- **Wspolna koperta JSON:** `{ from, to, type, correlation_id, payload }`.
- **Dwa wzorce na jednej szynie:** Request/Response (`agent/*/req`, `/res` wiazane po `correlation_id`) oraz Event-Driven Publish/Subscribe (`*/alert` -> `Monitor` -> `monitor/replan`).
- **Przeplyw 1 (Zaplanuj dzien = 15 wiadomosci):** `Uzytkownik` -> `Koordynator` -> Krok 1 rownolegle (`Profil || Pogoda || Atrakcje`) -> `Tlum i Transport` -> `Rekomendacje` -> `Planowanie` -> `plan` (z metrykami i `why`) + `notify`.
- **Przeplyw 2 (Proaktywnosc = 2 lub 17 wiadomosci):** `src/*` -> `Agent danych` (prog) -> `alert` -> `Monitor`:
  - jesli alert nie dotyczy planu/profilu lub biezacy tlok jest za >2h od zegara `now` -> **ignoruje** (`2` wiadomosci, brak spamu),
  - jesli dotyczy -> `monitor/replan` -> `Koordynator` zamraza odbyte punkty sprzed `max(now, reason.from)` (`fixed`) i uruchamia **ten sam pipeline** dla reszty dnia (`17` wiadomosci). Dla wielu stref tloku `Tlum` wysyla 1 zbiorczy alert `crowd_zone`.

## 4. Logika decyzyjna Wariantu A (bez LLM)
- **Wzor (Rekomendacje):** `ocena = waga_profilu * dopasowanie_pogody * (1 - tlok[h])`. Pod dachem `0.80`; w plenerze `outdoor_comfort[h]` (mzawka 35% -> `0.65` bez alertu, zimno 2 C -> `0.50` bez alertu, mroz <= -5 C -> `0.15` + alert `cold`, ulewa 95% -> `0.05` + alert `rain`); przy chlodzie plaza dostaje kare `x0.10-0.15`.
- **Algorytm zachlanny i reguly domenowe (Planowanie):**
  - zasieg: `Pieszo <= 3 km`, `Rower <= 8.5 km`, `Auto` bez limitu,
  - najgorsza godzina w trakcie wizyty (prog odciecia `MIN_SCORE = 0.15`), kara `-0.1` za 10 min dojscia,
  - **obiad (toggle):** max 1 pelna restauracja (`restaurant`) w oknie `wybrana_godzina +- 1.5h`,
  - **higiena gastronomii:** zakaz 2 miejsc `gastronomia` pod rzad (np. kawiarnia -> bar) + max 2 lzejcze bary/kawiarnie (`snack`) dziennie.

## 5. Weryfikacja, ograniczenia i most do Czesci 2 (LLM)
- **Weryfikacja:** deterministyczne, powtarzalne wyniki; metryki planu (`count`, `travel_min`, `indoor/outdoor`, `free_min`, `ms` - kilka-kilkanascie ms); przetestowane wszystkie scenariusze pogody (w tym zima/mroz i Open-Meteo), transportu, stref tloku i horyzontu 2h.
- **Znane ograniczenia (mowimy wprost):** algorytm zachlanny nie cofa decyzji (nie jest globalnie optymalny), `Rower` nie reaguje jeszcze na deszcz/mroz, brak timeoutu w Koordynatorze (jest w Wariancie B), bazowy tlok jest szacowany.
- **Most do Wariantu B (LLM):** zostaje Mosquitto, tematy, koperta, Koordynator, 3 agentow danych i caly panel HTML z mapa; podmieniamy 4 agentow (`Profil`, `Rekomendacje`, `Planowanie`, `Monitor`) na LangGraph + Python z fallbackiem do regul A. Kryteria porownania A vs B: naruszenia ograniczen, czas przejsc, czas odpowiedzi, koszt, powtarzalnosc, jakosc uzasadnien.
