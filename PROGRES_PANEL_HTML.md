# Panel HTML dla wariantu A: plan i progres

> **Dla kolejnego AI / osoby przejmujacej prace:** ten plik jest zrodlem prawdy o stanie prac nad panelem.
> Przeczytaj najpierw `BRIEFING.md` (glowny katalog), potem ten plik. Po kazdym skonczonym kroku odhacz go tutaj
> i dopisz notatke w sekcji "Dziennik". Zasada: **logika agentow (bloki function agentow) sie NIE zmienia**,
> wyjatek to metryki w Koordynatorze (dopisane pole, plan bez zmian).

## Cel
Strona `http://localhost:1880/smarttour` serwowana przez Node-RED (tylko wbudowane bloki, bez paczek).
Jeden ekran do demo na Lab 6: sterowanie (lewa), plan + powiadomienie (srodek), "pod maska" (prawa).
Szczegoly uzasadnienia: `Lab6/Analiza_i_Plan_Lab6.md`, sekcja 4.

## Architektura (decyzje)
- Folder roboczy: `Lab6/smarttour-v1/` (kopia `Lab3/smarttour-lite/`, archiwum Lab 3 nietkniete).
- Nowa zakladka **Panel (UI)** w `flows.json`:
  - `http in GET /smarttour` -> `template` (caly HTML/CSS/JS) -> `http response`.
  - `websocket in /ws/smarttour` -> `function` (komenda z przegladarki) -> `link out`:
    - komenda `plan` -> `link in` w zakladce Uzytkownik -> istniejacy blok `prośba o plan` (jak przycisk inject),
    - komenda `sim` -> `link in` w zakladce Symulator -> istniejacy blok `scenariusz` (jak przycisk inject).
  - `mqtt in smarttour/#` na **osobnym polaczeniu z brokerem** (`Mosquitto (panel)`) -> `function` -> `websocket out`.
    Osobne polaczenie jest konieczne: wspolne z agentami dubluje wiadomosci (patrz info zakladki Podglad).
- Strona jest cienkim klientem: niczego nie liczy, porownanie starego i nowego planu (Zostaje/Nowe/Usuniete) robi w przegladarce.
- Metryki: Koordynator dopisuje `metrics` do payloadu planu: `count`, `travel_min`, `indoor`, `outdoor`, `ms`.

## Kroki
- [x] 1. Kopia `Lab3/smarttour-lite/` -> `Lab6/smarttour-v1/`, `name: smarttour-lab6` w docker-compose.
- [x] 2. Metryki w Koordynatorze + test `node Lab6/narzedzia/test_scenariuszy.js Lab6/smarttour-v1/flows.json` (plany identyczne jak w `wyniki_scenariuszy.txt`).
- [x] 3. Zakladka Panel (UI) + link in w Uzytkownik i Symulator (generowane skryptem `Lab6/narzedzia/dodaj_panel.py`, HTML w `Lab6/narzedzia/panel.html`).
- [x] 4. Test: walidacja JSON, symulator scenariuszy (16/16), test e2e w Node-RED + headless Chrome (plan pary, deszcz od 12:00, deszcz x2 bez spamu, festiwal rodzina bez zmian, festiwal para z przeplanowaniem) + inspekcja wizualna zrzutow ekranu.
- [x] 5. README w `smarttour-v1`, aktualizacja `BRIEFING.md` i tego pliku.

## Jak odtworzyc / zmienic panel
- Edytujesz `Lab6/narzedzia/panel.html`, potem `python Lab6/narzedzia/dodaj_panel.py` wstawia go do `Lab6/smarttour-v1/flows.json`
  (skrypt jest idempotentny: bierze baze z `Lab3/smarttour-lite/flows.json`, dopisuje metryki i zakladke `Panel (UI)`).
- W Dockerze flows sa kopiowane tylko przy pierwszym starcie: po zmianie `docker compose down -v` i `docker compose up`.

## Dziennik
- 2026-12-05: utworzono plan, skopiowano `Lab3/smarttour-lite/` do `Lab6/smarttour-v1/`, napisano `Lab6/narzedzia/panel.html` i `Lab6/narzedzia/dodaj_panel.py`, wygenerowano `Lab6/smarttour-v1/flows.json` (84 wezly).
- 2026-12-05: sprawdzono regresje (`test_scenariuszy.js`: 0 roznic dla 16/16 scenariuszy) oraz metryki planu (`count`, `travel_min`, `indoor`, `outdoor`, `free_min`, `ms`).
- 2026-12-05: test e2e w lokalnym Node-RED + headless Chrome przeszedl dla wszystkich kluczowych krokow demo (Para: 15 wiadomosci; Deszcz: 17 wiadomosci, baner + znaczniki `ZOSTAJE`/`NOWE`/`PRZESUNIĘTE`/`USUNIĘTE` + zakreskowana os czasu; Deszcz x2 i Festiwal dla Rodziny: 2 wiadomosci i komunikat `MONITOR: BEZ ZMIAN`; Festiwal dla Pary: przeplanowanie).
- 2026-12-05: po przegladzie zrzutow ekranu poprawiono drobny selektor CSS w logu MQTT (`#log div` -> `#log > div`), zeby opis szczegolow wyswietlal sie pod nadawca/odbiorca zamiast obok; ponownie wygenerowano `flows.json` i potwierdzono regresje.
- 2026-12-05: zaktualizowano `Lab6/smarttour-v1/README.md` i `BRIEFING.md`. **Prace nad panelem HTML zakonczone.** Do zrobienia po stronie zespolu: uruchomienie `docker compose down -v && docker compose up` w `Lab6/smarttour-v1/`, proba generalna demo i przygotowanie slajdow wg `Propozycja_Prezentacji_Lab6.md`.
