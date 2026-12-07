# SmartTour v1 - przewodnik krok po kroku (Walkthrough)

Ten plik tlumaczy od zera, jak uruchomic **SmartTour v1 (Wariant A, bez LLM)** i jak korzystac ze wszystkich funkcji panelu.

---

## 1. Uruchomienie od zera (Docker)

Wymagany jest uruchomiony **Docker Desktop**.

1. Otworz terminal (PowerShell) w folderze `smarttour-v1`.
2. Jesli na komputerze dziala inny projekt z Mosquitto/Node-RED (albo lokalna usluga `mosquitto` na Windowsie na porcie 1883), zatrzymaj go (`docker compose down` w tamtym folderze lub `net stop mosquitto` jako administrator).
3. Uruchom czysty start:
   ```powershell
   docker compose down -v
   docker compose up
   ```
   *(Flaga `-v` czysci stary stan, wiec wczyta sie aktualny `flows.json`).*
4. Poczekaj kilkanascie sekund, az w konsoli pojawi sie `Started flows`.
5. Otworz w przegladarce:
   - **Aplikacja (panel):** http://localhost:1880/smarttour
   - **Edytor Node-RED (podglad zakladek agentow):** http://localhost:1880

W prawym gornym rogu aplikacji powinno swiecic zielone **`polaczono`**.

---

## 2. Dwa taby aplikacji

W gornym pasku sa dwa widoki:
1. **`Plan dnia`** - glowny ekran do pracy i pokazu:
   - **Lewa kolumna:** szybki wybor profilu (`Rodzina`/`Para`), transportu (`Pieszo`/`Rower`/`Auto`), `Zaplanuj dzien`, **5 szybkich zdarzen** (`Deszcz`, `Upal`, `Mroz`, `Festiwal`, `Impreza 350 m`), `Open-Meteo` i `Reset`.
   - **Srodek:** baner powiadomienia, duzy zegar (**`10:00` `+30m` `+1h` `Reset dnia` `Prognoza`** - przycisk `Prognoza` rozwija godzinowy pasek pogody z temperatura i % opadow), os czasu, mapa Gdanska z prawdziwymi trasami ulicami (OSRM) obok kart planu oraz pasek metryk.
   - **Prawa kolumna:** 8 agentow w 3 kolorach warstw (swieca sie falami w kolejnosci komunikacji) oraz `Ruch MQTT` (klikniecie dowolnego wiersza rozwija pelna koperte JSON).
2. **`Konfiguracja i Symulator`** - pelna kontrola scenariusza:
   - **Po lewej:** 6 suwakow wag profilu, wybor transportu, wlasny zakres godzin dnia (`Od`/`Do`), toggle **`Obiad ok.`** (dopasowany do wybranych godzin), 7 opcji pogody (`Mzawka 35%`, `Deszcz / Ulewa 85%`, `Plazowo 27 C`, `Upal 33 C`, `Mroz -8 C`, `Smog`, `Silny wiatr`) + `Open-Meteo`, oraz kreator **wielu stref tloku** (nazwa, promien w metrach, godziny `Teraz` lub `Od-Do`, przycisk `Wskaz na mapie`).
   - **Po prawej:** szeroka mapa wszystkich **72 miejsc w Gdansku** + panel **`Aktywne zdarzenia dnia`** (z przyciskiem `x` do usuwania stref).

---

## 3. Jak przeklikac system (5 szybkich scenariuszy)

### Scenariusz 1: Personalizacja i transport
1. Na tabie `Plan dnia` kliknij **`Reset`**.
2. Wybierz **`Para`** + **`Pieszo`** -> **`Zaplanuj dzien`**.
   - Plan uklada sie zwarcie w okolicach Srodmiescia i Stoczni (zasieg `<= 3 km`), z maksymalnie jednym obiadem (fioletowy pin) i maksymalnie jedna przekaska/kawiarnia dziennie, nigdy pod rzad.
   - Po prawej widac fale swiecacych lampek agentow i `15` wiadomosci MQTT. Kliknij pierwszy wiersz w `Ruch MQTT`, zeby zobaczyc prawdziwa koperte JSON.
3. Przelacz transport na **`Rower`** lub **`Auto`** -> **`Zaplanuj dzien`**.
   - Zasieg rosnie (Wrzeszcz, Oliwa, Brzezno, Stogi, Jelitkowo), a trasa OSRM przelicza sie na profil rowerowy lub samochodowy.

### Scenariusz 2: Proaktywnosc (Deszcz) i brak spamu
1. Majac aktywny plan (np. `Para` + `Pieszo`), kliknij po lewej **`Deszcz od 12:00`**.
2. Pojawia sie zolty baner **`Przeplanowanie`**, zakreskowana strefa deszczu na osi czasu, a na kartach etykiety `ZOSTAJE` (przed 12:00), `NOWE` (wnetrza) i `USUNIETE` (plener). Na mapie usuniete punkty dostaja czerwone `x`.
3. Kliknij **`Deszcz od 12:00`** drugi raz -> Monitor sprawdza plan, widzi ze nie ma juz pleneru po 12:00 i **ignoruje alert** (`2` wiadomosci, brak zbednego powiadomienia).

### Scenariusz 3: Zegar `+1h` i horyzont czasowy tloku (`<= 2h`)
1. Kliknij **`Reset`**, zaplanuj dzien (`10:00-18:00`).
2. Na mapie kliknij ostatni pin z konca dnia (np. na `16:00-17:00`) i kliknij **`Zatlocz (95%)`**.
   - Poniewaz zegar pokazuje `10:00` (ponad 2h przed punktem), Monitor **ignoruje alert** (tlok do 16:00 zdazy sie rozladowac).
3. Kliknij **`+1h`** kilka razy, az czerwona linia zegara zblizy sie na `<= 2h` do tego punktu (np. `15:00`) i kliknij **`Zatlocz (95%)`** jeszcze raz -> teraz Monitor przeplanowuje!
4. Przycisk **`Reset dnia`** przy zegarze cofa godzine na poczatek dnia bez kasowania ustawien.

### Scenariusz 4: Pelna konfiguracja, mroz i wiele stref tloku (Tab 2)
1. Przejdz na tab **`Konfiguracja i Symulator`**.
2. Ustaw pogode **`Mroz (-8 C)`** -> `Zastosuj pogode` (zostajesz w Tab 2, wpis pojawia sie w `Aktywne zdarzenia dnia`).
3. Kliknij **`Wskaz na mapie`**, kliknij wybrane miejsce w Gdansku, wpisz promien np. `350` m i kliknij **`Dodaj strefe`**. Mozesz dodac druga strefe w innej dzielnicy i usuwac je pojedynczo krzyzykiem `x`.
4. Kliknij **`Zaplanuj dzien i pokaz plan`** -> przechodzisz na Tab 1, na mapie widac czerwone okregi stref, a trasa omija je i dobiera wnetrza (zero pleneru w godzinach mrozu).

### Scenariusz 5: Prawdziwa pogoda (Open-Meteo) i pasek godzinowy
- Kliknij **`Open-Meteo`** (wymaga internetu). Node-RED pobiera prawdziwa 24-godzinna prognoze dla Gdanska i wrzuca ja na temat `smarttour/src/weather` - agenci przetwarzaja ja identycznie jak dane z Symulatora.
- Kliknij przycisk **`Prognoza`** obok zegara, zeby zobaczyc temperature i szanse opadow z godziny na godzine.

---

## 4. Najczestsze problemy

| Problem | Jak naprawic |
|---|---|
| Czerwone `rozlaczono` w naglowku | Poczekaj 10 s po `docker compose up` i odswiez strone |
| Blad portu `1883` albo `1880` przy starcie Dockera | Zatrzymaj poprzedni projekt (`docker compose down`) lub lokalne Mosquitto (`net stop mosquitto` jako admin) |
| Podwojne wiadomosci (30 zamiast 15) | Nie importuj `flows.json` recznie w Node-RED; zrob czysty restart `docker compose down -v && docker compose up` |
| Brak mapy lub proste odcinki zamiast tras ulicami | Brak internetu na komputerze; system dziala dalej na osi czasu i odcinkach prostych (fallback) |
