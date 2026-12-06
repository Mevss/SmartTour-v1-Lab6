# SmartTour - Lab 6: demo na zywo (3-4 min)

Proste, bez ryzyka, 3 kroki + rzut oka na Node-RED. Oczekiwane wyniki sa sprawdzone
(`Lab6/narzedzia/wyniki_scenariuszy.txt`), wiec wiadomo, co ma sie pojawic na ekranie.

Dziala w dwoch wersjach:
- **z panelem demo** (`http://localhost:1880/smarttour`), jesli zrobimy opcje A z `Analiza_i_Plan_Lab6.md`,
- **bez panelu**: przyciski w zakladkach Uzytkownik i Symulator + panel Debug (+ ewentualnie MQTT Explorer).

## Przygotowanie (przed wejsciem)

- [ ] Wariant B (Lab 5) zatrzymany, porty 1880 i 1883 wolne.
- [ ] `docker compose down -v`, potem `docker compose up` w folderze wariantu A. Pod blokami MQTT zielone `connected`.
- [ ] Karta 1: panel demo (albo zakladka Uzytkownik z otwartym panelem Debug). Karta 2: edytor Node-RED, zakladka Monitor.
- [ ] Klikniety **reset**, panel Debug wyczyszczony. Zoom przegladarki 125%.
- [ ] Zapasowe nagranie / zrzuty w pptx.

## Krok 1. Profil zmienia plan (45 s)

Klik: **reset** -> **zaplanuj dzien: rodzina**, potem **zaplanuj dzien: para**.

| Rodzina | Para |
|---|---|
| 10:00 Westerplatte (plener) | 10:00 Plaza Brzezno (plener) |
| 12:05 ECS | 12:30 Park Oliwski (plener) |
| 14:00 Dlugi Targ (plener) | 14:20 Muzeum Narodowe |
| 15:05 Bazylika Mariacka | 16:10 Hala Targowa |
| 15:55 Zuraw | 17:05 Zuraw |
| 16:50 Hala Targowa | |

Mowimy: te same dane o swiecie, inne wagi profilu, inny plan. Jedno klikniecie = 15 wiadomosci miedzy agentami.

## Krok 2. Proaktywnosc: deszcz od 12:00 (60 s)

Aktywny plan pary. Klik: **deszcz od 12:00** (uzytkownik nie klika "zaplanuj").

Oczekiwane:
- powiadomienie: *"O 12:00 zacznie padac. Zamiast: Park Oliwski. Proponuje: Bazylika Mariacka (15:30)."*
- nowy plan: Plaza 10:00-12:00 **zostaje** (konczy sie przed deszczem), dalej Muzeum Narodowe 12:45, Hala 14:35, Bazylika 15:30, Zuraw 16:20.
- pod blokiem Monitora: `alert rain: przeplanowanie od 12:00`.

Mowimy: Pogoda wykryla przekroczony prog, Monitor sprawdzil, ze w planie jest plener po 12:00, Koordynator przeliczyl tylko reszte dnia.

Bonus (10 s, jesli jest czas): kliknac **deszcz od 12:00** drugi raz. Monitor: `bez zmian w planie`, bo w nowym planie nie ma juz pleneru po 12:00. Zero spamu.

## Krok 3. Monitor filtruje: festiwal 14:00-18:00 (60 s)

1. **reset** -> **zaplanuj dzien: rodzina** -> **festiwal 14:00-18:00**.
   Plan sie nie zmienia, Monitor: `alert event: bez zmian w planie` (rozrywka 0,4 < 0,6).
2. **reset** -> **zaplanuj dzien: para** -> **festiwal 14:00-18:00**.
   Festiwal wchodzi o 14:20 zamiast Muzeum Narodowego, Dlugi Targ o 16:55 zamiast Zurawia.

Mowimy: to samo zdarzenie, dwie rozne reakcje. Proaktywnosc zalezy od kontekstu, nie jest "slepa".

## Krok 4. Pod maska (30-45 s)

Karta 2 (Node-RED): pasek zakladek (1 zakladka = 1 agent), kazda wyglada tak samo (`mqtt in -> function -> mqtt out`),
zielone `connected`, statusy pod blokami (Rekomendacje: najlepsza atrakcja, Monitor: ostatnia decyzja).
Zdanie na koniec: w Czesci 2 cztery z tych zakladek wylaczamy i w ich miejsce wchodza agenci LLM na tych samych tematach.

## Jesli cos pojdzie nie tak

| Objaw | Co robimy |
|---|---|
| plan pojawia sie dwa razy | ktos zaimportowal flows recznie; przechodzimy na nagranie, nie naprawiamy na zywo |
| brak reakcji na scenariusz | sprawdzic, czy najpierw byl zaplanowany dzien (Monitor: `nie ma jeszcze planu`) |
| `connecting` pod blokami MQTT | restart: `docker compose restart` (ok. 10 s) |
