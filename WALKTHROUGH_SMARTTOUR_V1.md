# SmartTour v1 (Lab 6) - przewodnik krok po kroku dla poczatkujacych

Ten plik tlumaczy od zera, jak uruchomic **SmartTour v1 (wariant A, bez LLM)** i co dokladnie dzieje sie po kazdym kliknieciu.
Nie musisz znac wczesniej Node-RED ani MQTT.

---

## 1. O co tu chodzi w 3 zdaniach

1. **SmartTour** uklada plan zwiedzania Gdanska na caly dzien (10:00-18:00) na podstawie profilu turysty, pogody i tloku.
2. Gdy w miescie cos sie zmieni (np. zacznie padac, zrobi sie tlok albo zamkna zabytek), system **sam poprawia reszte dnia** i wysyla powiadomienie.
3. W srodku nie ma jednego duzego programu, tylko **8 malych agentow** w Node-RED, ktorzy wysylaja sobie wiadomosci przez **broker MQTT (Mosquitto)**. Strona w przegladarce to tylko prosty panel do klikania i podgladu.

---

## 2. Krok 0: Uruchomienie od zera

Potrzebujesz **Docker Desktop** (uruchomionego w tle).

1. Otworz terminal (PowerShell) w folderze `Lab6/smarttour-v1`.
2. Jesli wczesniej odpalales stara wersje (Lab 3 albo Lab 5), zatrzymaj ja tam przez `docker compose down`.
   Jesli na Windowsie dziala lokalna usluga Mosquitto na porcie 1883, zatrzymaj ja (w PowerShell jako administrator: `net stop mosquitto`), bo inaczej Docker powie, ze port 1883 jest zajety.
3. Uruchom czysty start:
   ```powershell
   docker compose down -v
   docker compose up
   ```
   *(Flaga `-v` czysci stary stan, wiec masz pewnosc, ze wczytaja sie swieze zakladki).*
4. Poczekaj kilkanascie sekund, az w konsoli pojawi sie napis `Started flows`.
5. Otworz przegladarke i wejdz na:
   - **Panel demo (glowny ekran):** http://localhost:1880/smarttour
   - **Edytor Node-RED (podglad "pod maska"):** http://localhost:1880

**Jak poznac, ze wszystko dziala?**
W prawym gornym rogu panelu http://localhost:1880/smarttour swieci sie zielony napis **`polaczono z Node-RED`**.

---

## 3. Co widzisz na ekranie panelu

Ekran dzieli sie na **3 kolumny**:

| Kolumna | Co tam jest | Dla kogo to jest |
|---|---|---|
| **Lewa (Sterowanie)** | Wybor profilu (`Rodzina` / `Para`), przycisk `Zaplanuj dzien`, 8 przyciskow zdarzen w miescie i `Reset` | Zastepuje telefon uzytkownika oraz zewnetrzne serwisy (pogoda, tlok, kalendarz miasta) |
| **Srodek (Ekran turysty)** | Baner powiadomienia, os czasu 10:00-18:00, lista atrakcji na kartach, pasek metryk na dole | To, co widzialby uzytkownik w aplikacji |
| **Prawa (Pod maska)** | 8 "lampek" agentow w 3 kolorach warstw, licznik wiadomosci i lista ruchu MQTT na zywo | Pokazuje, jak 8 agentow ze soba rozmawia po kazdym kliknieciu |

Kolory warstw po prawej (takie same jak na slajdach):
- **Pomaranczowy (Sterowanie):** `Koordynator` (sklada plan) i `Monitor` (pilnuje planu po zmianach).
- **Zielony (Decyzje):** `Rekomendacje` (ocenia atrakcje) i `Planowanie` (uklada godziny).
- **Niebieski (Dane):** `Profil`, `Pogoda`, `Atrakcje`, `Tlum i Transport`.
- **Szary (Otoczenie):** `Uzytkownik` i `Symulator` (to nie sa agenci, tylko zrodla zdarzen).

> **Wazne:** sam panel niczego nie liczy. Gdy klikasz przycisk po lewej, strona wysyla sygnal przez WebSocket do Node-RED, a ten wrzuca zwykla wiadomosc do brokera MQTT. Wszystko licza agenci.

---

## 4. Pierwsze klikniecia krok po kroku

Zawsze zaczynaj od czystego stanu: kliknij **`Reset: pogodnie, bez zdarzen`** po lewej na dole.

### Klik 1: Plan dla Rodziny
**Co klikasz:** wybierz **`Rodzina`** -> kliknij pomaranczowy przycisk **`Zaplanuj dzien (10:00-18:00)`**.

**Co widzisz w srodku:**
- Zielony baner: `NOWY PLAN - Plan gotowy (profil: rodzina), punktow: 6.`
- Os czasu (10:00-18:00): pomaranczowe klocki to **plener**, niebieskie to **pod dachem**.
- Plan dnia: Westerplatte (10:00), ECS (12:05), Dlugi Targ (14:00), Bazylika Mariacka (15:05), Zuraw (15:55), Hala Targowa (16:50). Rodzina lubi historie (waga 0.8), wiec dostaje glownie miejsca historyczne.
- Pasek metryk na dole: liczba punktow, laczny czas przejsc miedzy miejscami, podzial pod dachem / plener, wolny czas i czas liczenia (kilka milisekund).

**Co zadzialo sie pod maska (prawa kolumna):**
- Licznik pokazuje **`15`** wiadomosci. Wszystkie maja ten sam numer sprawy, np. `run-1`.
- Kolejnosc byla zawsze taka sama (pipeline Koordynatora):
  1. `Uzytkownik` wysyla prosbe do `Koordynatora`.
  2. `Koordynator` pyta naraz 3 agentow danych: `Profil`, `Pogode` i `Atrakcje` (3 pytania + 3 odpowiedzi = 6 wiadomosci).
  3. Gdy ma te odpowiedzi, pyta `Tlum i Transport` o oblozenie i czasy przejsc (2 wiadomosci).
  4. Wysyla komplet do `Rekomendacji`, zeby policzyly oceny kazdej atrakcji na kazda godzine (2 wiadomosci).
  5. Wysyla ranking do `Planowania`, ktore uklada godziny (2 wiadomosci).
  6. `Koordynator` publikuje gotowy `plan` i powiadomienie `notify` (2 wiadomosci).
  Razem: `1 + 6 + 2 + 2 + 2 + 2 = 15` wiadomosci.

---

### Klik 2: Ten sam dzien, ale dla Pary
**Co klikasz:** wybierz **`Para`** -> kliknij **`Zaplanuj dzien (10:00-18:00)`**.

**Co widzisz:**
- Plan jest zupelnie inny: Plaza Brzezno (10:00), Park Oliwski (12:30), Muzeum Narodowe (14:20), Hala Targowa (16:10), Zuraw (17:05).
- **Dlaczego?** Pogoda, atrakcje i tlok sa identyczne, ale `Para` ma wyzsze wagi dla plazy (0.8), gastronomii (0.8), sztuki (0.7) i rozrywki (0.9).

---

### Klik 3: Proaktywnosc na zywo - Deszcz od 12:00
*(Zostaw aktywny plan Pary z Kliku 2. Nie klikaj juz "Zaplanuj dzien"!)*

**Co klikasz:** w sekcji `Zdarzenia w miescie` kliknij **`Deszcz od 12:00`**.

**Co widzisz w srodku:**
- Pojawia sie **zolty baner**: `PRZEPLANOWANIE (MONITOR) - O 12:00 zacznie padac. Zamiast: Park Oliwski. Proponuje: Bazylika Mariacka (15:30).`
- Na osi czasu od 12:00 do 18:00 pojawia sie **zakreskowany pasek** (godziny zlej pogody).
- Na kartach widac dokladnie, co sie zmienilo:
  - `10:00-12:00 Plaza Brzezno` -> etykieta **`ZOSTAJE`** (konczy sie przed deszczem, wiec system jej nie rusza).
  - `12:45-14:15 Muzeum Narodowe`, `Hala Targowa`, `Zuraw` -> etykieta **`PRZESUNIETE`** (wszystkie sa pod dachem, weszly wczesniej).
  - `15:30-16:15 Bazylika Mariacka` -> zielona ramka **`NOWE`** (weszla w wolne miejsce pod dachem).
  - `12:30-13:30 Park Oliwski` -> przekreslone na dole z etykieta **`USUNIETE`** (bylo w plenerze po 12:00).

**Co zadzialo sie pod maska (prawa kolumna):**
- Licznik pokazuje **`17`** wiadomosci:
  1. `Symulator -> Pogoda` (`src/weather`): nowa prognoza z 85% opadow od 12:00.
  2. `Pogoda -> Monitor` (`alert`): prog 60% przekroczony, agent Pogody wysyla alert `rain`.
  3. `Monitor -> Koordynator` (`replan`): Monitor sprawdza zapamietany plan, widzi Park Oliwski w plenerze po 12:00 i prosi o przeplanowanie od 12:00 (zamrazajac punkty sprzed 12:00).
  4. Dalej leci **dokladnie ten sam pipeline** co w Kliku 1 (kolejne 14 wiadomosci).

---

### Klik 4: Brak spamu (kliknij Deszcz drugi raz)
**Co klikasz:** kliknij jeszcze raz **`Deszcz od 12:00`**.

**Co widzisz:**
- Szary baner: `MONITOR: BEZ ZMIAN - Alert "deszcz" nie dotyczy Twojego planu ani profilu, wiec plan zostaje bez zmian.`
- Licznik po prawej: tylko **`2`** wiadomosci (`Symulator -> Pogoda` oraz `Pogoda -> Monitor`).
- **Dlaczego?** Po poprzedniej poprawce w planie nie ma juz zadnej atrakcji na dworze po 12:00. Monitor to sprawdzil i zignorowal alert, zamiast meczyc uzytkownika kolejnym powiadomieniem.

---

### Klik 5 i 6: Filtrowanie pod profil - Festiwal 14:00-18:00
1. Kliknij **`Reset`** -> wybierz **`Rodzina`** -> **`Zaplanuj dzien`** -> kliknij **`Festiwal 14:00-18:00`**.
   - Wynik: **`MONITOR: BEZ ZMIAN`** (2 wiadomosci). Rodzina ma niska wage rozrywki (0.4, a prog w Monitorze to 0.6), wiec festiwal jest ignorowany.
2. Kliknij **`Reset`** -> wybierz **`Para`** -> **`Zaplanuj dzien`** -> kliknij **`Festiwal 14:00-18:00`**.
   - Wynik: **zolty baner**, **`Festiwal muzyczny na Olowiance`** wskakuje do planu o 14:20 jako **`NOWE`**. Para ma wage rozrywki 0.9, wiec Monitor uznal, ze warto zmienic plan.

---

## 5. Sciagawka wszystkich przyciskow Symulatora

Zawsze przed nowym testem kliknij **`Reset`** i ponownie **`Zaplanuj dzien`**, bo inaczej stare zdarzenia zostaja w pamieci agentow.

| Przycisk | Co wysyla | Efekt dla Rodziny | Efekt dla Pary |
|---|---|---|---|
| **Deszcz od 12:00** | 85% opadow od 12:00 | Wypada Dlugi Targ | Park Oliwski -> Bazylika Mariacka |
| **Upal 12:00-16:00** | 33 C w godz. 12-16 | Dlugi Targ przesuniety na 16:40 | Plener zamieniony, Dlugi Targ po 16:00 |
| **Smog od 12:00** | PM10 = 140 od 12:00 | Jak przy deszczu | Jak przy deszczu |
| **Silny wiatr od 12:00** | 65 km/h od 12:00 | Jak przy deszczu | Jak przy deszczu |
| **Pogoda plazowa od 13:00** | 27 C, slonce od 13:00 | Po poludniu wchodzi Plaza i Park | Bez zmian (plaza juz jest w planie) |
| **Tlok w Hali Targowej** | Oblozenie 95% w Hali | Hala wypada z planu | Hala -> Dlugi Targ |
| **Zamkniety Zuraw** | Zuraw na liscie zamkniec | Zuraw wypada z planu | Zuraw wypada z planu |
| **Festiwal 14:00-18:00** | Nowe wydarzenie (rozrywka) | Bez zmian (filtr profilu) | Festiwal dodany o 14:20 |
| **Reset** | Pogodnie, puste listy | Czysci zdarzenia, gotowe do nowego testu | Czysci zdarzenia, gotowe do nowego testu |

---

## 6. Jak zajrzec "pod maske" w Node-RED

Otworz w drugiej karcie http://localhost:1880.

- **Gorny pasek zakladek:** kazda zakladka to jeden element systemu. Masz 3 zakladki pomocnicze (`Uzytkownik`, `Symulator`, `Panel (UI)`), zakladke `Podglad` oraz **8 zakladek agentow** (`Koordynator`, `Profil`, `Pogoda`, `Atrakcje`, `Tlum i Transport`, `Rekomendacje`, `Planowanie`, `Monitor`).
- **Jak wyglada jeden agent?** Kliknij np. zakladke **`Pogoda`** albo **`Monitor`**. Zobaczysz prosty schemat od lewej do prawej:
  - fioletowy blok **`mqtt in`** (slucha tematu) -> pomaranczowy blok **`function`** (logika agenta) -> fioletowy blok **`mqtt out`** (wysyla odpowiedz albo alert).
- **Statusy pod blokami:** pod fioletowymi blokami MQTT musi byc zielona kropka **`connected`**. Pod pomaranczowymi blokami `function` widac krotki podpis z ostatniej akcji, np. w Monitorze: `alert rain: przeplanowanie od 12:00` albo `alert event: bez zmian w planie`.
- **Awaryjne sterowanie bez panelu HTML:** w zakladce `Uzytkownik` i `Symulator` dalej sa niebieskie przyciski `inject` (klikasz maly kwadrat po lewej stronie bloku), a wynik wypisuje sie w panelu **Debug** (ikona robaka w prawym gornym rogu Node-RED).

---

## 7. Najczestsze problemy i szybkie naprawy

| Problem | Przyczyna | Jak naprawic |
|---|---|---|
| W panelu swieci czerwone `brak polaczenia` | Docker nie dziala albo Node-RED jeszcze startuje | Poczekaj 10 sekund i odswiez strone; sprawdz terminal z `docker compose up` |
| `docker compose up` wyrzuca blad portu `1883` albo `1880` | Dziala stary kontener (Lab 3 / Lab 5) albo lokalne Mosquitto na Windowsie | Zatrzymaj poprzedni projekt (`docker compose down`) albo wpisz `net stop mosquitto` w PowerShell jako administrator |
| Po kliknieciu zdarzenia nic sie nie dzieje | Nie bylo jeszcze ulozonego planu | Najpierw kliknij `Zaplanuj dzien`, dopiero potem zdarzenie z Symulatora |
| Kazdy plan pojawia sie dwa razy / licznik pokazuje 30 zamiast 15 | Ktos zaimportowal `flows.json` recznie na juz istniejace zakladki | Zrob czysty restart: `docker compose down -v`, a potem `docker compose up` |
| Pod blokami MQTT w Node-RED widac `connecting` | Mosquitto nie wstal albo zerwal polaczenie | Wpisz `docker compose restart` i poczekaj 10 sekund |
