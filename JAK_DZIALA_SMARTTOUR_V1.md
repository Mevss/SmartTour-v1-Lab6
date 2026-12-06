# Jak dziala SmartTour v1 (bez patrzenia w kod)

Krotkie wyjasnienie dzialania calego systemu dla kogos, kto widzi projekt pierwszy raz.
Zero kodu - tylko kto z kim rozmawia, co wysyla i gdzie to trafia.

---

## 1. Glowna zasada: wszystko idzie przez "tablice ogloszen" (MQTT)

W SmartTour nie ma jednego wielkiego programu. Jest **8 malych agentow** (kazdy to osobna zakladka w Node-RED) i **broker MQTT (Mosquitto)** w srodku.

Broker dziala jak tablica ogloszen podzielona na przegródki zwane **tematami** (np. `smarttour/weather/alert`):
- agent, ktory chce cos przekazac, **wrzuca wiadomosc** do konkretnego tematu,
- agent, ktorego to interesuje, **nasluchuje** tego tematu i reaguje, gdy cos wpadnie.

Agenci nie znaja swoich adresow ani nie wiedza, jak dzialaja pozostali. Dlatego pozniej (w Czesci 2) mozna wylaczyc wybranego agenta i podpiac w jego miejsce model LLM, o ile bedzie uzywal tych samych tematow.

---

## 2. Kto jest w systemie (co dostaje i co wysyla)

### 8 agentow (w 3 warstwach)

| Warstwa | Agent | Co dostaje | Co wysyla i dokad |
|---|---|---|---|
| **Dane** | **Profil** | nazwe profilu (`rodzina` lub `para`) od Koordynatora | wagi zainteresowan 0-1 (np. historia 0.8, plaza 0.5) -> do **Koordynatora** |
| **Dane** | **Pogoda** | prognoze na 24h z **Symulatora**; pytania od Koordynatora | 1) ocene pogody na kazda godzine -> do **Koordynatora**<br>2) alerty (`deszcz`, `upal`, `smog`, `wiatr`, `plaza`) -> do **Monitora** |
| **Dane** | **Atrakcje** | zamkniecia i wydarzenia z **Symulatora**; pytania od Koordynatora | 1) liste 10 atrakcji (tylko otwarte) + wydarzenia -> do **Koordynatora**<br>2) alerty (`zamkniecie`, `wydarzenie`) -> do **Monitora** |
| **Dane** | **Tlum i Transport** | pomiary tloku z **Symulatora**; liste atrakcji od Koordynatora | 1) poziom tloku 0-1 i czasy przejsc miedzy miejscami -> do **Koordynatora**<br>2) alert (`tlok >= 85%`) -> do **Monitora** |
| **Decyzje** | **Rekomendacje** | wagi profilu, pogode, atrakcje i tlok od Koordynatora | ranking: ocene kazdej atrakcji dla kazdej godziny -> do **Koordynatora** |
| **Decyzje** | **Planowanie** | ranking, czasy przejsc, okno dnia i punkty nie do ruszenia od Koordynatora | gotowa liste punktow z godzinami (np. 10:00-12:00 Plaza) -> do **Koordynatora** |
| **Sterowanie** | **Koordynator** | prosbe od **Uzytkownika** albo zadanie poprawki od **Monitora** | po kolei pyta agentow, sklada wynik i wysyla gotowy **plan** + **powiadomienie** (do Uzytkownika i Monitora) |
| **Sterowanie** | **Monitor** | aktualny **plan** od Koordynatora + wszystkie **alerty** od agentow danych | jesli alert psuje plan albo pasuje do profilu -> wysyla `replan` (prosbe o poprawke) do **Koordynatora**; inaczej nic nie wysyla |

### 3 elementy pomocnicze (to nie sa agenci)
- **Uzytkownik:** wysyla prosbe "zaplanuj dzien" (`smarttour/user/u1/request`) i odbiera gotowy `plan` oraz `notify`.
- **Symulator:** udaje zewnetrzne serwisy (pogode, tlok, zamkniecia, wydarzenia) - wysyla surowe dane na tematy `smarttour/src/...`.
- **Panel (UI):** strona `http://localhost:1880/smarttour`. Nic nie liczy - tylko przekazuje klikniecia przyciskow do Uzytkownika/Symulatora i podglada wszystkie wiadomosci z brokera, zeby narysowac plan i log na ekranie.

---

## 3. Co jest w srodku kazdej wiadomosci (koperta)

Kazda wiadomosc miedzy agentami ma taka sama "koperte" (5 pol):
- **`from`** - kto wysyla (np. `weather`),
- **`to`** - do kogo (np. `monitor`),
- **`type`** - po co (`request` pytanie, `response` odpowiedz, `alert` ostrzezenie, `replan` popraw plan, `plan` gotowy plan, `notify` tekst dla czlowieka),
- **`correlation_id`** - numer sprawy (np. `run-1`), zeby Koordynator nie pomieszal odpowiedzi ze starego i nowego planowania,
- **`payload`** - wlasciwa tresc (np. lista atrakcji albo komunikat o deszczu).

Wyjatek: tematy `smarttour/src/*` z Symulatora nie maja koperty - udaja surowe dane z prawdziwego API (np. Open-Meteo).

---

## 4. Przeplyw 1: Co sie dzieje, gdy klikniesz "Zaplanuj dzien" (15 wiadomosci)

```mermaid
flowchart LR
  U["Uzytkownik<br/>(user/u1/request)"] --> K1["Koordynator<br/>zaklada run-1"]
  K1 -->|"3 pytania naraz"| D["Profil + Pogoda + Atrakcje"]
  D -->|"3 odpowiedzi"| K2["Koordynator"]
  K2 -->|"lista atrakcji"| T["Tlum i Transport"]
  T -->|"tlok + czasy przejsc"| K3["Koordynator"]
  K3 -->|"komplet danych"| R["Rekomendacje"]
  R -->|"ranking godzinowy"| K4["Koordynator"]
  K4 -->|"ranking + czasy"| P["Planowanie"]
  P -->|"harmonogram"| K5["Koordynator"]
  K5 -->|"user/u1/plan + notify"| OUT["Uzytkownik, Panel i Monitor"]
```

Dlaczego w takiej kolejnosci?
1. **Profil, Pogoda i Atrakcje** nie zaleza od siebie, wiec Koordynator pyta je **rownolegle**.
2. **Tlum i Transport** musi najpierw dostac liste otwartych atrakcji, zeby policzyc miedzy nimi czasy przejsc.
3. **Rekomendacje** potrzebuja kompletu danych (profil + pogoda + tlok), zeby policzyc oceny.
4. **Planowanie** potrzebuje rankingu i czasow przejsc, zeby ulozyc godziny.
5. Na koncu **Koordynator** publikuje `plan` (czyta go Uzytkownik, Panel i **Monitor**, ktory zapamietuje go na przyszlosc) oraz `notify` (krotki tekst dla uzytkownika) i dopisuje metryki (liczba punktow, czas przejsc, czas liczenia).

---

## 5. Przeplyw 2: Co sie dzieje, gdy zmieni sie pogoda, tlok albo wydarzenie

Tu uzytkownik **nic nie klika**. System reaguje sam:

```mermaid
flowchart LR
  S["Symulator<br/>(src/weather, crowd,<br/>closures, events)"] --> A["Agent danych<br/>sprawdza prog"]
  A -->|"przekroczony prog"| AL["Alert<br/>(*/alert)"]
  AL --> M{"Monitor:<br/>dotyczy planu<br/>lub profilu?"}
  M -->|"NIE (2 wiadomosci)"| IGN["Cisza - brak spamu"]
  M -->|"TAK (17 wiadomosci)"| RP["replan<br/>(monitor/replan)"]
  RP --> K["Koordynator:<br/>ten sam pipeline<br/>dla reszty dnia"]
```

Przyklad dla **Deszcz od 12:00** (aktywny plan Pary):
1. `Symulator` wysyla na `smarttour/src/weather` prognoze: 85% opadow od 12:00.
2. Agent `Pogoda` widzi, ze 85% >= 60% (prog deszczu), wiec wysyla na `smarttour/weather/alert` komunikat: `rain od 12:00`.
3. `Monitor` odbiera alert i zaglada do zapamietanego planu Pary:
   - 10:00-12:00 Plaza Brzezno -> konczy sie przed 12:00 (zostaje bez zmian),
   - 12:30-13:30 Park Oliwski -> jest w plenerze po 12:00 (**problem!**).
4. `Monitor` wysyla na `smarttour/monitor/replan`: "przelicz od 12:00, powod: deszcz, wyrzuc Park Oliwski".
5. `Koordynator` zamraza poranek (Plaza zostaje) i odpala **ten sam pipeline** od 12:00 do 18:00.
6. Uzytkownik dostaje nowy plan (z Bazylika Mariacka pod dachem) i powiadomienie: *"O 12:00 zacznie padac. Zamiast: Park Oliwski. Proponuje: Bazylika Mariacka (15:30)."*

A jesli alert **nie dotyczy planu** (np. festiwal dla Rodziny, ktora nie lubi rozrywki, albo drugi raz ten sam deszcz, gdy w planie sa juz same muzea):
- konczy sie na 2 wiadomosciach (`Symulator -> Agent -> Monitor`), Monitor milczy i uzytkownik nie dostaje zbednych powiadomien.

---

## 6. Jak agenci podejmuja decyzje (w 3 zdaniach)

- **Pogoda** uzywa progow: alarmuje przy deszczu >= 60%, upale >= 30 C, smogu PM10 >= 100 lub wietrze >= 50 km/h (oraz gdy jest idealna pogoda plazowa 24-30 C bez deszczu).
- **Rekomendacje** licza ocene kazdej atrakcji na kazda godzine jednym wzorem:
  `ocena = jak bardzo lubimy typ atrakcji * dopasowanie pogody * (1 - tlok)`.
  Dzieki skladnikowi `(1 - tlok)` zatloczone miejsca automatycznie spadaja w rankingu, wiec ruch rozklada sie po miescie.
- **Planowanie** idzie od 10:00 do 18:00 krok po kroku i za kazdym razem bierze najlepsza atrakcje, do ktorej zdazy dojsc i ktora zdazy zwiedzic przed zamknieciem (dlugie dojscie lekko obniza ocene).

---

## 7. Sciagawka tematow MQTT (gdzie co lata)

| Temat | Kto wysyla | Kto slucha | Co tam jest |
|---|---|---|---|
| `smarttour/user/u1/request` | Uzytkownik | Koordynator | prosba o plan (`rodzina`/`para`, 10:00-18:00) |
| `smarttour/agent/{nazwa}/req` | Koordynator | dany agent | pytanie o dane, ranking albo harmonogram |
| `smarttour/agent/{nazwa}/res` | dany agent | Koordynator | odpowiedz z tym samym `correlation_id` |
| `smarttour/src/{weather,crowd,closures,events}` | Symulator | Pogoda, Tlum, Atrakcje | surowe dane ze swiata (jak z API) |
| `smarttour/{weather,crowd,attractions}/alert` | agenci danych | Monitor | sygnal, ze przekroczono prog lub pojawilo sie zdarzenie |
| `smarttour/monitor/replan` | Monitor | Koordynator | prosba o przeliczenie reszty dnia + powod |
| `smarttour/user/u1/plan` | Koordynator | Uzytkownik, Monitor, Panel | gotowy harmonogram + metryki |
| `smarttour/user/u1/notify` | Koordynator | Uzytkownik, Panel | jedno zdanie po polsku co sie zmienilo |
| `smarttour/#` | wszyscy | Panel (UI), Podglad | podsluch calego ruchu (na osobnym polaczeniu z brokerem) |
