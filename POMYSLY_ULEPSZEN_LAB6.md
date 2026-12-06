# SmartTour v1 (Lab 6) - pomysly na ulepszenia (efekt "wow" bez black-boxa)

Burza mozgow: co mozna dolozyc do tego, co juz mamy (`Lab6/smarttour-v1/` + cienki panel HTML), zeby projekt byl wyraznie bardziej imponujacy na obronie, ale nadal **prosty do wytlumaczenia** (zaden black-box).

Szacunki czasu zakladaja pisanie kodu z pomoca AI + krotkie testy.

---

## 1. Czy da sie podpiac mape? TAK - i to jest najlepszy "quick win"

Wszystkie 10 atrakcji (plus Festiwal na Olowiance) **juz maja w `flows.json` wspolrzedne `lat, lon` Gdanska**.
Wystarczy w `panel.html` dolozyc darmowa biblioteke **Leaflet.js + kafelki OpenStreetMap** (bez klucza API, bez zmian w Dockerze).

Co mapa daje w panelu:
- **Trasa planu dnia na zywo:** ponumerowane piny `1 -> 2 -> 3 -> 4 -> 5` polaczone linia, kolory pinow zgodne z osia czasu (pomaranczowy = plener, niebieski = pod dachem).
- **Wizualna zmiana przy przeplanowaniu:** klikasz `Deszcz od 12:00` -> Park Oliwski zmienia kolor na czerwony/przekreslony, a trasa na oczach prowadzacego przerysowuje sie przez Bazylike Mariacka.
- **Zdarzenia na mapie:** czerwony okrag przy tloku, ikona zakazu przy zamknietej atrakcji, gwiazdka przy festiwalu.
- **Zero psucia architektury:** mapa siedzi wylacznie w cienkim panelu HTML (Koordynator dorzuca tylko `lat, lon` do punktow planu). Ten sam widok zadziala pozniej z Wariantem B (LLM).
- **Uwaga na brak internetu w sali:** kafelki OSM wymagaja sieci (jesli nie ma sieci, mapa sie nie zaladuje, a reszta panelu - os czasu i karty - dziala normalnie; mozna tez wyswietlic prosty komunikat lub prosta siatke punktow offline).

---

## 2. Kategoria A: Szybkie strzaly (15-45 min) - najwiekszy zwrot z inwestycji

| Pomysl | Czas | Efekt | Co sie zmienia w kodzie i jak to wytlumaczyc |
|---|---|---|---|
| **1. Mapa Gdanska (Leaflet + OSM)** | 30-45 min | Bardzo duzy | `panel.html` + `lat, lon` w punktach planu z `Planowania`. Proste: Leaflet rysuje markery i linie miedzy kolejnymi punktami. |
| **2. "Dlaczego ta atrakcja?" (wytlumaczalnosc)** | 20-30 min | Duzy (pod prowadzacego) | Przy kazdej karcie planu mala linijka, np. `ocena 0.61 = profil 0.8 x pogoda 0.95 x (1 - tlok 0.2)`. Koordynator juz ma te liczby z `Rekomendacji`, trzeba je tylko przekazac do panelu. |
| **3. Przycisk "Prawdziwa pogoda (Open-Meteo)"** | 20-30 min | Duzy (argument architektoniczny) | 3 wbudowane bloki w Symulatorze (`http request -> function -> mqtt out` na `smarttour/src/weather`). Bez klucza API. Dowod, ze podmiana zrodla nie wymaga zmiany ani jednej linijki u 8 agentow. |
| **4. Suwaki wlasnego profilu w panelu** | 25-35 min | Sredni/Duzy | 6 suwakow wag (`historia`, `sztuka`, `natura`, `plaza`, `gastronomia`, `rozrywka`) + szybkie presety `Rodzina` i `Para`. Prowadzacy moze powiedziec "a dla kogos, kto lubi tylko sztuke i plaze?" - przesuwasz i plan sie przelicza. Zmiana w `Profil`: 3 linijki. |

---

## 3. Kategoria B: Srednie ulepszenia (45-90 min) - mocne na demo na zywo

| Pomysl | Czas | Efekt | Co sie zmienia i jak to wytlumaczyc |
|---|---|---|---|
| **5. Klikalne zdarzenia prosto na mapie** | 45-60 min | Bardzo duzy (interaktywnosc) | Klikasz dowolny z 10 pinow na mapie Gdanska -> wyskakuje okienko z 2 przyciskami: `Zatlocz (95%)` / `Zamknij atrakcje`. Prowadzacy moze sam wskazac palcem dowolny zabytek na mapie (nie tylko Zuraw i Hale). Symulator dostaje po prostu dynamiczne `id` atrakcji zamiast wpisanego na sztywno. |
| **6. Tryb "Slow-motion" ruchu agentow** | 45-60 min | Duzy (pod architekture) | Przelacznik `Animacja wolno` w panelu HTML. Zamiast 15 wiadomosci w 9 ms, panel odtwarza je z kolejki co 250 ms i podswietla po kolei lampki warstw (`Koordynator -> 3x Dane -> Tlum -> Rekomendacje -> Planowanie -> Plan`). Na projektorze widac "fale" komunikacji jak na filmie. Zero zmian w agentach! |
| **7. Zakladka "Porownaj z poprzednim" / "A vs B"** | 60-90 min | Duzy (przyszlosciowy) | Przycisk `Przypnij plan` w panelu: po lewej zostaje stary plan (np. pogodny albo Wariant A), po prawej nowy (np. po deszczu albo Wariant B z LLM) + tabela roznic w metrykach (przejscia, liczba punktow, czas w ms). |
| **8. Prawdziwe trasy ulicami (OSRM API)** | 60-90 min | Sredni | Zamiast prostych odcinkow na mapie rysuje realny ksztalt ulic Gdanska. Ladne, ale wymaga internetu i moze minimalnie rozjezdzac sie z czasem z wzoru `d * 1.3` w agencie `Tlum`. |

---

## 4. Kategoria C: Wieksze rozszerzenia (2-4+ h) - raczej po Lab 6 / na koniec semestru

| Pomysl | Czas | Efekt | Uwagi |
|---|---|---|---|
| **9. Symulacja wielu turystow (rozpraszanie ruchu w skali miasta)** | 2-3 h | Ogromny (cel miejski) | Przycisk `Symuluj 20 turystow`: kazdy kolejny lekko podbija oblozenie wybranych atrakcji w agencie `Tlum`, wiec nastepni turysci dostaja inne trasy. Na mapie / wykresie slupkowym widac, jak ruch rozklada sie rownomiernie po miescie zamiast tworzyc kolejki w 2 miejscach. Nadal 100% deterministyczne i latwe do wyjasnienia. |
| **10. Prawdziwe dane z Overpass (OSM) i GTFS ZTM** | 3-5 h | Niski w stosunku do ryzyka | Duzo czyszczenia danych, ryzyko awarii na sali, utrudnia powtarzalne porownanie A vs B. Lepiej zostawic jako punkt "kierunki rozwoju". |

---

## 5. Rekomendowany pakiet (najlepszy stosunek efektu do czasu)

Jesli masz ok. **1.5-2 godziny** przed Lab 6 i chcesz zrobic maksymalne wrazenie bez ryzyka zepsucia logiki:

1. **Mapa Gdanska (Leaflet) + klikalne `Zamknij` / `Zatlocz` na dowolnej atrakcji** (~60 min) -> z projektu "formularzowego" robi sie prawdziwa aplikacja miejska.
2. **"Dlaczego ta atrakcja?" (rozbicie wzoru przy karcie)** (~20 min) -> prowadzacy widzi wytlumaczalnosc decyzji w 2 sekundy.
3. **Tryb `Slow-motion` w panelu** (~30 min) **ALBO przycisk `Prawdziwa pogoda (Open-Meteo)`** (~25 min) -> oba sa genialne architektonicznie; `Slow-motion` dziala tez bez internetu w sali.

*Wszystkie 3 rzeczy nie zmieniaja ani jednej reguly decyzyjnej (16/16 scenariuszy nadal przechodzi bez zmian).*
