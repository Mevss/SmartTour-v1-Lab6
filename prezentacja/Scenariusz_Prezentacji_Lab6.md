# SmartTour: scenariusz prezentacji na Lab 6 (9 slajdów, ~10 minut, 3 osoby)

Tekst do prezentacji końcowej Części 1 (Wariant A, bez LLM). Każdy slajd ma krótkie hasło, co na nim widać, oraz część **„Co mówimy”** - napisaną prosto, w naturalnym stylu, do powiedzenia własnymi słowami. Zaraz po slajdzie 9 przechodzimy do krótkiego (3-4 min) demo na żywo.

## Podział

| # | Slajd | Czas | Osoba |
|---|---|---|---|
| 1 | Tytuł i skończona Część 1 | 0:40 | 1 |
| 2 | Architektura 3-warstwowa i 8 agentów | 1:20 | 1 |
| 3 | Komunikacja MQTT, kontrakt i zewnętrzne API | 1:15 | 1 |
| 4 | Orkiestracja: pipeline planowania (15 wiadomości) | 1:10 | 2 |
| 5 | Proaktywność: Monitor, horyzont 2h i strefy tłoku | 1:20 | 2 |
| 6 | Logika decyzyjna bez LLM (wzór + reguły) | 1:10 | 2 |
| 7 | Kluczowe decyzje architektoniczne (Trade-offs) | 1:15 | 3 |
| 8 | Weryfikacja, metryki i znane ograniczenia | 1:00 | 3 |
| 9 | Most do Części 2 (Wariant B - LLM) | 0:50 | 3 |

Każda osoba ma trzy slajdy i swój blok:
- **Osoba 1 (~3:15):** co powstało, jak system jest zbudowany i jak rozmawia przez MQTT + zewnętrzne API.
- **Osoba 2 (~3:40):** jak płynie planowanie, jak działa proaktywność bez spamu i jak agenci liczą decyzje.
- **Osoba 3 (~3:05 + demo):** dlaczego wybraliśmy takie kompromisy, co sprawdziliśmy, jakie są ograniczenia i jak przechodzimy do LLM.

---

## Slajd 1. Tytuł i skończona Część 1 (0:40, osoba 1)

**Na slajdzie:** SmartTour (Gdańsk), Część 1 (Wariant A, bez LLM), jedno zdanie o celu, przykładowe powiadomienie, trzy liczby: 8 agentów, 72 realne miejsca w Gdańsku, 3 darmowe API (Open-Meteo, OSRM, OSM).

**Co mówimy**

Nasz temat to inteligentna turystyka w Gdańsku. Kiedy zwiedzamy miasto, plan układamy zwykle raz, rano. Potem w ciągu dnia zaczyna padać, robi się tłok albo jakaś atrakcja jest zamknięta i plan przestaje mieć sens. SmartTour to rozwiązuje: układa plan dnia pod profil użytkownika, wybrany środek transportu, prognozę pogody i obłożenie, a potem sam pilnuje go w trakcie dnia. Gdy warunki się zmienią, automatycznie przelicza resztę dnia i wysyła krótkie powiadomienie.

Przy okazji system omija zatłoczone miejsca i strefy dużych imprez, więc ruch rozkłada się po mieście, na czym korzystają też mieszkańcy. Pokazujemy ukończoną pierwszą część projektu, czyli wariant klasyczny bez modeli LLM - z bazą 72 realnych miejsc w Gdańsku, aplikacją webową z mapą oraz podpiętym prawdziwym API pogodowym.

---

## Slajd 2. Architektura 3-warstwowa i 8 agentów (1:20, osoba 1)

**Na slajdzie:** Główny schemat blokowy: Otoczenie (Panel HTML 2 taby + Leaflet/OSRM, Symulator + Open-Meteo) <-> Broker MQTT (Mosquitto) <-> 3 warstwy: Sterowanie (Koordynator, Monitor), Decyzje (Rekomendacje, Planowanie), Dane (Profil, Pogoda, Atrakcje, Tłum i Transport).

**Co mówimy**

Rdzeń systemu to osiem małych agentów podzielonych na trzy warstwy. Agenci danych wiedzą, co dzieje się w mieście: Profil zna wagi zainteresowań, Pogoda ocenia komfort na zewnątrz i wykrywa alerty, Atrakcje trzymają wpisaną na sztywno bazę 72 realnych miejsc w Gdańsku oraz obsługują zamknięcia i wydarzenia, a Tłum i Transport liczy obłożenie godzina po godzinie oraz czasy przejść.

Wyżej mamy dwóch agentów decyzji: Rekomendacje oceniają każdą atrakcję na każdą godzinę, a Planowanie układa z tego harmonogram. Na samej górze jest warstwa sterowania: Koordynator skleja cały plan w stałej kolejności, a Monitor czuwa nad zmianami w trakcie dnia.

Najważniejsza zasada architektury jest taka, że żaden agent nie wywołuje drugiego wprost. Wszystko idzie przez broker MQTT Mosquitto, a w Node-RED jeden agent to jedna zakładka z własnym stanem.

Z boku stoi otoczenie, które nie jest częścią logiki agentów: nasz panel HTML i źródła danych. Panel jest cienkim klientem - sam niczego nie liczy, tylko wysyła polecenia i rysuje to, co przeleci przez broker. Ważny szczegół techniczny: panel nasłuchuje wszystkich tematów na osobnym połączeniu z brokerem, bo w Node-RED wspólne połączenie z agentami dublowałoby wiadomości.

---

## Slajd 3. Komunikacja MQTT, kontrakt i zewnętrzne API (1:15, osoba 1)

**Na slajdzie:** Zestawienie wzorców i tematów (`agent/*/req,res`, `*/alert`, `monitor/replan`, `user/u1/*`, surowe `src/*`) + 5 pól wspólnej koperty JSON (`from`, `to`, `type`, `correlation_id`, `payload`).

**Co mówimy**

Na jednej szynie MQTT łączymy dwa wzorce komunikacji. Pierwszy to pytanie i odpowiedź między Koordynatorem a agentami. Każda wiadomość ma tę samą pięciopolową kopertę JSON, a najważniejsze pole to `correlation_id`, czyli numer sprawy. Dzięki niemu Koordynator nie pomiesza odpowiedzi ze starego i nowego planowania.

Drugi wzorzec to klasyczne publish-subscribe dla zdarzeń. Agenci danych publikują alerty i nie wiedzą, kto ich słucha. Monitor je odbiera i decyduje, czy trzeba coś zmieniać.

Świadomie oddzieliliśmy też surowe tematy `src/*`, które nie mają koperty i udają zewnętrzne API. Praktyczny dowód na to, że taka separacja działa: podpięliśmy prawdziwą pogodę z Open-Meteo dla Gdańska trzema standardowymi blokami w zakładce Symulatora, bez zmiany ani jednej linijki w agencie Pogody ani w pozostałych siedmiu agentach.

Podobnie działa temat `src/events` - niezależnie nasłuchują go Atrakcje, żeby dodać na przykład festiwal, oraz Tłum i Transport, żeby policzyć strefę tłoku wokół imprezy masowej. A po stronie przeglądarki panel korzysta z darmowych kafelków OpenStreetMap i serwera OSRM do rysowania prawdziwych tras ulicami, z automatycznym przejściem na proste odcinki, gdyby zabrakło sieci.

---

## Slajd 4. Orkiestracja: pipeline planowania (1:10, osoba 2)

**Na slajdzie:** Schemat przepływu od `Użytkownik / Monitor` przez `Koordynator` -> Krok 1 równolegle (`Profil || Pogoda || Atrakcje`) -> `Tłum i Transport` -> `Rekomendacje` -> `Planowanie` -> `plan + metryki + why + notify`.

**Co mówimy**

Zobaczmy, co dzieje się po kliknięciu „Zaplanuj dzień”. Jedno żądanie zawsze uruchamia dokładnie 15 wiadomości w tej samej kolejności.

Koordynator nadaje sprawie numer i w pierwszym kroku pyta równolegle trzech agentów: Profil, Pogodę i Atrakcje. Pyta ich naraz, bo ich dane nie zależą od siebie. Kiedy wrócą wszystkie trzy odpowiedzi, Koordynator wysyła listę otwartych atrakcji i wybrany środek transportu do agenta Tłum i Transport, żeby ten policzył godzinowe obłożenie i czasy przejść.

Mając komplet danych, Koordynator pyta Rekomendacje o ranking, a potem Planowanie o gotowy harmonogram. Na końcu dokleja do każdego punktu krótkie rozbicie oceny - dlaczego właśnie to miejsce weszło - oraz metryki planu, takie jak łączny czas przejść i czas liczenia, i publikuje plan razem z powiadomieniem.

Taka stała kolejność daje nam przewidywalność: łatwo sprawdzić, na którym kroku coś nie zadziałało, i łatwo potem zmierzyć czasy w porównaniu z modelami LLM.

---

## Slajd 5. Proaktywność: Monitor, horyzont 2h i strefy tłoku (1:20, osoba 2)

**Na slajdzie:** Schemat decyzyjny pętli (`src/*` -> Agent danych -> `alert` -> Monitor -> `NIE: cisza, 2 wiad.` vs `TAK: replan z fixed -> ten sam pipeline, 17 wiad.`) + krótka tabela warunków reakcji.

**Co mówimy**

Gdy plan jest już ułożony, zaczyna się proaktywna praca systemu. Zmiana w świecie wpada na temat `src/*`, agent danych sprawdza próg i publikuje alert. Dalej wszystko zależy od Monitora, który pamięta aktualny plan i bieżącą godzinę z zegara.

Najważniejsza rzecz: Monitor nie reaguje ślepo na każdy alert. Jeśli pada, ale w planie po południu mamy same muzea, Monitor milczy i kończy się na dwóch wiadomościach. Jeśli w mieście jest festiwal muzyczny, a użytkownik ma niską wagę rozrywki, też jest cisza.

Dodaliśmy też dwie bardziej realistyczne reguły dla tłoku. Po pierwsze: tłok bieżący jest chwilowy, więc Monitor ma dwugodzinny horyzont. Jeśli o 10:00 zrobi się tłok w miejscu zaplanowanym na 17:00, Monitor go zignoruje, bo do wieczora kolejka się rozładuje. Reaguje dopiero wtedy, gdy punkt jest w ciągu dwóch godzin albo gdy tłok jest zaplanowany na konkretne godziny.

Po drugie: dla dużych imprez masowych agent Tłum podbija obłożenie wszystkich atrakcji w wybranym promieniu, na przykład 350 metrów, i wysyła jeden zbiorczy alert. Monitor zamraża odbyte punkty sprzed zmiany i uruchamia dokładnie ten sam pipeline Koordynatora dla reszty dnia. Nie potrzebowaliśmy drugiego algorytmu do poprawek - cała reakcja to 17 wiadomości.

---

## Slajd 6. Logika decyzyjna bez LLM (1:10, osoba 2)

**Na slajdzie:** 3 bloki (Dane: progi pogody w tym zima i nasilenie + zasięg transportu; Rekomendacje: wzór `waga * pogoda * (1 - tłok[h])`; Planowanie: algorytm zachłanny + reguły obiadu i zakaz 2× gastro).

**Co mówimy**

W Wariancie A każda decyzja jest jawna i policzalna - bez czarnej skrzynki.

Pogoda nie działa zero-jedynkowo. Mżawka 35 procent nie wysyła alertu, tylko lekko obniża ocenę pleneru; ulewa 95 procent wyrzuca plener całkowicie. Podobnie z temperaturą, co ma znaczenie teraz zimą: przy 2 stopniach wnętrza wygrywają, plaża dostaje mocną karę, ale krótki spacer wciąż może wejść. Dopiero silny mróz poniżej minus 5 stopni wysyła alert i przenosi cały plan pod dach.

Rekomendacje liczą ocenę jednym wzorem: waga z profilu razy dopasowanie pogody razy jeden minus tłok w danej godzinie. Dzięki temu ostatniemu składnikowi zatłoczone miejsca automatycznie spadają w rankingu, więc system stale rozprasza ruch po mieście.

Planowanie układa dzień algorytmem zachłannym. Pilnuje godzin otwarcia, zasięgu dla wybranego transportu - do 3 kilometrów pieszo i 8,5 kilometra rowerem - oraz bierze najgorszą godzinę w trakcie wizyty, żeby nie wysłać nikogo na spacer tuż przed ulewą. Dołożyliśmy też proste reguły życiowe: maksymalnie jeden pełny obiad w okolicach wybranej godziny, zakaz dwóch miejsc gastronomicznych pod rząd - żeby kawiarnia nie stała zaraz przed barem - i stały pięciominutowy bufor na każde przejście.

---

## Slajd 7. Kluczowe decyzje architektoniczne (1:15, osoba 3)

**Na slajdzie:** Czysta tabela 6 decyzji (`Obszar | Rozwiązanie | Alternatywa | Uzasadnienie`).

**Co mówimy**

Ten slajd zbiera nasze najważniejsze decyzje architektoniczne i to, z czego świadomie zrezygnowaliśmy.

Komunikacja przez broker MQTT ze wspólną kopertą JSON daje nam luźne powiązanie: agenci nie znają się nawzajem, więc pojedynczego agenta można podmienić bez ruszania reszty. Zamiast pełnej autonomii każdego agenta postawiliśmy na stały pipeline w Koordynatorze - jest przewidywalny i prosty do debugowania. Zamiast ciężkiego solvera optymalizacyjnego użyliśmy algorytmu zachłannego: przy naszych 72 miejscach liczy plan w kilkanaście milisekund, nigdy nie łamie godzin otwarcia i każdy wybór umiemy wytłumaczyć jednym wzorem.

Zamiast zegara tykającego w czasie rzeczywistym mamy ręczny zegar z krokami co pół godziny i godzinę. Dzięki temu w każdej chwili możemy sprawdzić zachowanie systemu o różnych porach dnia, a testy są w pełni powtarzalne. Same lokacje nie pochodzą z zewnętrznego API - 72 realne miejsca w Gdańsku z prawdziwymi współrzędnymi GPS są u nas wpisane na sztywno (hardcoded), zamiast pobierać niejednorodne dane z Overpassa czy ciężki rozkład GTFS. Prawdziwe API podpięliśmy tam, gdzie daje największy zysk bez ryzyka: Open-Meteo do pogody i OSRM do tras na mapie.

Oczywiście znamy koszt tych wyborów: algorytm zachłanny nie gwarantuje globalnie optymalnej trasy, a jeden Koordynator jest centralnym punktem sterowania. W skali całego miasta skalowalibyśmy go po prostu wieloma bezstanowymi instancjami z podziałem po identyfikatorze użytkownika w temacie MQTT.

---

## Slajd 8. Weryfikacja, metryki i znane ograniczenia (1:00, osoba 3)

**Na slajdzie:** Zestawienie przetestowanych scenariuszy (Rodzina vs Para, Pieszo vs Auto, Zima 2°C vs Mróz -8°C, Mżawka vs Ulewa, Tłok za >2h vs okno `od-do`, Strefa 350 m, Obiad vs bez obiadu), metryki planu oraz 4 znane ograniczenia.

**Co mówimy**

System zweryfikowaliśmy na powtarzalnych scenariuszach dla obu profili, trzech trybów transportu i wszystkich typów zdarzeń. Dla każdego planu Koordynator zwraca gotowy zestaw metryk: liczbę punktów, łączny czas przejść, podział na wnętrza i plener, wolny czas oraz czas liczenia, który mieści się w kilkunastu milisekundach.

Mówimy też wprost o czterech ograniczeniach Wariantu A. Po pierwsze, algorytm zachłanny nie cofa raz podjętych decyzji. Po drugie, tryb Rower nie reaguje jeszcze sam na deszcz albo mróz - nie proponuje przesiadki na komunikację. Po trzecie, Koordynator nie ma w tej wersji limitu czasu na odpowiedź agenta, bo w lokalnym Node-RED odpowiedzi są natychmiastowe; timeouty i fallback dodajemy dopiero dla LLM. Po czwarte, bazowy tłok w atrakcjach jest szacowany, bo nie ma publicznego darmowego API z długością kolejek.

---

## Slajd 9. Most do Części 2: Wariant B - LLM (0:50, osoba 3)

**Na slajdzie:** Dwie kolumny: „Zostaje bez zmian” (Mosquitto, tematy, koperta, Koordynator, 3 agentów danych, 72 miejsca, Open-Meteo, cały 2-tabowy panel z mapą) vs „Podmieniamy na LLM (LangGraph + Python)” (`Profil`, `Rekomendacje`, `Planowanie`, `Monitor` + fallback do reguł A) + kryteria porównania A vs B.

**Co mówimy**

Wszystko, co dziś pokazaliśmy, jest gotowym fundamentem pod drugą część projektu z modelami LLM. Najważniejsze jest to, ile rzeczy zostaje bez żadnych zmian: broker Mosquitto, wszystkie tematy i koperta JSON, Koordynator, trzech agentów danych, baza 72 miejsc, Open-Meteo oraz cały nasz panel z mapą.

Podmieniamy tylko wnętrze czterech agentów - Profilu, Rekomendacji, Planowania i Monitora - na grafy w LangGraph w Pythonie, przy czym każdy ma fallback do reguł z Wariantu A. Dzięki temu będziemy mogli uczciwie porównać oba warianty na tych samych scenariuszach pod kątem naruszeń ograniczeń, czasu przejść, czasu odpowiedzi, kosztu, powtarzalności i jakości uzasadnień.

Tyle teorii - teraz przełączymy okno i pokażemy na żywo, jak to działa.

---

## Pytania, które mogą paść (ściągawka)

- **Gdzie tu inteligencja, skoro nie ma AI?** W jawnych regułach, ciągłej funkcji komfortu pogody, wzorze z rozpraszaniem ruchu `(1 - tłok)`, regułach domenowych (obiad, zakaz 2× gastro, zasięg) i kontekstowym filtrowaniu w Monitorze (w tym horyzont 2h).
- **Skąd bierzecie dane i jakie macie prawdziwe API?** Trzy darmowe API bez kluczy: Open-Meteo (prawdziwa 24h pogoda dla Gdańska w Node-RED), OSRM (prawdziwe trasy ulicami w przeglądarce) i OpenStreetMap/Leaflet (kafelki mapy). Same 72 atrakcje to realne miejsca w Gdańsku z prawdziwymi współrzędnymi GPS, ale wpisane na sztywno (hardcoded) w kodzie agenta; bazowy tłok jest szacowany.
- **Co, jeśli w sali nie ma internetu?** Cała logika działa lokalnie w Dockerze. Bez sieci OSRM automatycznie spada do przerywanych odcinków prostych, a panel pokazuje oś czasu, karty, metryki i log MQTT normalnie.
- **Co, jeśli klikniemy tłok na atrakcję zaplanowaną dopiero za 6 godzin?** Tłok bieżący ma horyzont `<= 2h` od aktualnej godziny zegara, więc Monitor go zignoruje. Jeśli tłok jest zaplanowany na konkretne godziny (np. `15:00-18:00`), Monitor sprawdza nakładanie okien i reaguje od razu.
- **Co, jeśli wszędzie jest tłok?** Przy umiarkowanym tłoku ranking wybiera najmniej zatłoczone miejsca. Przy skrajnym tłoku wszędzie (`0.95`) oceny spadają poniżej progu `0.15` i system świadomie nie wciska miejsc na siłę.
- **Co robi zimna pogoda i czy rower na nią reaguje?** Przy `0-4°C` komfort pleneru spada do `0.50` i plaża dostaje karę (wygrywają wnętrza, ale krótki spacer może wejść). Przy `≤ -5°C` leci alert `cold` i wszystko idzie pod dach. Rower na razie nie reaguje na pogodę - to świadome ograniczenie i dobry kierunek rozwoju.
- **Co, jeśli przyjdą dwie strefy tłoku albo dwa alerty naraz?** Dla wielu stref tłoku agent `Tłum` sumuje ich wpływ i wysyła jeden zbiorczy alert `crowd_zone` (1 przeplanowanie = 17 wiadomości). Dla dwóch różnych alertów każde uruchamia osobny przebieg z własnym `correlation_id`, a nowszy wynik wygrywa.
