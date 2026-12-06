# SmartTour - plan prezentacji na Lab 6 (v2, 9 slajdow, stan finalny)

Skrocony plan do wklejenia do innego AI (np. Gemini / Google Slides) razem z `KONTEKST_PROJEKTU_DLA_AI.md`.
Pelny skrypt mowiony do czytania (w stylu `Prezentacja 1.md`) jest obok w `Scenariusz_Prezentacji_Lab6.md`.

---

## Co sie zmienilo wzgledem starej prezentacji z Lab 3

| Co bylo na Lab 3 | Co zmieniamy / dodajemy na Lab 6 |
|---|---|
| Koncept (10 atrakcji, brak UI, panel Debug) | **Skonczony system:** 72 realne miejsca w Gdansku, 2-tabowy panel HTML z mapa Leaflet i trasami ulicami OSRM |
| Tylko 2 sztywne profile i 1 tryb przejscia | **Customizacja 6 wag**, wybor transportu (**Pieszo / Rower / Auto**) z zasiegiem, wlasne godziny dnia, **reczny zegar `+30m/+1h`** |
| Prosty deszcz/upal z Symulatora | **Pogoda z nasileniem** (mzawka/deszcz/ulewa, chlod/zimno/mroz) + **prawdziwe API Open-Meteo** na tym samym temacie `src/weather` |
| Prosty tlok na 1 atrakcji | **Godzinowy tlok `od-do`**, **wiele stref tloku** (sprzezenie `src/events -> Tlum`), **horyzont `<= 2h`** w Monitorze |
| Brak regul gastronomii | **Reguly domenowe:** toggle obiadu (max 1 pelna restauracja w wybranej porze) + zakaz 2x gastro pod rzad |
| Opis podstaw (co to MQTT) | Nacisk na **architekture, uzasadnienie decyzji (Trade-offs), ograniczenia i most do Czesci 2 (LLM)** |

---

## Zalozenia i styl (bez "AI slop")
- **Format:** 16:9, **9 slajdow** (3 osoby x 3 slajdy), ok. **10 minut** + 3-4 min demo na zywo.
- **Czego NIE robic:** zadnych etykiet `Slajd 3/9 · Os. 2` w naroznikach, zadnych sztucznych dolnych paskow podsumowania ("KLUCZOWY WNIOSEK", "ZARAZ NA ZYWO: DEMO"), zero kodu JS na slajdach.
- **Kolory warstw:** **Dane = niebieski**, **Decyzje = zielony**, **Sterowanie = pomaranczowy**, **Broker / Otoczenie = szary lub granat**.

---

## Podzial (3 osoby x 3 slajdy)
- **Osoba 1 (slajdy 1-3, ~3:15):** cel i zakres skonczonej Czesci 1, architektura 3-warstwowa (8 agentow + cienki UI + 3 API), kontrakt MQTT i wzorce komunikacji.
- **Osoba 2 (slajdy 4-6, ~3:30):** pipeline planowania (15 wiadomosci), proaktywnosc i inteligentny Monitor (horyzont 2h, strefy tloku, brak spamu), logika decyzyjna bez LLM (wzor, zima/nasilenie, reguly domenowe).
- **Osoba 3 (slajdy 7-9, ~3:15 + demo):** decyzje architektoniczne (Trade-offs), weryfikacja i znane ograniczenia, most do Czesci 2 (LLM) -> przejscie ustne do demo na zywo.

---

## Plan 9 slajdow (cel, tresc i typ wizualizacji)

### Slajd 1 - Tytul i skonczona Czesc 1
- **Cel:** szybkie osadzenie tematu i skali gotowego systemu.
- **Tresc:** SmartTour (Gdansk) - Czesc 1 (Wariant A, bez LLM). Jedno zdanie: uklada plan dnia pod profil, transport, pogode i tlok, a po zmianie warunkow sam go poprawia i rozprasza ruch. Ramka z przykladowym powiadomieniem. Krotkie liczby: 8 agentow, 72 miejsca w Gdansku, 3 darmowe API (Open-Meteo, OSRM, OSM). Stos: Node-RED + Mosquitto, sklad zespolu.

### Slajd 2 - Architektura 3-warstwowa i 8 agentow
- **Cel:** pokazac dekompozycje i luzne powiazanie przez MQTT.
- **Wizualizacja:** glowny schemat blokowy: Otoczenie (`Panel HTML 2 taby + Leaflet/OSRM`, `Symulator + Open-Meteo`) <-> **Broker MQTT (Mosquitto)** <-> 3 warstwy (`Sterowanie`: Koordynator, Monitor; `Decyzje`: Rekomendacje, Planowanie; `Dane`: Profil, Pogoda, Atrakcje, Tlum i Transport).
- **Punkty:** 1 zakladka Node-RED = 1 agent z wlasnym stanem; cienki klient UI na osobnym polaczeniu `smarttour/#`; gotowosc na podmiane agentow na LLM.

### Slajd 3 - Komunikacja MQTT, kontrakt i zewnetrzne API
- **Cel:** pokazac 2 wzorce na jednej szynie i dlaczego podpiecie Open-Meteo nie ruszylo zadnego agenta.
- **Wizualizacja:** zestawienie tematow (Request/Response z `correlation_id`, Event-Driven `*/alert` -> `replan`, interfejs `user/u1/{request,plan,notify,clock}`, surowe `src/*` bez koperty) + 5 pol koperty JSON (`from`, `to`, `type`, `correlation_id`, `payload`).
- **Akcent:** `src/weather` przyjmuje zarowno Symulator, jak i prawdziwe Open-Meteo; `src/events` czytaja niezaleznie `Atrakcje` (wydarzenia) i `Tlum` (strefy tloku).

### Slajd 4 - Orkiestracja: pipeline planowania (15 wiadomosci)
- **Cel:** pokazac stala, przewidywalna kolejnosc krokow.
- **Wizualizacja:** schemat przeplywu: `Uzytkownik / Monitor` -> `Koordynator (run-X)` -> Krok 1 rownolegle (`Profil || Pogoda || Atrakcje`) -> `Tlum i Transport` (godzinowy tlok + czasy przejsc + bufor) -> `Rekomendacje` -> `Planowanie` -> `plan + metryki + why + notify`.

### Slajd 5 - Proaktywnosc: petla zdarzen, horyzont 2h i strefy tloku
- **Cel:** pokazac kontekstowa proaktywnosc bez spamu i reuzycie tego samego pipeline'u.
- **Wizualizacja:** schemat decyzyjny (`src/*` -> `Agent danych` -> `alert` -> **Monitor** -> `NIE: cisza, 2 wiad.` vs `TAK: replan z fixed -> ten sam pipeline, 17 wiad.`) + krotka tabela warunkow reakcji (zla pogoda w tym mroz, pogoda plazowa, zamkniecie, wydarzenie z progiem profilu >=0.6, tlok z oknem `od-do` lub horyzontem `<= 2h` od zegara `now`, zbiorczy alert `crowd_zone` dla wielu stref).

### Slajd 6 - Logika decyzyjna bez LLM (wzor + reguly domenowe)
- **Cel:** pokazac wytlumaczalnosc decyzji (baseline pod LLM).
- **Wizualizacja:** 3 bloki (Dane / Rekomendacje / Planowanie):
  - **Dane:** ciagla skala pogody (mzawka 35% bez alertu vs ulewa 95%; zima 2 C -> 0.50 + kara plazy vs mroz <= -5 C -> alert `cold`); transport (`Pieszo <=3 km`, `Rower <=8.5 km`, `Auto` + bufor `+5 min`).
  - **Rekomendacje:** `ocena = waga * pogoda * (1 - tlok[h])` (rozpraszanie ruchu wbudowane we wzor, rozbicie `why` widoczne na kazdej karcie).
  - **Planowanie:** zachlanny z najgorsza godzina wizyty (`MIN_SCORE = 0.15`) + reguly domenowe: max 1 pelny obiad ok. wybranej godziny (`+-1.5h`), zakaz 2x `gastronomia` pod rzad, max 2 `snack`/bary dziennie.

### Slajd 7 - Kluczowe decyzje architektoniczne (Trade-offs)
- **Cel:** obrona wyborow projektowych (sama czysta tabela, bez dolnego paska).
- **Wizualizacja:** tabela `Obszar | Rozwiazanie | Alternatywa | Uzasadnienie`:
  - Kontrakt MQTT: wspolna koperta JSON + surowe `src/*` vs rozne formaty / bezposrednie wywolania -> luzne powiazanie i podmiana agentow.
  - Orkiestracja: staly pipeline vs pelna choreografia -> przewidywalnosc, latwa diagnostyka.
  - Proaktywnosc: Monitor z horyzontem 2h + ten sam pipeline vs osobny algorytm / Plan B z gory -> mniej kodu, brak spamu.
  - Planowanie: zachlanny z regulami vs solver TSP/ILP -> kilka-kilkanascie ms, wytlumaczalny baseline.
  - Czas: reczny zegar `+30m/+1h` vs zegar w czasie rzeczywistym -> pelna kontrola i 100% powtarzalnosci testow.
  - Dane i UI: 72 realne miejsca wpisane na sztywno (hardcoded) + Open-Meteo + cienki panel HTML (Leaflet/OSRM z fallbackiem) vs dane z Overpass/GTFS i ciezki dashboard.
- **Tylko ustnie:** swiadomy koszt (brak globalnej optymalnosci, 1 Koordynator -> skalowanie po `user_id`).

### Slajd 8 - Weryfikacja, metryki i znane ograniczenia
- **Cel:** pokazac, ze system jest zmierzony i zespol zna jego granice.
- **Wizualizacja:** zwiezle zestawienie kluczowych testow (Rodzina vs Para, Pieszo vs Auto, Zima 2 C vs Mroz -8 C, Mzawka vs Ulewa, Tlok o 10:00 dla punktu 16:30 vs okno 15-18, Strefa 350 m, Obiad vs bez obiadu) + metryki (`count`, `travel_min`, `indoor/outdoor`, `free_min`, czas `~5-20 ms`) + 4 znane ograniczenia powiedziane wprost (zachlanny nie cofa decyzji, Rower niezalezny od pogody, brak timeoutu w Koordynatorze, bazowy tlok szacowany).

### Slajd 9 - Most do Czesci 2 (Wariant B - LLM)
- **Cel:** pokazac, co zostaje nietkniete przy przejsciu na LLM (bez dolnego paska o demo).
- **Wizualizacja:** "Zostaje bez zmian" (Mosquitto, tematy, koperta, Koordynator, 3 agentow danych, 72 miejsca, Open-Meteo, caly 2-tabowy panel z mapa) vs "Podmieniamy na LLM (LangGraph + Python)" (`Profil`, `Rekomendacje`, `Planowanie`, `Monitor` z fallbackiem do regul A) + kryteria benchmarku A vs B (naruszenia ograniczen, czas przejsc, czas odpowiedzi, koszt, powtarzalnosc, jakosc uzasadnien).
- **Ustnie:** naturalne przejscie do 3-4 min pokazu na zywo.
