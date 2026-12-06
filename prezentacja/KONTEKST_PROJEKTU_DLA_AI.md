# SmartTour - skrocony kontekst projektu (dla AI)

Wklej ten plik razem z `PLAN_PREZENTACJI_V2.md` do generatora prezentacji (np. Gemini / Google Slides). Zawiera wszystkie twarde fakty o projekcie bez zbednej historii.

---

## 1. O projekcie
- **Temat:** SmartTour - wieloagentowy system inteligentnej turystyki dla Gdanska (przedmiot: Systemy Inteligentne, zespol 3-osobowy).
- **Cel:** system uklada plan dnia (10:00-18:00) na podstawie preferencji uzytkownika, prognozy pogody i tloku. Gdy warunki w miescie sie zmienia (deszcz, upal, smog, wiatr, tlok, zamkniecie atrakcji, nowe wydarzenie), **sam przeplanowuje reszte dnia** i wysyla powiadomienie (np. *"O 12:00 zacznie padac. Zamiast: Park Oliwski. Proponuje: Bazylika Mariacka (15:30)."*).
- **Efekt dla miasta:** rozpraszanie ruchu turystycznego poza przeciazone miejsca.
- **Dwa warianty na tej samej architekturze:**
  - **Wariant A (Czesc 1 - skonczony, temat tej prezentacji):** klasyczny, deterministyczny (reguly, wzor oceny, algorytm zachlanny, bez LLM).
  - **Wariant B (Czesc 2 - w toku):** podmiana wybranych agentow na modele LLM (LangGraph + Python) na tych samych tematach MQTT, z porownaniem A vs B na tych samych scenariuszach.

## 2. Architektura i stos technologiczny
- **Narzedia:** Node-RED + broker MQTT (Mosquitto), uruchamiane w Dockerze (`docker compose up`), **zero zewnetrznych paczek Node-RED**.
- **Zasada:** 1 zakladka Node-RED = 1 agent (`mqtt in -> function -> mqtt out`) z wlasnym stanem lokalnym. Brak bezposrednich polaczen miedzy agentami - cala komunikacja idzie przez Mosquitto (luzne powiazanie).
- **8 agentow w 3 warstwach** (kolory warstw spojne z panelem demo):
  - **Dane (niebieski):** `Profil` (2 profile jako wagi 0-1: `rodzina` lubi historie 0.8; `para` lubi rozrywke 0.9, plaze 0.8, gastronomie 0.8, sztuke 0.7), `Pogoda` (ocena komfortu pleneru 0-1 na 24h + alerty), `Atrakcje` (10 atrakcji Gdanska z godzinami otwarcia, wspolrzednymi i flaga plener/pod dachem + zamkniecia i wydarzenia), `Tlum i Transport` (oblozenie 0-1 + szacowanie czasu przejscia z odleglosci `x1.3`: pieszo <=2.5 km, dalej komunikacja).
  - **Decyzje (zielony):** `Rekomendacje` (ranking godzinowy atrakcji), `Planowanie` (ukladanie harmonogramu).
  - **Sterowanie (pomaranczowy):** `Koordynator` (staly pipeline + agregacja + publikacja planu i metryk), `Monitor` (agent proaktywny filtrujacy alerty).
- **3 elementy otoczenia (nie sa agentami):** `Uzytkownik` (wysyla prosbe, odbiera plan i powiadomienie), `Symulator` (udaje zewnetrzne API), `Panel (UI)` (cienki klient HTML pod `http://localhost:1880/smarttour` na WebSocket + osobnym polaczeniu MQTT `smarttour/#`, zero logiki - zadziala tez z Wariantem B).

## 3. Komunikacja MQTT i kontrakt
- **Wspolna koperta JSON:** `{ from, to, type, correlation_id, payload }`, gdzie `type` to `request | response | alert | replan | plan | notify`.
- **Dwa wzorce na jednej szynie:**
  1. **Request / Response:** `smarttour/agent/{nazwa}/req` i `/res` (Koordynator wiaze odpowiedzi po `correlation_id`, zeby stare i nowe przebiegi sie nie mieszaly).
  2. **Publish / Subscribe (Event-Driven):** `smarttour/{weather,crowd,attractions}/alert` -> `Monitor` -> `smarttour/monitor/replan` -> `Koordynator`.
- **Interfejs i surowe zrodla:** `smarttour/user/u1/{request,plan,notify}` oraz surowe `smarttour/src/{weather,crowd,closures,events}` bez koperty (format zblizony do Open-Meteo, gotowy na podpiecie prawdziwego API bez zmian w agentach).
- **Wazny detal:** podglad `smarttour/#` uzywa osobnego polaczenia z brokerem, bo wspolne polaczenie z agentami dublowaloby wiadomosci.

## 4. Dwa glowne przeplywy
1. **Planowanie na zadanie (15 wiadomosci):**
   `Uzytkownik` -> `Koordynator` -> **Krok 1 rownolegle:** (`Profil || Pogoda || Atrakcje`) -> **Krok 2:** `Tlum i Transport` -> **Krok 3:** `Rekomendacje` -> **Krok 4:** `Planowanie` -> **Krok 5:** `plan` (z metrykami) + `notify`.
2. **Proaktywnosc po zmianie w swiecie (2 lub 17 wiadomosci):**
   `Symulator (src/*)` -> `Agent danych` sprawdza prog -> wysyla `alert` -> `Monitor` sprawdza zapamietany plan i profil:
   - jesli alert nie dotyczy planu/profilu -> **ignoruje** (2 wiadomosci, brak spamu),
   - jesli dotyczy -> wysyla `replan` (powod, od kiedy, punkty do wymiany) -> `Koordynator` zamraza punkty sprzed zmiany (`fixed`) i uruchamia **ten sam pipeline** dla reszty dnia (17 wiadomosci).

## 5. Logika decyzyjna Wariantu A (bez LLM)
- **Progi alertow:** deszcz >= 60%, upal >= 30 C, smog PM10 >= 100, wiatr >= 50 km/h, pogoda plazowa (24-30 C, opady < 20%), tlok >= 0.85, zamkniecie atrakcji, nowe wydarzenie (Monitor reaguje gdy waga kategorii w profilu >= 0.6).
- **Wzor oceny (Rekomendacje):** `ocena = waga_profilu * dopasowanie_pogody * (1 - tlok)`. Pod dachem dopasowanie stale `0.8`, w plenerze komfort pogodowy, przy pogodzie plazowej plaza = `1.0`. Skladnik `(1 - tlok)` stale rozprasza ruch bez potrzeby alertu.
  - Przyklad (Rodzina, waga historii 0.8): Westerplatte w sloncu `0.61` vs w deszczu `0.10`, ECS pod dachem `0.51`.
- **Algorytm zachlanny (Planowanie):** zachowuje `fixed`, krok po kroku wybiera najlepsza wykonalna atrakcje w oknach otwarcia; ocena wizyty = **najgorsza godzina** w jej trakcie (chroni przed wejsciem w deszcz); kara `-0.1` za kazde 10 min dojscia; prog odciecia `< 0.15`.

## 6. Weryfikacja, metryki i znane ograniczenia
- **Weryfikacja:** 16/16 scenariuszy (8 zdarzen x 2 profile) zweryfikowanych automatycznie, 100% powtarzalnosci. Kluczowe kontrasty: `Deszcz 12:00` dla Pary zostawia Plaze 10:00-12:00 i zamienia Park Oliwski na Bazylike Mariacka; `Festiwal 14:00-18:00` wchodzi do planu Pary o 14:20, a dla Rodziny jest ignorowany (filtr profilu).
- **Metryki planu (zwracane przez Koordynatora):** liczba punktow, laczny czas przejsc, pod dachem/plener, wolny czas, czas planowania (kilka ms).
- **Znane ograniczenia (mowimy wprost):** algorytm zachlanny nie cofa decyzji (np. Rodzina po deszczu konczy o 16:30), pogoda plazowa daje plazy ocene 1.0 niezaleznie od profilu, tylko 2 sztywne profile, dane symulowane, brak timeoutu w Koordynatorze (w Wariancie B timeout i fallback sa juz zaimplementowane).

## 7. Most do Czesci 2 (Wariant B - LLM)
- **Zostaje bez zmian:** Mosquitto, tematy `smarttour/...`, koperta JSON, Koordynator, 3 agentow danych (`Pogoda`, `Atrakcje`, `Tlum`), cienki panel HTML, 16 scenariuszy testowych.
- **Podmieniamy na LLM (LangGraph + Python):** `Profil` (jezyk naturalny), `Rekomendacje` (oceny + uzasadnienia), `Planowanie` (kolejnosc dnia), `Monitor` (decyzja i naturalny komunikat) - kazdy z fallbackiem do regul Wariantu A.
- **Kryteria porownania A vs B:** naruszenia ograniczen, laczny czas przejsc, czas odpowiedzi, koszt wywolan, powtarzalnosc, jakosc uzasadnien.
