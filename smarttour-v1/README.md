# SmartTour v1 (lab 6, wariant A + panel demo)

Finalna wersja Czesci 1 systemu wieloagentowego SmartTour w Node-RED z brokerem MQTT (Mosquitto). Wariant A: agenci decydują regułami i prostymi algorytmami, bez LLM. Dane są przykładowe (10 atrakcji w Gdańsku, pogoda i zdarzenia z Symulatora).

Projekt używa tylko standardowych bloków Node-RED, więc nie trzeba nic doinstalowywać.
Obsługa i podgląd działają w **panelu demo w przeglądarce**: http://localhost:1880/smarttour (a awaryjnie nadal w panelu Debug edytora Node-RED: http://localhost:1880).

## Co się zmieniło względem lab 3

- nowa zakładka **Panel (UI)** serwująca stronę demo `http://localhost:1880/smarttour` (cienki klient na WebSocket + osobne połączenie MQTT `Mosquitto (panel)`),
- **metryki planu** w odpowiedzi Koordynatora (`count`, `travel_min`, `indoor`, `outdoor`, `free_min`, `ms`) pod późniejsze porównanie wariantu A z wariantem B (LLM),
- logika wszystkich 8 agentów bez zmian (16/16 scenariuszy daje identyczne plany jak w lab 3).

## Zakładki

| Zakładka | Rola |
|---|---|
| Użytkownik | przyciski „zaplanuj dzień”, podgląd planu i powiadomień |
| Symulator | udaje źródła danych: pogodę, tłok, zamknięcia, wydarzenia |
| Panel (UI) | strona demo `http://localhost:1880/smarttour` (cienki klient podpięty pod MQTT) |
| Koordynator | odpytuje agentów w stałej kolejności i publikuje plan |
| Profil | preferencje użytkownika jako wagi typów atrakcji |
| Pogoda | ocenia warunki na zewnątrz, wysyła alerty pogodowe |
| Atrakcje | baza atrakcji, zamknięcia, wydarzenia |
| Tłum i Transport | obłożenie atrakcji i czasy przejść |
| Rekomendacje | ranking atrakcji według wzoru oceny |
| Planowanie | układa plan dnia algorytmem zachłannym |
| Monitor | po alercie decyduje, czy plan trzeba zmienić |
| Podgląd | wszystkie wiadomości w panelu Debug (domyślnie wyłączony) |

## Uruchomienie

**Docker:** w tym folderze uruchom `docker compose up` (lub po zmianie `flows.json`: `docker compose down -v && docker compose up`).
- Panel demo: http://localhost:1880/smarttour
- Edytor Node-RED: http://localhost:1880

Zakładki wczytają się same przy pierwszym starcie. Jeśli działa jeszcze wersja z lab 3 albo lab 5, najpierw zatrzymaj ją poleceniem `docker compose down` w jej folderze, bo używa tych samych portów (1880 i 1883).

**Bez Dockera:**
1. Uruchom Mosquitto na porcie 1883.
2. Uruchom Node-RED poleceniem `node-red`.
3. Otwórz http://localhost:1880. Jeśli są tam stare zakładki, usuń je (dwuklik na nazwie zakładki, potem Delete). Inaczej każdy agent będzie działał dwa razy.
4. Wybierz **☰ → Import**, wskaż `flows.json`, kliknij **Import**, a potem **Deploy**.
5. Otwórz panel demo: http://localhost:1880/smarttour.

Pod blokami MQTT powinien być zielony napis `connected`. Jeśli zamiast niego jest `connecting`, zrestartuj Mosquitto (w terminalu administratora: `net stop mosquitto`, potem `net start mosquitto`).

## Użycie (panel demo)

1. Otwórz http://localhost:1880/smarttour (w prawym górnym rogu powinno być zielone `połączono z Node-RED`).
2. Wybierz profil (**Rodzina** albo **Para**) i kliknij **Zaplanuj dzień (10:00-18:00)**. W środku pojawi się plan dnia, oś czasu i metryki, a po prawej ruch 15 wiadomości MQTT.
3. Kliknij jeden ze scenariuszy po lewej, np. **Deszcz od 12:00**. Pojawi się żółty baner powiadomienia, zaktualizowana oś czasu (ze znacznikami `ZOSTAJE`, `NOWE`, `PRZESUNIĘTE`, `USUNIĘTE`) i 17 wiadomości po prawej.
4. Przed następnym scenariuszem kliknij **Reset: pogodnie, bez zdarzeń** i zaplanuj dzień od nowa.

Alternatywnie nadal działają przyciski w zakładkach **Użytkownik** i **Symulator** w edytorze Node-RED (panel Debug).

Pod blokiem `agent monitorujący` w zakładce Monitor widać, co Monitor zrobił z ostatnim alertem, np. „alert rain: przeplanowanie od 12:00” albo „alert event: bez zmian w planie”.

## Co robi każdy scenariusz

Wyniki dla planu ułożonego w pogodny dzień. Są powtarzalne: te same kliknięcia zawsze dają ten sam plan.

| Przycisk w Symulatorze | Profil rodzina | Profil para |
|---|---|---|
| deszcz od 12:00 | z planu wypada Długi Targ | Park Oliwski zamieniony na Bazylikę Mariacką |
| upał 12:00-16:00 | Długi Targ przesunięty z 14:00 na 16:40 | Park Oliwski i Żuraw zamienione na Bazylikę i Długi Targ po 16:00 |
| smog od 12:00 | jak przy deszczu | jak przy deszczu |
| silny wiatr od 12:00 | jak przy deszczu | jak przy deszczu |
| pogoda plażowa od 13:00 | po południu Plaża Brzeźno i Park Oliwski | bez zmian, plaża już jest w planie |
| tłok w Hali Targowej | Hala Targowa wypada z planu | Hala Targowa zamieniona na Długi Targ |
| zamknięty Żuraw | Żuraw wypada z planu | Żuraw wypada z planu |
| festiwal 14:00-18:00 | bez zmian, rodzina ma niską wagę rozrywki | festiwal trafia do planu o 14:20 |

## Tematy MQTT

| Temat | Nadawca → odbiorca |
|---|---|
| `smarttour/user/u1/request` | Użytkownik → Koordynator |
| `smarttour/agent/{agent}/req` | Koordynator → agent |
| `smarttour/agent/{agent}/res` | agent → Koordynator |
| `smarttour/src/weather`, `src/crowd`, `src/closures`, `src/events` | Symulator → Pogoda, Tłum, Atrakcje |
| `smarttour/weather/alert` | Pogoda → Monitor |
| `smarttour/crowd/alert` | Tłum i Transport → Monitor |
| `smarttour/attractions/alert` | Atrakcje → Monitor |
| `smarttour/monitor/replan` | Monitor → Koordynator |
| `smarttour/user/u1/plan` | Koordynator → Użytkownik, Monitor |
| `smarttour/user/u1/notify` | Koordynator → Użytkownik |

`{agent}` to `profile`, `weather`, `attractions`, `crowd`, `recommend` albo `planner`.

Każda wiadomość między agentami ma tę samą postać:

```json
{ "from": "coordinator", "to": "weather", "type": "request", "correlation_id": "run-1", "payload": { } }
```

Szczegółowy opis agentów i algorytmów jest w pliku `WYJASNIENIE.md`.
