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
- **Osoba 3 (slajdy 7-9, ~3:15 + demo):** jak system podejmuje decyzje w praktyce na liczbach (pojedynek 2 miejsc), konkretny slad komunikacji MQTT w trakcie dnia (deszcz o 11:30) oraz porownanie 3 realnych planow dla tej samej pogody -> przejscie ustne do demo na zywo.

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
  - **Dane:** ciagla skala pogody (mzawka 35% bez alertu vs deszcz/ulewa 85%; zima 2 C -> 0.50 + kara plazy vs mroz <= -5 C -> alert `cold`); transport (`Pieszo <=3 km`, `Rower <=8.5 km`, `Auto` + bufor `+5 min`).
  - **Rekomendacje:** `ocena = waga * pogoda * (1 - tlok[h])` (rozpraszanie ruchu wbudowane we wzor, rozbicie `why` widoczne na kazdej karcie).
  - **Planowanie:** zachlanny z najgorsza godzina wizyty (`MIN_SCORE = 0.15`) + reguly domenowe: max 1 pelny obiad ok. wybranej godziny (`+-1.5h`) + max 1 przekaska/kawiarnia dziennie, nigdy 2x `gastronomia` pod rzad.

### Slajd 7 - Jedna decyzja na liczbach (pojedynek 2 miejsc o 14:00)
- **Cel:** przetlumaczyc wzor ze Slajdu 6 na konkretny, czytelny rachunek (styl `JAK_DZIALA`).
- **Wizualizacja:** porownanie `Plaza Brzezno` (plener) vs `Muzeum II WS` (pod dachem) o `14:00` w 3 warunkach pogody:
  - **Slonecznie (`20 C`, `5%` deszczu):** Plaza wygrywa (`0.7 * 0.95 * (1 - 0.25) = 0.50`; w pogodzie plazowej `27 C` dostaje `1.00`) z Muzeum (`0.36`).
  - **Mzawka (`35%`):** komfort pleneru spada tylko do `0.65`, prog alertu `60%` nieprzekroczony -> **Monitor milczy (`1` wiadomosc), plan bez zmian**.
  - **Deszcz / Ulewa (`85%`):** komfort pleneru spada do `0.15` -> ocena Plazy spada do **`0.08`** (ponizej `MIN_SCORE = 0.15`) -> **Monitor podmienia punkt na Muzeum (`17` wiadomosci)**, a poranek zostaje zamrozony.

### Slajd 8 - Z zycia brokera MQTT: typowa reakcja w trakcie dnia (deszcz o 11:30)
- **Cel:** pokazac prawdziwy slad komunikacji miedzy agentami na najbardziej codziennym scenariuszu.
- **Wizualizacja:** 5-krokowy przeplyw wiadomosci z realnymi nazwami tematow i skrocona koperta JSON (to samo klikniemy na zywo w `Ruch MQTT`):
  1. **Zegar `11:30`:** poranny punkt jest juz odbyty -> **zamrozony (`fixed`)**.
  2. **`smarttour/src/weather`** (surowy JSON): wpada deszcz `85%` od `12:00`.
  3. **`Pogoda` -> `smarttour/weather/alert`:** `{ from: "weather", to: "monitor", type: "alert", payload: { alert: "rain", from: "12:00", to: "23:00" } }`.
  4. **`Monitor` -> `smarttour/monitor/replan`:** widzi punkt plenerowy po `12:00`, wysyla prosbe o przeliczenie od `12:00`.
  5. **`Koordynator` -> `plan` + `notify`:** zostawia punkt sprzed `12:00`, puszcza pipeline `15` wiadomosci dla reszty dnia i aktualizuje plan na mapie.

### Slajd 9 - Jeden dzien, 3 rozne plany (jak profil i transport zmieniaja trase)
- **Cel:** pokazac na realnych wynikach aplikacji, ze 72 miejsca, 6 wag i 3 tryby transportu generuja zupelnie inne dni dla tej samej slonecznej pogody (`20 C`, `10:00-18:00`).
- **Wizualizacja:** 3 kafelki obok siebie z prawdziwymi trasami z aplikacji:
  - **`Rodzina · Pieszo` (`<= 3 km`, Srodmiescie):** `7 pkt` (`5` dach / `2` plener, `80 min` przejsc) - Spichlerz Blekitny Baranek, Bastion Zubr, Restauracja Gdanska (obiad), Dom Uphagena, Dlugi Targ, Bazylika Mariacka, Kosciol sw. Katarzyny.
  - **`Para · Pieszo` (`<= 3 km`, Srodmiescie + Stocznia):** `6 pkt` (`2` dach / `4` plener, `75 min` przejsc) - Filharmonia Baltycka, AmberSky, Restauracja Mercato (obiad), Zuraw M3, Ulica Elektrykow, 100cznia (przekaska).
  - **`Para · Auto` (bez limitu zasiegu, caly Gdansk):** `7 pkt` (`2` dach / `5` plener, `85 min` przejsc, `0 min` wolnego) - od Srodmiescia i Stoczni az po **Szlak Murali na Zaspie** na koniec dnia.
- **Ustnie:** naturalne przejscie do 3-4 min pokazu na zywo w przegladarce.
