# SmartTour - Lab 6: analiza i plan domkniecia Czesci 1 (wariant A, bez LLM)

Cel na Lab 6:
1. **Prezentacja (~10 min)**: skonczona Czesc 1, architektura, schematy blokowe, uzasadnienie decyzji. Malo kodu.
2. **Krotkie demo na zywo (3-4 min)**: dzialajacy system, bez komplikacji.

Baza: `Lab3/smarttour-lite/` (8 agentow w Node-RED + Mosquitto).
Struktura slajdow: `Propozycja_Prezentacji_Lab6.md`. Scenariusz demo: `Demo_na_zywo_Lab6.md`.

---

## 1. Stan faktyczny (sprawdzone 05.12.2026)

Przeczytalem kod wszystkich blokow `function` z `flows.json` i puscilem caly system przez symulator
(`Lab6/narzedzia/test_scenariuszy.js`, wyniki w `Lab6/narzedzia/wyniki_scenariuszy.txt`).

| Co | Wynik |
|---|---|
| Plan dnia dla rodziny i pary | dziala, 15 wiadomosci MQTT na jedno "zaplanuj dzien" |
| 8 scenariuszy x 2 profile = 16 przypadkow | **16/16 zgodne z tabela w README** |
| Przeplanowanie po alercie | 17 wiadomosci (zrodlo + alert + replan + ten sam pipeline) |
| Filtr szumu w Monitorze | dziala: festiwal dla rodziny i plaza dla pary = 2 wiadomosci, brak zmian |
| Powtarzalnosc | pelna, te same klikniecia zawsze daja ten sam plan |

**Wniosek: logika wariantu A jest skonczona.** Do zrobienia zostala glownie *warstwa pokazowa*
(jak to wyglada przed prowadzacym) i porzadki. Nie trzeba dopisywac nowych agentow ani dzialan.

### Slabe punkty znalezione w testach (nie poprawiac przed obrona, tylko umiec wytlumaczyc)

| Obserwacja | Skad sie bierze | Co mowimy, jesli prowadzacy zapyta |
|---|---|---|
| Rodzina + deszcz: plan konczy sie o 16:30, zostaje 1,5 h wolnego | pozostale atrakcje pod dachem nie mieszcza sie w godzinach otwarcia (Muzeum Narodowe do 17:00, Muzeum II WS trwa 120 min) | algorytm zachlanny nie cofa decyzji; woli krotszy plan niz zamknieta atrakcje albo plener w deszczu |
| Rodzina + pogoda plazowa: 4 punkty historyczne wymienione na plaze i park | przy pogodzie plazowej plaza dostaje ocene 1, niezaleznie od wagi profilu | swiadome uproszczenie: "idealna pogoda plazowa" wygrywa; w wariancie B to dobre pole do porownania (LLM moze to zwazyc inaczej) |
| Koordynator nie ma timeoutu | w Node-RED agenci odpowiadaja od razu | w wariancie B (LLM) timeout i fallback sa juz zrobione w Pythonie |
| Dwa alerty pogodowe sie nie sumuja | kazdy scenariusz Symulatora wysyla pelna prognoze od nowa | to cecha Symulatora, nie agentow; prawdziwe API tez wysyla cala prognoze |

> Zasada na ostatnie dni: **nie ruszamy logiki agentow**. Kazda zmiana wzoru zmienia tabele scenariuszy, slajdy i baze do porownania z wariantem B.

---

## 2. Co zostalo do zrobienia (priorytety)

| # | Zadanie | Priorytet | Czas | Po co |
|---|---|---|---|---|
| 1 | Finalna paczka `Lab6/smarttour-v1/` (kopia `Lab3/smarttour-lite/`, zmiana `name:` w docker-compose) | MUST | 15 min | Archiwum Lab 3 zostaje nietkniete, jest jeden folder "do oddania" |
| 2 | **Panel demo** (jeden ekran zamiast skakania po zakladkach i panelu Debug) | MUST | 1-2 h (wersja HTML) albo 15 min (wersja minimum) | Najwiekszy efekt "skonczonego projektu", szczegoly w sekcji 4 |
| 3 | Metryki planu w Koordynatorze: liczba punktow, laczny czas przejsc, ile pod dachem, czas liczenia | SHOULD | 20 min | Pokazuje gotowosc do porownania A vs B; widac je w panelu |
| 4 | Proba generalna: `docker compose down -v`, `docker compose up`, przejscie demo ze stoperem | MUST | 30 min | Demo nie moze sie wysypac |
| 5 | Plan awaryjny: zrzuty ekranu albo 1-minutowe nagranie demo w pptx | MUST | 15 min | Gdyby Docker/laptop/projektor odmowil wspolpracy |
| 6 | Przycisk "prawdziwa pogoda" (Open-Meteo: `inject -> http request -> function -> mqtt out` na `smarttour/src/weather`) | NICE | 30 min | Dowod podmienialnosci zrodla bez zmian w agentach. Wymaga internetu w sali, wiec **nie opieramy na nim demo** |
| 7 | Slajdy (wg `Propozycja_Prezentacji_Lab6.md`), schematy wyeksportowane z Mermaid do PNG | MUST | 2-3 h | |

Kolejnosc pracy: 1 -> 3 -> 2 -> 7 -> 4 -> 5 -> (6 jesli zostanie czas).
Metryki (3) przed panelem (2), bo panel ma je od razu wyswietlac.

---

## 3. Co jest najwazniejsze, a co zbedne

### Najwazniejsze (na tym budujemy prezentacje)
1. **Luzne powiazanie przez MQTT**: agenci nie znaja sie nawzajem, lacza ich tylko tematy i koperta JSON. To jest powod, dla ktorego w Czesci 2 da sie podmienic 4 agentow na LLM bez ruszania reszty (i to juz dziala w `Lab5/`).
2. **3 warstwy, 8 rol**: dane (4), decyzje (2), sterowanie (2). Kazdy agent = jedna zakladka = jedna odpowiedzialnosc.
3. **Dwa wzorce na jednej szynie**: zapytanie-odpowiedz z `correlation_id` (pipeline Koordynatora) oraz zdarzenia publish/subscribe (alert -> Monitor -> replan).
4. **Proaktywnosc z filtrem**: Monitor reaguje tylko gdy alert dotyczy planu albo profilu. Planowanie na zadanie i przeplanowanie to ten sam pipeline, rozni sie tylko tym, kto zaczyna.
5. **Wytlumaczalne decyzje**: progi, jeden wzor oceny z rozpraszaniem ruchu `(1 - tlok)`, algorytm zachlanny.
6. **Powtarzalnosc**: baza do uczciwego porownania z wariantem B.

### Zbedne (swiadomie nie robimy, mozna to powiedziec jako decyzje)

| Element | Dlaczego odpada |
|---|---|
| Pozostale 4 z 12 dzialan proaktywnych z Lab 1 (zachod slonca, poranne podsumowanie, weekend mieszkanca, dostepnosc) | nic nowego architektonicznie: to ten sam mechanizm alert -> Monitor; dostepnosc to filtr, nie dzialanie |
| Zegar symulacji (z Lab 2) | psuje powtarzalnosc, w demo trzeba czekac na tiki |
| Plan B liczony z gory | dubluje przeplanowanie przez Monitor |
| Uczenie profilu z postow (`posts.json`) | dwa kontrastowe profile wystarcza; jezyk naturalny i tak robi wariant B (agent Profil LLM) |
| GTFS, pelny OSM, wiecej atrakcji | 10 atrakcji wystarczy, zeby pokazac algorytm; wiecej danych = wiecej do tlumaczenia |
| `@flowfuse/node-red-dashboard` | doinstalowanie paczek w Dockerze, ryzyko na sali |
| Zakladka Podglad w demo | zastapi ja log w panelu demo albo MQTT Explorer |
| Kod na slajdach | prowadzacy woli architekture i uzasadnienia; kod tylko na prosbe, w Node-RED |

### Porzadki w folderach (nie pokazujemy, nie oddajemy)
- `Lab2/smarttour`, `Lab2/smarttour - Copy`, `Lab2/smarttour-demo`, `Lab2/smarttour-lite`, pliki `.zip`, `gen.py`: archiwum, mozna spakowac do jednego `Lab2_archiwum.zip`.
- `Lab3/SmartTour prezentacja lab 3 (1).pptx` i `Prezentacja 1.md`: duplikaty.
- Do oddania/pokazu: tylko `Lab6/smarttour-v1/` (wariant A) i `Lab5/smarttour-llm/` (wariant B, pozniej).

---

## 4. Prosty sposob na lepsza wizualizacje

Teraz wynik to tablica tekstu w panelu Debug, a w trakcie pokazu trzeba przelaczac zakladki Uzytkownik i Symulator.
Dla prowadzacego wyglada to jak prototyp, nawet jesli logika jest skonczona.

### Opcja A (rekomendowana): jeden plik HTML serwowany przez Node-RED

Nowa zakladka **UI** w Node-RED, tylko wbudowane bloki (zero paczek):

```mermaid
flowchart LR
  B["Przegladarka: localhost:1880/smarttour"] -->|GET| HIN["http in"] --> TPL["template: strona HTML"] --> HRES["http response"]
  B <-->|"WebSocket /ws/smarttour"| WS["websocket in / out"]
  WS --> FWD["function: przycisk na temat MQTT"] --> MO["mqtt out"]
  MI["mqtt in: smarttour/#"] --> WS
  MO --> BR(("Mosquitto"))
  BR --> MI
```

- Strona jest **cienkim klientem**: nie liczy nic, tylko publikuje te same wiadomosci co przyciski `inject`
  i wyswietla to, co przychodzi z brokera. Agenci nie wiedza, ze panel istnieje.
- Ten sam panel zadziala z wariantem B (LLM), bo tematy i koperta sa te same. To jest argument na slajd.
- `mqtt in` w zakladce UI musi miec **osobne polaczenie z brokerem** (jak zakladka Podglad), inaczej wiadomosci sie dubluja.

Uklad ekranu (3 kolumny):

| Lewa: sterowanie | Srodek: uzytkownik | Prawa: "pod maska" |
|---|---|---|
| Profil: Rodzina / Para, przycisk **Zaplanuj dzien** | **baner powiadomienia** (zolty przy przeplanowaniu) | przewijany log MQTT: `nadawca -> odbiorca [typ]`, `correlation_id` |
| Zdarzenia: deszcz, upal, smog, wiatr, plaza, tlok, zamkniecie, festiwal, reset | **os czasu planu**: godzina, nazwa, ikonka plener/pod dachem, kolor typu atrakcji | 8 "lampek" agentow: miga ta, ktora wlasnie wysyla wiadomosc |
| (opcjonalnie) Prawdziwa pogoda | znaczniki **Zostaje / Nowe / Usuniete** po przeplanowaniu, pasek metryk | licznik wiadomosci w ostatnim przebiegu (15 / 17 / 2) |

Najwiecej efektu daja: baner powiadomienia, os czasu z oznaczeniem zmian i migajace lampki agentow
(widac na zywo, ze to system wieloagentowy). Kolory warstw takie same jak na slajdach
(dane: niebieski, decyzje: zielony, sterowanie: pomaranczowy).

Nakład: ok. 150-250 linijek HTML/JS w jednym bloku `template`. Moge to przygotowac.

### Opcja B (minimum, 15 min, zero kodu)
- Nowa zakladka **Panel demo**: skopiowane przyciski `inject` z Uzytkownika i Symulatora + `debug` z planem i powiadomieniem.
- Obok przegladarki **MQTT Explorer** (darmowy) na `localhost:1883`: drzewo tematow `smarttour/...` miga przy kazdej wiadomosci.
- Mniej efektowne, ale bez skakania po zakladkach i bez ryzyka.

### Poprawa wizualna slajdow (tanio)
- Schematy z `Propozycja_Prezentacji_Lab6.md` wkleic do https://mermaid.live i wyeksportowac do PNG/SVG.
- Te same 3 kolory warstw na kazdym schemacie i w panelu demo.
- Jeden zrzut ekranu Node-RED (pasek zakladek + zakladka Koordynatora) zamiast fragmentow kodu.
- Przyklady planow brac z `Lab6/narzedzia/wyniki_scenariuszy.txt`, bo sa sprawdzone.

---

## 5. Plan pracy krok po kroku

1. Skopiowac `Lab3/smarttour-lite/` do `Lab6/smarttour-v1/`, w `docker-compose.yml` zmienic `name: smarttour-lab6`.
   Uruchomic `docker compose up`, sprawdzic zielone `connected`.
2. Dopisac metryki w Koordynatorze (krok 5, przy skladaniu planu): `metrics: { count, travel_min, indoor, ms }`.
   Sprawdzic testem: `node Lab6/narzedzia/test_scenariuszy.js Lab6/smarttour-v1/flows.json` (plany musza wyjsc identyczne).
3. Panel demo (opcja A albo B).
4. Slajdy + eksport schematow.
5. Proba generalna ze stoperem: 10 min slajdy + 3-4 min demo. Nagrac demo jako zapas.
6. Dzien przed: `docker compose down -v` i `docker compose up`, zeby stan byl czysty; obrazy Dockera pobrane wczesniej (na sali moze nie byc internetu).

---

## 6. Ryzyka na zywo i jak ich uniknac

| Ryzyko | Zabezpieczenie |
|---|---|
| Docker nie wstaje / brak internetu do pobrania obrazow | obrazy pobrane wczesniej; zapasowe nagranie demo |
| Wiadomosci sie dubluja (dwa razy ten sam plan) | nie importowac `flows.json` recznie na zakladki z Dockera; podglad zawsze na osobnym polaczeniu |
| Stary stan po poprzednich testach | przed kazdym scenariuszem **reset**, przed demo `docker compose down -v` |
| Uruchomiony jednoczesnie wariant B (Lab 5) | zatrzymac go; oba uzywaja portow 1880 i 1883 |
| Rozdzielczosc projektora | panel w ukladzie, ktory czyta sie przy 1280x720; zoom przegladarki 125% |
