# SmartTour lite: co, gdzie i jak (notatki do nauki)

Ten plik jest dla nas, nie do oddania. Ma pomóc zrozumieć projekt na tyle, żeby go wytłumaczyć i odpowiedzieć na pytania.

## 1. Pomysł w trzech zdaniach

System układa plan dnia w Gdańsku na podstawie preferencji użytkownika, pogody i tłoku. Gdy coś się zmieni (deszcz, upał, tłok, zamknięcie, nowe wydarzenie), system sam poprawia plan i wysyła powiadomienie. Każda część systemu to osobny agent, a agenci rozmawiają tylko przez broker MQTT.

## 2. Narzędzia

| Narzędzie | Do czego |
|---|---|
| **Mosquitto** | broker MQTT, czyli poczta. Odbiera wiadomość wysłaną na temat i przekazuje ją wszystkim, którzy ten temat subskrybują. Sam nic nie liczy |
| **Node-RED** | środowisko, w którym budujemy agentów z bloków. Jeden agent to jedna zakładka |
| **Docker** (opcjonalnie) | uruchamia Mosquitto i Node-RED jednym poleceniem |

Dlaczego MQTT, a nie bezpośrednie wywołania? Agenci nie muszą o sobie wiedzieć. Każdy zna tylko tematy, na których słucha i na które pisze. Agenta można wymienić na inną wersję i nikt inny tego nie zauważy, dopóki wiadomości mają ten sam format.

## 3. Bloki Node-RED

W całym projekcie jest tylko pięć rodzajów bloków:

| Blok | Rola |
|---|---|
| `inject` | przycisk: „zaplanuj dzień”, scenariusze Symulatora |
| `mqtt in` | subskrybuje temat MQTT; podpis bloku to temat |
| `mqtt out` | publikuje wiadomość; temat bierze z `msg.topic` |
| `function` | kod JavaScript, czyli logika agenta |
| `debug` | wypisuje wiadomość w panelu Debug |

Każda zakładka agenta wygląda tak samo: bloki `mqtt in` po lewej, jeden blok `function` w środku, jeden `mqtt out` po prawej. Żeby zobaczyć, co agent robi, wystarczy dwuklik na jego bloku `function`.

Rzeczy z Node-RED, które warto umieć nazwać:
- **`msg.topic` i `msg.payload`**: każda wiadomość to obiekt `msg`; `topic` to temat MQTT, `payload` to treść.
- **`context.get` i `context.set`**: pamięć bloku między wiadomościami. Pogoda pamięta tak ostatnią ocenę warunków, Monitor ostatni plan, a Koordynator rozpoczęte planowania.
- **`node.status`**: napis pod blokiem, np. „alert: rain”. Pokazuje, co agent ostatnio zrobił.
- **`+` w temacie** (np. `smarttour/agent/+/res`): dowolne słowo w tym miejscu. Koordynator jednym blokiem słucha odpowiedzi wszystkich agentów, a Monitor jednym blokiem słucha wszystkich alertów (`smarttour/+/alert`).
- **retain**: broker zapamiętuje ostatnią wiadomość na temacie i wysyła ją każdemu nowemu subskrybentowi. Używamy tego tylko dla prognozy pogody.

Pułapka, na którą warto uważać: nie dodawaj bloku `mqtt in` z tematem `smarttour/#` na tym samym połączeniu z brokerem co agenci. Node-RED zaczyna wtedy dostarczać każdą wiadomość dwa razy i każdy agent wszystko robi podwójnie. Dlatego zakładka Podgląd ma własne połączenie o nazwie „Mosquitto (podgląd)”.

## 4. Format wiadomości

Każda wiadomość między agentami ma tę samą kopertę:

```json
{
  "from": "coordinator",
  "to": "weather",
  "type": "request",
  "correlation_id": "run-1",
  "payload": { }
}
```

- `from`, `to`: kto do kogo,
- `type`: `request`, `response`, `alert`, `replan`, `plan`, `notify`,
- `correlation_id`: numer sprawy. Koordynator nadaje każdemu planowaniu kolejny numer i po nim rozpoznaje, które odpowiedzi należą do którego planowania.

Dane z Symulatora (`smarttour/src/...`) nie mają koperty, bo udają surowe dane z zewnętrznych API.

## 5. Agenci: skąd dane, co wchodzi, co wychodzi

### Użytkownik (nie agent)
- **Dane:** kliknięcie przycisku. W prawdziwym systemie byłaby to aplikacja mobilna.
- **Wysyła** na `smarttour/user/u1/request`: `{ "from": "10:00", "to": "18:00", "profile": "rodzina" }`.
- **Odbiera** plan i powiadomienie, wypisuje je w Debug.

### Symulator (nie agent)
- **Dane:** wymyślone. Zastępuje API pogodowe, czujniki tłoku i kalendarz miasta.
- **Wysyła:**
  - `smarttour/src/weather`: cztery tablice po 24 liczby (jedna na godzinę): `rain_probability` w %, `temperature` w °C, `pm10`, `wind` w km/h. Układ jest podobny do odpowiedzi Open-Meteo.
  - `smarttour/src/crowd`: lista pomiarów, np. `[{ "id": "hala_targowa", "level": 0.95 }]`.
  - `smarttour/src/closures`: lista zamkniętych atrakcji, np. `["zuraw"]`.
  - `smarttour/src/events`: lista wydarzeń w tym samym formacie co atrakcje.

### Profil
- **Dane:** dwa profile wpisane w kod. Docelowo formularz albo oceny odwiedzonych miejsc.
- **Wejście:** nazwa profilu.
- **Wyjście:** wagi typów atrakcji od 0 do 1.

| Typ | rodzina | para |
|---|---|---|
| historia | 0,8 | 0,5 |
| sztuka | 0,5 | 0,7 |
| natura | 0,6 | 0,5 |
| plaża | 0,5 | 0,8 |
| gastronomia | 0,6 | 0,8 |
| rozrywka | 0,4 | 0,9 |

### Pogoda
- **Dane:** prognoza z Symulatora, docelowo Open-Meteo.
- **Co liczy:**
  - ocenę warunków na zewnątrz dla każdej godziny: `1 − opady/100`, a przy upale, smogu albo silnym wietrze najwyżej 0,1,
  - godziny z pogodą plażową: od 24 do 30°C, opady poniżej 20%, słaby wiatr, brak smogu.
- **Progi alertów:** opady ≥ 60%, temperatura ≥ 30°C, PM10 ≥ 100, wiatr ≥ 50 km/h.
- **Wyjście proaktywne:** `smarttour/weather/alert`, np. `{ "alert": "rain", "from": "12:00", "to": "24:00", "value": 85 }`. Rodzaje alertów: `rain`, `heat`, `smog`, `wind`, `beach`.
- **Wyjście na pytanie:** `{ "outdoor_comfort": [...], "beach": [...] }`.

### Atrakcje
- **Dane:** lista 10 atrakcji w kodzie (nazwa, typ, pod dachem czy w plenerze, godziny otwarcia, czas zwiedzania, współrzędne). Docelowo OpenStreetMap i kalendarz wydarzeń miasta.
- **Wejście:** okno czasowe, zamknięcia i wydarzenia z Symulatora.
- **Wyjście na pytanie:** atrakcje i wydarzenia otwarte w oknie czasowym, bez zamkniętych.
- **Wyjście proaktywne:** `smarttour/attractions/alert` z `{ "alert": "closed", "id": "zuraw" }` albo `{ "alert": "event", "id": "festiwal", "name": "...", "type": "rozrywka", "from": "14:00", "to": "18:00" }`.
- Wydarzenie to po prostu atrakcja dostępna tylko w podanych godzinach.

### Tłum i Transport
- **Dane:** tabela zwykłego obłożenia atrakcji od 0 do 1 (wartości wymyślone) i pomiary z Symulatora. Darmowego źródła takich danych nie ma.
- **Wejście:** lista atrakcji ze współrzędnymi.
- **Wyjście na pytanie:** obłożenie każdej atrakcji i tabela czasów przejść między każdą parą.
- **Czas przejścia:** odległość w linii prostej razy 1,3. Do 2,5 km idziemy pieszo (4,5 km/h), dalej jedziemy komunikacją (20 km/h plus 10 minut na dojście). Wynik zaokrąglamy w górę do 5 minut.
- **Wyjście proaktywne:** `smarttour/crowd/alert` z `{ "alert": "crowd", "id": "hala_targowa", "level": 0.95 }`, gdy obłożenie ≥ 0,85.

### Rekomendacje
- **Dane:** wagi z Profilu, ocena warunków z Pogody, atrakcje z Atrakcji, obłożenie z Tłumu.
- **Wzór** dla każdej atrakcji i każdej godziny:

  `ocena = waga typu × dopasowanie do pogody × (1 − tłok)`

  Dopasowanie do pogody to 0,8 pod dachem, a w plenerze ocena warunków od Pogody.
- **Wyjątek:** w godzinach z pogodą plażową plaża dostaje ocenę 1.
- **Przykład** (profil rodzina): Westerplatte w słońcu to 0,8 × 0,95 × (1 − 0,2) = 0,61. W deszczu to 0,8 × 0,15 × 0,8 = 0,10. ECS pod dachem to 0,8 × 0,8 × 0,8 = 0,51 niezależnie od pogody.
- **Wyjście:** ranking z oceną dla każdej godziny.

Składnik `(1 − tłok)` to nasze rozpraszanie ruchu: popularne, zatłoczone miejsca dostają niższą ocenę, więc część osób trafia w mniej oblegane.

### Planowanie
- **Dane:** ranking, godziny otwarcia, czasy przejść, okno czasowe, punkty, które mają zostać.
- **Algorytm zachłanny:**
  1. Zaczynamy od początku okna (albo od końca ostatniego punktu, który zostaje).
  2. Dla każdej nieużytej atrakcji liczymy, kiedy do niej dojdziemy i kiedy skończymy. Odrzucamy te, które są wtedy zamknięte albo nie mieszczą się w dniu.
  3. Ocena wizyty to najgorsza godzina w jej trakcie, więc spacer, który zahacza o deszcz, dostaje niską ocenę. Atrakcje z oceną poniżej 0,15 pomijamy.
  4. Od oceny odejmujemy 0,1 za każde 10 minut dojścia i bierzemy najlepszą atrakcję.
  5. Powtarzamy, aż nic więcej się nie zmieści.
- **Wyjście:** lista punktów z godzinami.

### Monitor
- **Dane:** alerty z `smarttour/+/alert` i aktualny plan z `smarttour/user/u1/plan` (razem z wagami profilu).
- **Reguły:**

| Alert | Kiedy Monitor prosi o zmianę planu | Od kiedy planujemy od nowa |
|---|---|---|
| deszcz, upał, smog, wiatr | w planie jest punkt w plenerze, który wypada w czasie alertu | od początku alertu |
| pogoda plażowa | w planie nie ma plaży | od początku alertu |
| tłok, zamknięcie | atrakcja jest w planie | od godziny tej atrakcji |
| wydarzenie | waga typu wydarzenia w profilu ≥ 0,6 | od początku wydarzenia |

- **Wyjście:** `smarttour/monitor/replan`, np. `{ "reason": "rain", "from": "12:00", "affected": ["park_oliwski"], "text": "O 12:00 zacznie padać." }`.
- To agent **proaktywny**: działa, mimo że użytkownik o nic nie prosił. Jeśli alert nie dotyczy planu, Monitor nic nie wysyła.

### Koordynator
- **Dane:** prośby użytkownika, prośby Monitora, odpowiedzi agentów.
- **Stała kolejność:**
  1. równolegle pyta Profil, Pogodę i Atrakcje,
  2. gdy ma trzy odpowiedzi, pyta Tłum i Transport o obłożenie i czasy przejść,
  3. pyta Rekomendacje o ranking,
  4. pyta Planowanie o harmonogram,
  5. publikuje plan i powiadomienie.
- **Przy prośbie Monitora** zostają punkty, które kończą się przed zmianą i których zmiana nie dotyczy. Resztę dnia planuje od nowa tym samym pipeline'em. Agenci danych odpowiadają już inaczej (gorsza pogoda, zamknięta atrakcja, nowe wydarzenie), więc wychodzi inny plan.
- **Powiadomienie:** powód z Monitora, a potem lista tego, co wypadło z planu i co doszło.

## 6. Dwa scenariusze krok po kroku

**Zaplanuj dzień (profil para)**

```
Użytkownik ──request──▶ Koordynator
Koordynator ──req──▶ Profil, Pogoda, Atrakcje     (równolegle)
Profil, Pogoda, Atrakcje ──res──▶ Koordynator
Koordynator ──req──▶ Tłum i Transport ──res──▶ Koordynator
Koordynator ──req──▶ Rekomendacje ──res──▶ Koordynator
Koordynator ──req──▶ Planowanie ──res──▶ Koordynator
Koordynator ──plan, notify──▶ Użytkownik (plan czyta też Monitor)
```

Razem 15 wiadomości. Wynik: Plaża Brzeźno 10:00, Park Oliwski 12:30, Muzeum Narodowe 14:20, Hala Targowa 16:10, Żuraw 17:05.

**Deszcz od 12:00**

```
Symulator ──src/weather──▶ Pogoda
Pogoda ──weather/alert──▶ Monitor
Monitor (Park Oliwski 12:30-13:30 jest w plenerze) ──replan──▶ Koordynator
Koordynator: cały pipeline jeszcze raz, Plaża Brzeźno 10:00-12:00 zostaje
Koordynator ──plan, notify──▶ Użytkownik
```

Wynik: „O 12:00 zacznie padać. Zamiast: Park Oliwski. Proponuję: Bazylika Mariacka (15:30).”

## 7. Co pominęliśmy i dlaczego

| Pominięte | Dlaczego |
|---|---|
| zegar symulacji | zdarzenia mają godzinę wpisaną w scenariusz, więc wynik jest powtarzalny |
| bieżąca godzina | system nie wie, która jest godzina, więc potrafi zmienić też punkt, który „już się odbył” |
| plan B | przeplanowanie pokazuje to samo |
| prawdziwy rozkład komunikacji | czas przejścia liczymy z odległości |
| dashboard | wystarcza panel Debug |
| uczenie profilu | dwa gotowe profile |

## 8. Pytania, które mogą paść

**Gdzie jest inteligencja w wariancie A?** W regułach i algorytmach: progi w Pogodzie, wzór oceny w Rekomendacjach, algorytm zachłanny w Planowaniu, reguły zdarzenie → akcja w Monitorze.

**Co jest proaktywne?** Pogoda, Atrakcje i Tłum same wysyłają alerty, gdy dane się zmienią. Monitor sam decyduje, czy alert dotyczy planu. Użytkownik niczego nie klika.

**Dlaczego Koordynator nie wywołuje agentów bezpośrednio?** Żeby agenci byli niezależni. Każdego da się przetestować osobno, wysyłając mu wiadomość ręcznie, albo zastąpić inną wersją.

**Skąd wiadomo, która odpowiedź pasuje do którego pytania?** Z `correlation_id`.

**Czemu algorytm zachłanny, a nie optymalny?** Jest prosty i szybki, a przy kilkunastu atrakcjach daje sensowne plany. Nie gwarantuje najlepszego planu, bo nigdy nie cofa wcześniejszego wyboru.

**Czemu rodzina zaczyna dzień od Westerplatte?** Pierwszy punkt nie ma kosztu dojścia, bo nie podajemy miejsca startu, a Westerplatte ma najwyższą ocenę. Dodanie punktu startowego to jedno z możliwych ulepszeń.

**Skąd wziąć prawdziwe dane?** Pogoda i jakość powietrza: Open-Meteo (bez klucza API). Atrakcje: OpenStreetMap. Tłok: darmowego źródła nie ma, więc zostaje symulowany.

**Co, jeśli przyjdą dwa alerty naraz?** Każdy uruchamia osobne przeplanowanie. Nasze scenariusze wysyłają po jednym alercie, więc tego nie rozwiązujemy.

## 9. Jak samemu sprawdzić, co się dzieje

- **Panel Debug** pokazuje plan i powiadomienia.
- **Napisy pod blokami `function`** mówią, co agent ostatnio zrobił.
- **Wszystkie wiadomości:** w zakładce Podgląd włącz zielony blok debug (przycisk po jego prawej stronie). Po kliknięciu „zaplanuj dzień” zobaczysz po kolei 15 wiadomości.
- **MQTT Explorer** (osobny program): połącz się z `localhost:1883` i oglądaj drzewo `smarttour/`.
- **Zmiana zachowania:** progi są na górze kodu agenta Pogody (`RULES`), wagi w agencie Profilu (`PROFILES`), atrakcje w agencie Atrakcji (`ATTRACTIONS`), scenariusze w Symulatorze. Po zmianie kliknij Deploy.
