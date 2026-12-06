# SmartTour - Lab 6: propozycja struktury prezentacji (Czesc 1, bez LLM)

**Zalozenia**
- ~10 min slajdy + 3-4 min demo (scenariusz w `Demo_na_zywo_Lab6.md`).
- 9 slajdow, 3 osoby po 3 slajdy.
- Pod prowadzacego: architektura, schematy blokowe, przeplyw wiadomosci, **dlaczego tak, a nie inaczej**. Bez kodu.

**Czym ta prezentacja ma sie roznic od Lab 3?** Na Lab 3 pokazalismy *koncept* (agenci, dane, pipeline).
Prowadzacy to widzial, wiec teraz nie opowiadamy tego samego od zera. Akcenty:
- **skonczony system** (zweryfikowany, 16/16 scenariuszy),
- **decyzje i kompromisy** (co wycielismy i dlaczego, jakie alternatywy odrzucilismy),
- **ograniczenia** powiedziane wprost,
- **most do Czesci 2** (co zostaje, co podmieniamy).

Schematy ponizej sa w Mermaid: wkleic do https://mermaid.live i wyeksportowac do PNG/SVG na slajd.
Kolory warstw (na wszystkich schematach i w panelu demo): **dane = niebieski, decyzje = zielony, sterowanie = pomaranczowy**, broker = szary.

---

## Podzial

| # | Slajd | Czas | Osoba | Glowny schemat |
|---|---|---|---|---|
| 1 | Tytul: problem i wynik Czesci 1 | 0:40 | 1 | ramka z powiadomieniem |
| 2 | Droga do wersji koncowej (Lab 1 -> Lab 6) | 1:00 | 1 | os czasu z decyzjami |
| 3 | Architektura: 3 warstwy, 8 agentow, broker | 1:20 | 1 | **schemat blokowy** |
| 4 | Kontrakt komunikacji: tematy, koperta, 2 wzorce | 1:00 | 2 | drzewo tematow |
| 5 | Pipeline planowania (15 wiadomosci) | 1:10 | 2 | **diagram sekwencji** |
| 6 | Proaktywnosc: alert -> Monitor -> replan | 1:20 | 2 | **schemat decyzyjny Monitora** |
| 7 | Logika decyzyjna bez LLM | 1:00 | 3 | 3 bloki: progi, wzor, zachlanny |
| 8 | Decyzje architektoniczne i kompromisy | 1:20 | 3 | tabela trade-offow |
| 9 | Weryfikacja, ograniczenia, most do wariantu B -> demo | 1:10 | 3 | macierz scenariuszy + A/B |

Lacznie ok. 10:00 (osoba 1: 3:00, osoba 2: 3:30, osoba 3: 3:30). Demo prowadzi osoba 3 (albo ta, ktora najlepiej zna Node-RED), a pozostali komentuja.

---

## Slajd 1. SmartTour: Czesc 1 zakonczona (0:40, osoba 1)

**Na slajdzie**
- SmartTour: wieloagentowy system planu dnia w Gdansku
- Jedno zdanie: uklada plan pod profil, pogode i tlok, a potem **sam go poprawia**, gdy warunki sie zmienia.
- Ramka z powiadomieniem: *"O 12:00 zacznie padac. Zamiast: Park Oliwski. Proponuje: Bazylika Mariacka (15:30)."*
- 3 liczby w kafelkach: **8 agentow | 8 dzialan proaktywnych | 16/16 scenariuszy zweryfikowanych**
- Sklad, data

**Co mowimy**: Czesc 1 jest skonczona. Nie bedziemy powtarzac calego konceptu z Lab 3; pokazemy, jak system jest zbudowany, dlaczego tak, i na koncu dzialajace demo.

---

## Slajd 2. Droga do wersji koncowej (1:00, osoba 1)

**Na slajdzie**

```mermaid
flowchart LR
  L1["Lab 1: koncept<br/>8 agentow, 12 dzialan"] --> L2["Lab 2: pierwsza wersja<br/>zegar, dashboard, 15 atrakcji"]
  L2 -->|"za duzo do wyjasnienia"| L3["Lab 3: lite<br/>8 agentow, 8 dzialan, Debug"]
  L3 --> L6["Lab 6: wersja koncowa<br/>panel demo, metryki, testy"]
  L6 -.->|"te same tematy MQTT"| B["Czesc 2: LLM<br/>(Lab 5, w toku)"]
```

Pod spodem 3 punkty "co wycielismy i dlaczego":
- zegar symulacji -> zdarzenia z godzina (powtarzalnosc),
- 12 -> 8 dzialan proaktywnych (reszta to ten sam mechanizm, nic nowego architektonicznie),
- ciezki dashboard -> cienki panel na tych samych tematach MQTT.

**Co mowimy**: pierwsza wersja dzialala, ale byla za duza, zeby ja zrozumiec i obronic. Upraszczalismy wedlug jednej zasady: zostaje to, co pokazuje inna ceche systemu wieloagentowego.

---

## Slajd 3. Architektura (1:20, osoba 1)

**Na slajdzie: glowny schemat blokowy**

```mermaid
flowchart TB
  subgraph OT["Otoczenie"]
    UI["Uzytkownik / Panel demo"]
    SYM["Symulator zrodel<br/>(pogoda, tlok, zamkniecia, wydarzenia)"]
  end
  BR(("Broker MQTT<br/>Mosquitto"))
  subgraph ST["Sterowanie"]
    KO["Koordynator"]
    MO["Monitor"]
  end
  subgraph DE["Decyzje"]
    RE["Rekomendacje"]
    PL["Planowanie"]
  end
  subgraph DA["Dane"]
    PR["Profil"]
    PO["Pogoda"]
    AT["Atrakcje"]
    TT["Tlum i Transport"]
  end
  UI <--> BR
  SYM --> BR
  BR <--> ST
  BR <--> DE
  BR <--> DA
  style DA fill:#dbeafe,stroke:#2563eb
  style DE fill:#dcfce7,stroke:#16a34a
  style ST fill:#ffedd5,stroke:#ea580c
  style BR fill:#e5e7eb,stroke:#374151
```

3 uzasadnienia pod schematem:
- **1 agent = 1 odpowiedzialnosc = 1 zakladka Node-RED** (`mqtt in -> function -> mqtt out`), wlasny stan.
- **Zadnych polaczen bezposrednich**: kazda wiadomosc idzie przez broker.
- **Podmienialnosc**: agenta mozna zastapic inna implementacja (np. Python + LLM), jesli zachowa tematy i format.

**Co mowimy**: dane wiedza cos o swiecie, decyzje cos z tego licza, sterowanie pilnuje kolejnosci i czuwa nad planem. Ten podzial nie jest przypadkowy: w Czesci 2 podmieniamy glownie warstwe decyzji i sterowania, a dane zostaja.

---

## Slajd 4. Kontrakt komunikacji (1:00, osoba 2)

**Na slajdzie**

```mermaid
flowchart LR
  ROOT["smarttour/"] --> U["user/u1/<br/>request, plan, notify"]
  ROOT --> AG["agent/{nazwa}/<br/>req, res"]
  ROOT --> SRC["src/<br/>weather, crowd, closures, events"]
  ROOT --> AL["{zrodlo}/alert"]
  ROOT --> RP["monitor/replan"]
```

| Wzorzec | Tematy | Kto |
|---|---|---|
| zapytanie - odpowiedz | `agent/*/req`, `agent/*/res` | Koordynator <-> agenci, wiazane po `correlation_id` |
| zdarzenie (publish/subscribe) | `*/alert`, `monitor/replan` | agenci danych -> Monitor -> Koordynator |
| surowe zrodla | `src/*` (bez koperty) | Symulator, pozniej prawdziwe API |

Koperta (ramka, bez kodu): `from`, `to`, `type` (request/response/alert/replan/plan/notify), `correlation_id`, `payload`.

**Uzasadnienie (ustnie)**:
- `correlation_id` = numer sprawy, odpowiedz ze starego przebiegu nie miesza sie z nowym.
- `src/*` bez koperty i w formacie zblizonym do Open-Meteo: podpiecie prawdziwego API zmienia jeden blok zrodla, a nie agentow.

---

## Slajd 5. Pipeline planowania (1:10, osoba 2)

**Na slajdzie: diagram sekwencji**

```mermaid
sequenceDiagram
  participant U as Uzytkownik
  participant K as Koordynator
  participant D as Profil, Pogoda, Atrakcje
  participant T as Tlum i Transport
  participant R as Rekomendacje
  participant P as Planowanie
  U->>K: request (profil, 10:00-18:00)
  par krok 1 rownolegle
    K->>D: 3 x req
    D-->>K: 3 x res
  end
  K->>T: req (otwarte atrakcje)
  T-->>K: res (oblozenie, czasy przejsc)
  K->>R: req (wagi, pogoda, tlok)
  R-->>K: res (ranking per godzina)
  K->>P: req (ranking, przejscia, fixed)
  P-->>K: res (harmonogram)
  K->>U: plan + notify
```

Podpis: **15 wiadomosci, zawsze w tej samej kolejnosci**.

**Co mowimy**: krok 1 jest rownolegly, bo te trzy dane sa niezalezne. Dalej kazdy krok potrzebuje wyniku poprzedniego. Stala kolejnosc = przewidywalnosc i latwe debugowanie (widac, na ktorym kroku cos stoi). W Czesci 2 to miejsce, gdzie LLM-orkiestrator moglby sam wybierac kolejnosc; swiadomie zaczynamy od stalej.

---

## Slajd 6. Proaktywnosc (1:20, osoba 2)

**Na slajdzie: schemat decyzyjny Monitora**

```mermaid
flowchart TD
  S["Zmiana w swiecie<br/>(src/*)"] --> A["Agent danych:<br/>czy przekroczony prog?"]
  A -->|nie| X1["cisza"]
  A -->|tak| AL["alert"]
  AL --> M{"Monitor:<br/>czy dotyczy planu<br/>albo profilu?"}
  M -->|nie| X2["ignoruje<br/>(brak spamu)"]
  M -->|tak| RP["replan: powod, od kiedy,<br/>ktore punkty"]
  RP --> K["Koordynator:<br/>ten sam pipeline dla reszty dnia,<br/>punkty przed zmiana zostaja"]
  K --> N["nowy plan + powiadomienie<br/>co wypada, co w zamian"]
  style M fill:#ffedd5,stroke:#ea580c
```

Mala tabela obok:

| Alert | Monitor reaguje gdy |
|---|---|
| deszcz, upal, smog, wiatr | w planie jest plener w czasie alertu |
| pogoda plazowa | w planie nie ma plazy |
| tlok, zamkniecie | atrakcja jest w planie |
| wydarzenie | waga typu w profilu >= 0,6 |

Dopisek: rozpraszanie ruchu dziala zawsze, bez alertu (skladnik `1 - tlok` we wzorze).

**Co mowimy**: planowanie na zadanie i reakcja z wlasnej inicjatywy to **ten sam lancuch agentow**, rozni sie tylko tym, kto wysyla pierwsza wiadomosc. Dzieki temu nie bylo drugiego algorytmu "do poprawek". Najwazniejszy jest romb: Monitor filtruje, wiec ten sam festiwal daje plan dla pary i cisze dla rodziny.

---

## Slajd 7. Logika decyzyjna bez LLM (1:00, osoba 3)

**Na slajdzie: 3 bloki, kazdy z jednym zdaniem "dlaczego"**

| Agent | Regula | Dlaczego tak |
|---|---|---|
| Pogoda | progi: opady >= 60%, temp >= 30 C, PM10 >= 100, wiatr >= 50 km/h -> komfort 0-1 na godzine | progi da sie wytlumaczyc i przetestowac |
| Rekomendacje | `ocena = waga profilu x pogoda x (1 - tlok)`, pod dachem pogoda = 0,8 | jeden wzor, trzy czynniki, rozpraszanie ruchu "za darmo" |
| Planowanie | zachlanny: najlepsza wykonalna atrakcja; ocena wizyty = najgorsza godzina w trakcie; -0,1 za 10 min dojscia | szybki, zawsze trzyma godziny otwarcia, kazdy wybor da sie uzasadnic |

Przyklad liczbowy (z Lab 3, jeden wiersz): Westerplatte w sloncu 0,61 vs w deszczu 0,10; ECS pod dachem 0,51.

---

## Slajd 8. Decyzje architektoniczne i kompromisy (1:20, osoba 3)

**Najwazniejszy slajd pod prowadzacego.**

| Obszar | Wybor | Odrzucona alternatywa | Dlaczego |
|---|---|---|---|
| Komunikacja | broker MQTT + wspolna koperta | wywolania bezposrednie / REST | luzne powiazanie, podmiana agenta bez zmian w reszcie |
| Orkiestracja | staly pipeline w Koordynatorze | agenci w pelni autonomiczni (choreografia) | przewidywalnosc, jedno miejsce do debugowania |
| Proaktywnosc | Monitor jako filtr + ten sam pipeline | osobny algorytm poprawek / plan B z gory | mniej kodu, brak zbednych powiadomien |
| Planowanie | algorytm zachlanny | solver (TSP, ILP) | 10 atrakcji, ulamek ms, w pelni wytlumaczalny baseline dla LLM |
| Czas | zdarzenia z godzina | zegar symulacji | 100% powtarzalnosci, demo bez czekania |
| Dane | Symulator na `src/*` | dane wpisane w agentow | gotowosc na prawdziwe API |
| UI | cienki panel na tych samych tematach | logika w dashboardzie | panel nie wie o agentach, zadziala tez z wariantem B |

**Co mowimy**: wybieralismy zawsze prostsze rozwiazanie, ktore da sie wytlumaczyc i porownac z wariantem LLM. Koszt: plan nie jest optymalny, a Koordynator jest jednym punktem sterowania (przy wielu uzytkownikach: wiele instancji, podzial po `user_id` w temacie).

---

## Slajd 9. Weryfikacja, ograniczenia, most do Czesci 2 (1:10, osoba 3)

**Na slajdzie, lewa polowa: weryfikacja**

| Scenariusz | Rodzina | Para |
|---|---|---|
| deszcz / smog / wiatr od 12:00 | wypada Dlugi Targ | Park Oliwski -> Bazylika Mariacka |
| upal 12-16 | Dlugi Targ przesuniety na 16:40 | plener zamieniony, Dlugi Targ po 16:00 |
| pogoda plazowa | plaza i park po poludniu | bez zmian (plaza juz jest) |
| tlok w Hali / zamkniety Zuraw | punkt wypada | Hala -> Dlugi Targ / Zuraw wypada |
| festiwal 14-18 | **bez zmian (filtr profilu)** | **festiwal o 14:20** |

Podpis: 16/16 zgodnych, wyniki powtarzalne, sprawdzane automatycznie (`test_scenariuszy.js`).

**Prawa polowa: ograniczenia + most do B**
- Ograniczenia (wprost): plan nie jest optymalny, mozliwe "dziury" na koncu dnia, profile na sztywno, dane symulowane.
- Zostaje w Czesci 2: broker, tematy, koperta, Koordynator, agenci danych, panel, scenariusze testowe.
- Podmieniamy: Profil, Rekomendacje, Planowanie, Monitor -> LLM (LangGraph), z fallbackiem do regul z wariantu A.
- Porownanie A vs B na tych samych 16 scenariuszach: naruszenia ograniczen, czas przejsc, czas odpowiedzi, koszt, powtarzalnosc, jakosc uzasadnien.

**Przejscie**: "Teraz pokazemy to na zywo."

---

## Bank odpowiedzi na pytania

1. **Czym to sie rozni od zwyklego programu z funkcjami?** Agenci nie znaja swoich adresow ani implementacji, maja wlasny stan (Monitor pamieta plan, Pogoda ostatnia prognoze) i dzialaja z wlasnej inicjatywy (alert -> replan bez udzialu uzytkownika).
2. **Koordynator to waskie gardlo?** Przy jednym uzytkowniku upraszcza kolejnosc i `correlation_id`. Przy skali: wiele bezstanowych instancji, partycjonowanie po `user_id` w temacie.
3. **Co jesli agent nie odpowie?** Dzis Koordynator czeka (w Node-RED odpowiedzi sa natychmiastowe). W wariancie B timeout i fallback sa juz zrobione.
4. **Dwa alerty naraz?** Kazdy uruchamia osobne przeplanowanie z nowym `correlation_id`; agenci danych pamietaja oba stany, wiec drugi przebieg uwzglednia oba.
5. **Dlaczego zachlanny, a nie optymalizacja?** 10 atrakcji, oceny zmienne godzinowo, wynik w ulamku ms, zawsze trzyma godziny otwarcia. To uczciwy baseline dla LLM.
6. **Skad wagi i progi?** Dobrane recznie, zeby wyniki byly sensowne. Progi pogodowe zblizone do typowych ostrzezen (np. PM10 100).
7. **Czemu rodzina po deszczu ma krotszy plan?** Pozostale atrakcje pod dachem nie mieszcza sie w godzinach otwarcia; algorytm woli krotszy plan niz zamknieta atrakcje albo plener w deszczu.
8. **Czemu przy pogodzie plazowej rodzina idzie na plaze, mimo niskiej wagi?** Swiadome uproszczenie: idealna pogoda plazowa dostaje maksymalna ocene. Dobry przypadek do porownania z LLM.
