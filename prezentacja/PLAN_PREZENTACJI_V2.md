# SmartTour - plan prezentacji na Lab 6 (v2, 9 slajdow)

Skrocony plan do wklejenia do innego AI (np. Gemini / Google Slides) razem z kontekstem projektu (`PROJECT_CONTEXT.md` lub `JAK_DZIALA_SMARTTOUR_V1.md`).
Celowo nie narzuca sztywnego ukladu ("co po lewej, co po prawej") - podaje **cel, tresc i typ wizualizacji** dla kazdego slajdu, zeby generator mogl dobrac najlepszy, czysty layout.

---

## 1. Zalozenia i styl (jak uniknac "AI slop")

- **Format:** 16:9, **9 slajdow** (3 osoby x 3 slajdy), ok. **10 minut** mowienia 
- **Odbiorca:** prowadzacy przedmiot Systemy Inteligentne - ceni **architekture, schematy blokowe, przeplyw komunikatow i uzasadnienie decyzji (dlaczego tak)**, nie potrzebuje fragmentow kodu na slajdach.
- **Czego NIE robic:**
  - zadnych etykiet typu `Slajd 3/9 · Os. 2` w naroznikach (ewentualnie dyskretny sam numer strony),
  - zadnych doklejanych na sile dolnych paskow podsumowania ("KLUCZOWY WNIOSEK:", "ZARAZ NA ZYWO: DEMO..."),
  - zadnych scian tekstu ani kodu JavaScript,
  - zadnego slajdu o "historii laboratoriow Lab 1 -> Lab 6".
- **Co robic:**
  - duzo swiatla, max 1 glowna mysl lub 1 schemat na slajd, krotkie hasla zamiast pelnych zdan,
  - spojne kolory warstw na schematach (zgodne z naszym panelem HTML): **Dane = niebieski**, **Decyzje = zielony**, **Sterowanie = pomaranczowy**, **Broker / Otoczenie = szary lub granat**.

---

## 2. Podzial na 3 osoby

- **Osoba 1 (slajdy 1-3, ~3:15):** cel projektu, architektura 3-warstwowa, komunikacja MQTT.
- **Osoba 2 (slajdy 4-6, ~3:30):** pipeline planowania, proaktywnosc i Monitor, logika decyzyjna bez LLM.
- **Osoba 3 (slajdy 7-9, ~3:15 + demo):** decyzje architektoniczne (trade-offs), weryfikacja i ograniczenia, most do Czesci 2 (LLM) -> przejscie ustne do demo.

*(Alternatywa 9-slajdowa, jesli wolisz mocniejszy wstep domenowy: dodac jako Slajd 2 "Model danych i ograniczenia: wejscie -> ograniczenia -> wyjscie", a wtedy slajdy 8 i 9 polaczyc w jeden koncowy slajd.)*

---

## 3. Plan slajdow (co ma byc na kazdym slajdzie)

### Slajd 1 - Tytul i cel projektu
- **Cel:** szybkie osadzenie tematu i pokazanie, ze Czesc 1 jest skonczona.
- **Tresc:**
  - SmartTour - wieloagentowy system planu dnia w miescie (Gdansk), Czesc 1 (Wariant A, bez LLM).
  - Jedno zdanie: uklada plan pod profil, pogode i tlok, a po zmianie warunkow sam go poprawia i rozprasza ruch.
  - Przykladowe powiadomienie: *"O 12:00 zacznie padac. Zamiast: Park Oliwski. Proponuje: Bazylika Mariacka (15:30)."*
  - Stos technologiczny: Node-RED + MQTT (Mosquitto), sklad zespolu.
- **Ustnie (0:45):** Czesc 1 dziala i jest zweryfikowana. Pokazemy architekture, kluczowe decyzje, ograniczenia i krotkie demo na zywo.

### Slajd 2 - Architektura 3-warstwowa i 8 agentow
- **Cel:** pokazac dekompozycje systemu i brak bezposrednich powiazan miedzy agentami.
- **Wizualizacja:** glowny schemat blokowy: Otoczenie (`Uzytkownik / Panel HTML`, `Symulator zrodel`) <-> **Broker MQTT (Mosquitto)** <-> 3 warstwy agentow:
  - **Sterowanie:** Koordynator, Monitor
  - **Decyzje:** Rekomendacje, Planowanie
  - **Dane:** Profil, Pogoda, Atrakcje, Tlum i Transport
- **Kluczowe punkty:** 1 zakladka Node-RED = 1 agent z wlasnym stanem; cala komunikacja przez broker; latwa podmiana pojedynczych agentow na LLM w Czesci 2.
- **Ustnie (1:20):** Dlaczego podzial na 3 warstwy i dlaczego luźne powiazanie przez MQTT jest fundamentem pod Czesc 2.

### Slajd 3 - Komunikacja MQTT i kontrakt danych
- **Cel:** pokazac, jak na jednej szynie dzialaja dwa wzorce komunikacji i wspolny format wiadomosci.
- **Wizualizacja:** zwiezle zestawienie tematow/wzorcow + schemat 5 pol wspolnej koperty JSON (bez kodu):
  - Request/Response (`agent/{nazwa}/req`, `/res` z `correlation_id`)
  - Publish/Subscribe (`{zrodlo}/alert`, `monitor/replan`)
  - Interfejs uzytkownika (`user/u1/request`, `/plan`, `/notify`)
  - Surowe zrodla bez koperty (`src/weather`, `crowd`, `closures`, `events`)
  - Koperta: `from`, `to`, `type`, `correlation_id`, `payload`.
- **Ustnie (1:10):** Po co jest `correlation_id`, dlaczego `src/*` sa bez koperty (gotowosc na prawdziwe API, np. Open-Meteo, bez zmian u agentow) i dlaczego podglad `smarttour/#` ma osobne polaczenie z brokerem.

### Slajd 4 - Orkiestracja: pipeline planowania (15 wiadomosci)
- **Cel:** pokazac dokladna kolejnosc krokow od zadania do gotowego planu.
- **Wizualizacja:** schemat przeplywu / sekwencji:
  `Uzytkownik lub Monitor` -> `Koordynator (run-X)` -> **Krok 1 rownolegle:** `Profil || Pogoda || Atrakcje` -> **Krok 2:** `Tlum i Transport` -> **Krok 3:** `Rekomendacje` -> **Krok 4:** `Planowanie` -> **Krok 5:** `plan + notify + metryki`.
- **Kluczowe punkty:** krok 1 rownolegly (dane niezalezne), dalsze sekwencyjne (zaleznosc danych), zawsze 15 wiadomosci.
- **Ustnie (1:10):** Przewidywalnosc, latwe debugowanie i uczciwy pomiar czasu wykonania.

### Slajd 5 - Proaktywnosc: petla zdarzen i rola Monitora
- **Cel:** pokazac, ze proaktywnosc nie wymaga osobnego algorytmu i potrafi filtrowac szum.
- **Wizualizacja:** schemat decyzyjny petli + krotka tabela 8 dzialan proaktywnych:
  - Petla: `src/*` -> `Agent danych (prog)` -> `*/alert` -> **Monitor (czy dotyczy planu lub profilu?)** -> `NIE`: ignoruje (brak spamu, 2 wiadomosci) vs `TAK`: `monitor/replan` (zamrozone punkty sprzed zmiany) -> `Koordynator` (ten sam pipeline dla reszty dnia, 17 wiadomosci).
  - 8 zdarzen: Pogoda (deszcz, upal, smog, wiatr, pogoda plazowa), Tlum (>=85%), Atrakcje (zamkniecie, nowe wydarzenie z progiem wagi >=0.6) + stale rozpraszanie ruchu `(1 - tlok)`.
- **Ustnie (1:20):** Planowanie na zadanie i przeplanowanie to ten sam pipeline; kluczowa rola Monitora jako filtra kontekstowego (festiwal dla Pary vs cisza dla Rodziny).

### Slajd 6 - Logika decyzyjna bez LLM
- **Cel:** pokazac, ze decyzje sa proste, jawne i wytlumaczalne (ucziwy baseline pod porownanie z LLM).
- **Wizualizacja:** 3 czytelne bloki (Dane / Rekomendacje / Planowanie) + jeden krotki przyklad liczbowy:
  - **Dane:** progi alertow (opady >=60%, temp >=30 C, PM10 >=100, wiatr >=50 km/h, tlok >=0.85) + szacowanie czasu przejscia z odleglosci (`x1.3`, pieszo <=2.5 km, dalej komunikacja).
  - **Rekomendacje:** `ocena = waga_profilu * pogoda * (1 - tlok)` (pod dachem 0.8; pogoda plazowa -> plaza 1.0).
  - **Planowanie (zachlanny):** zachowuje `fixed`, wybiera najlepsza wykonalna atrakcje; ocena wizyty = najgorsza godzina w trakcie; kara `-0.1` za 10 min dojscia; prog `<0.15`.
  - Przyklad: Westerplatte w sloncu `0.61` vs w deszczu `0.10`, ECS pod dachem `0.51`.
- **Ustnie (1:00):** Jak dzialaja te 3 mechanizmy i dlaczego "najgorsza godzina w trakcie wizyty" chroni przed zahaczeniem o deszcz.

### Slajd 7 - Kluczowe decyzje architektoniczne (Trade-offs)
- **Cel:** obrona wyborow projektowych - dlaczego tak, a nie bardziej zlozenie.
- **Wizualizacja:** sama czysta, czytelna tabela (Obszar | Nasz wybor | Odrzucona alternatywa | Uzasadnienie), bez dolnego paska:
  - Komunikacja: MQTT + koperta vs REST / wywolania wprost -> luzne powiazanie i podmiana agentow.
  - Orkiestracja: staly pipeline vs pelna choreografia -> przewidywalnosc, latwa diagnostyka.
  - Proaktywnosc: Monitor + ten sam pipeline vs osobny algorytm / Plan B z gory -> mniej kodu, brak spamu.
  - Planowanie: algorytm zachlanny vs solver (TSP / ILP) -> 10 atrakcji, kilka ms, wytlumaczalny baseline.
  - Czas symulacji: zdarzenia z godzina vs zegar w tle -> 100% powtarzalnosci w testach i demo.
  - Zrodla i UI: surowe `src/*` + cienki panel HTML na MQTT vs dane w kodzie i ciezki dashboard -> zero paczek, gotowosc pod API i Wariant B.
- **Ustnie (1:15):** Omowienie 2-3 najwazniejszych wyborow + **tylko ustnie (nie pisac na slajdzie)**: swiadomy koszt - brak globalnej optymalnosci i 1 Koordynator (w skali miasta wiele bezstanowych instancji partycjonowanych po `user_id` w temacie MQTT).

### Slajd 8 - Weryfikacja i znane ograniczenia Wariantu A
- **Cel:** udowodnic, ze system dziala powtarzalnie i pokazac dojrzalosc inzynierska (swiadomosc ograniczen).
- **Wizualizacja:** zwiezla tabela wynikow (Rodzina vs Para) + krotka lista metryk i ograniczen:
  - **16/16 scenariuszy** (8 zdarzen x 2 profile) sprawdzonych automatycznie, 100% powtarzalnosci:
    - Deszcz / smog / wiatr 12:00: Rodzina (wypada Dlugi Targ) | Para (Park -> Bazylika)
    - Upal 12:00-16:00: Rodzina (Dlugi Targ 16:40) | Para (plener po 16:00)
    - Pogoda plazowa 13:00: Rodzina (Plaza + Park po poludniu) | Para (bez zmian)
    - Tlok w Hali / zamkniety Zuraw: punkt wypada lub zamiana (Hala -> Dlugi Targ)
    - Festiwal 14:00-18:00: Rodzina (bez zmian - filtr) | Para (Festiwal o 14:20)
  - Zbierane metryki planu: liczba punktow, czas przejsc, pod dachem/plener, wolny czas, czas liczenia (kilka ms).
  - **Znane ograniczenia (wprost):** zachlanny nie cofa decyzji (mozliwe luki pod koniec dnia, np. Rodzina po deszczu konczy o 16:30), pogoda plazowa daje plazy 1.0 niezaleznie od profilu, 2 sztywne profile i dane symulowane, brak timeoutu w Koordynatorze.
- **Ustnie (1:00):** Wariant A jest kompletny i zmierzony, a jego ograniczenia to dokladnie te miejsca, gdzie ciekawie bedzie sprawdzic LLM.

### Slajd 9 - Most do Czesci 2 (Wariant B - LLM)
- **Cel:** pokazac, jak czysta architektura Czesci 1 pozwala podmienic modul decyzyjny na LLM i porownac oba warianty.
- **Wizualizacja:** czytelne rozdzielenie "Co zostaje bez zmian" vs "Co podmieniamy na LLM" + kryteria porownania A vs B (bez dolnego paska o demo):
  - **Zostaje bez zmian:** broker Mosquitto, tematy `smarttour/...`, koperta JSON, Koordynator, 3 agentow danych, cienki panel HTML, 16 scenariuszy testowych.
  - **Podmieniamy na LLM (LangGraph + Python):** Profil (preferencje z jezyka naturalnego), Rekomendacje (oceny + uzasadnienia), Planowanie (sensowna kolejnosc dnia), Monitor (decyzja i naturalny komunikat) - kazdy z fallbackiem do regul z Wariantu A.
  - **Kryteria benchmarku A vs B:** naruszenia ograniczen, laczny czas przejsc, czas odpowiedzi, koszt wywolan, powtarzalnosc, jakosc uzasadnien.
- **Ustnie (1:00):** Krotkie podsumowanie i naturalne przejscie do pokazu: *"Teraz pokazemy, jak Wariant A dziala na zywo"* -> przelaczenie okna na `http://localhost:1880/smarttour`.
