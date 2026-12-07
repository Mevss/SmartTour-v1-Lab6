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
| 7 | Jedna decyzja na liczbach (pojedynek 2 miejsc) | 1:05 | 3 |
| 8 | Z życia brokera MQTT: reakcja w trakcie dnia | 1:10 | 3 |
| 9 | Jeden dzień, 3 różne plany (profil i transport) | 1:00 | 3 |

Każda osoba ma trzy slajdy i swój blok:
- **Osoba 1 (~3:15):** co powstało, jak system jest zbudowany i jak rozmawia przez MQTT + zewnętrzne API.
- **Osoba 2 (~3:40):** jak płynie planowanie, jak działa proaktywność bez spamu i jak agenci liczą decyzje.
- **Osoba 3 (~3:15 + demo):** jak system podejmuje decyzję na konkretnych liczbach, jak wygląda prawdziwa komunikacja MQTT w trakcie dnia i jak profil oraz transport zmieniają gotowy plan.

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

Pogoda nie działa zero-jedynkowo. Mżawka 35 procent nie wysyła alertu, tylko lekko obniża ocenę pleneru; deszcz i ulewa 85 procent wyrzucają plener całkowicie. Podobnie z temperaturą, co ma znaczenie teraz zimą: przy 2 stopniach wnętrza wygrywają, plaża dostaje mocną karę, ale krótki spacer wciąż może wejść. Dopiero silny mróz poniżej minus 5 stopni wysyła alert i przenosi cały plan pod dach.

Rekomendacje liczą ocenę jednym wzorem: waga z profilu razy dopasowanie pogody razy jeden minus tłok w danej godzinie. Dzięki temu ostatniemu składnikowi zatłoczone miejsca automatycznie spadają w rankingu, więc system stale rozprasza ruch po mieście.

Planowanie układa dzień algorytmem zachłannym. Pilnuje godzin otwarcia, zasięgu dla wybranego transportu - do 3 kilometrów pieszo i 8,5 kilometra rowerem - oraz bierze najgorszą godzinę w trakcie wizyty, żeby nie wysłać nikogo na spacer tuż przed ulewą. Dołożyliśmy też proste reguły życiowe: maksymalnie jeden pełny obiad w okolicach wybranej godziny, maksymalnie jedna lżejsza przekąska lub kawiarnia dziennie, zakaz dwóch miejsc gastronomicznych pod rząd i stały pięciominutowy bufor na każde przejście.

---

## Slajd 7. Jedna decyzja na liczbach: pojedynek 2 miejsc o 14:00 (1:05, osoba 3)

**Na slajdzie:** Porównanie `Plaża Brzeźno` (plener) vs `Muzeum II WŚ` (pod dachem) o `14:00` w 3 warunkach: słonecznie (`20°C`, `5%`), mżawka (`35%`) i deszcz/ulewa (`85%`) z dokładnym wyliczeniem wzoru.

**Co mówimy**

Żeby ten wzór nie był tylko abstrakcją, spójrzmy na jedną konkretną decyzję o godzinie 14:00: Plaża Brzeźno w plenerze kontra Muzeum II Wojny Światowej pod dachem.

W zwykły słoneczny dzień komfort na zewnątrz to 0,95, więc plaża wygrywa z wynikiem 0,50 przeciwko 0,36 dla muzeum - a gdyby było ciepło na plażę, powyżej 24 stopni, dostałaby wręcz maksymalną ocenę 1,0.

Teraz co się dzieje, gdy pogoda lekko się psuje? Przy mżawce 35 procent komfort pleneru spada do 0,65, ale próg alertu to 60 procent. Monitor więc w ogóle nie przerywa dnia - leci jedna wiadomość z prognozą i plan zostaje bez zmian, żeby nie denerwować użytkownika drobną chmurką.

Dopiero przy deszczu 85 procent komfort pleneru spada do 0,15. Ocena plaży leci na 0,08, czyli poniżej naszego progu jakości 0,15. Wtedy Monitor reaguje, zamraża to co było przed 12:00 i podmienia plażę na muzeum. I dokładnie to rozbicie oceny widać potem na każdej karcie w aplikacji.

---

## Slajd 8. Z życia brokera MQTT: reakcja w trakcie dnia (1:10, osoba 3)

**Na slajdzie:** 5 kroków prawdziwej komunikacji MQTT dla typowego scenariusza „Zaczyna padać od 12:00” (zegar na `11:30`): `src/weather` -> `Pogoda` -> `weather/alert` (skrócony JSON koperty) -> `Monitor` -> `monitor/replan` -> `Koordynator` -> `plan` + `notify`.

**Co mówimy**

Zobaczmy teraz, co dokładnie przelatuje przez broker MQTT w takim typowym momencie dnia. Załóżmy, że jest 11:30, więc pierwszy punkt dnia już się odbył i zostaje zamrożony.

W tym momencie na surowy temat `src/weather` wpada nowa prognoza - albo z Open-Meteo, albo z symulatora - z deszczem 85 procent od godziny 12:00. Odbiera ją agent Pogody, przelicza komfort na 24 godziny i widzi przekroczony próg 60 procent. Publikuje więc kopertę JSON na temat `weather/alert` z informacją: deszcz od 12:00 do 23:00.

Ten alert trafia do Monitora. Monitor sprawdza zapamiętany plan po godzinie 11:30, widzi, że po 12:00 są punkty w plenerze, więc wysyła `monitor/replan` do Koordynatora z prośbą o przeliczenie dnia od 12:00. Koordynator zostawia poranek nietknięty, puszcza znany już piętnastowiadomościowy pipeline dla reszty dnia i odsyła gotowy plan oraz powiadomienie do panelu. Zaraz na żywo klikniemy sobie taki wiersz w logu MQTT i podejrzymy tę prawdziwą kopertę JSON.

---

## Slajd 9. Jeden dzień, 3 różne plany (1:00, osoba 3)

**Na slajdzie:** 3 kafelki obok siebie dla tej samej słonecznej pogody (`20°C`, `10:00–18:00`): `Rodzina · Pieszo` (`7 pkt`, Śródmieście, `5` dach / `2` plener), `Para · Pieszo` (`6 pkt`, Śródmieście + Stocznia, `2` dach / `4` plener), `Para · Auto` (`7 pkt`, aż po Szlak Murali na Zaspie, `0 min` wolnego).

**Co mówimy**

Na koniec, zanim przełączymy się na aplikację, szybkie porównanie tego, jak mocno profil i środek transportu zmieniają ten sam dzień w Gdańsku - przy dokładnie tej samej słonecznej pogodzie i 72 miejscach w bazie.

Rodzina pieszo trzyma się w promieniu trzech kilometrów w Śródmieściu: dostaje siedem punktów z naciskiem na historię i muzea, obiad w Restauracji Gdańskiej i krótkie przejścia po centrum.

Gdy przełączymy profil na Parę, nadal pieszo, plan od razu robi się zupełnie inny: wchodzi Filharmonia, AmberSky, obiad w Mercato, a po południu cała Stocznia z Ulicą Elektryków i 100cznią na lżejszą przekąskę - z zachowaniem zasady: maksymalnie jeden obiad i jedna przekąska, nigdy pod rząd.

A gdy Para wybierze Auto, znika limit trzech kilometrów i planowanie samo dokłada na koniec dnia punkt dalej od centrum, czyli Szlak Murali na Zaspie, wykorzystując cały dzień bez pustej dziury.

Tyle na slajdach - teraz przełączymy okno i pokażemy to wszystko na żywo w przeglądarce.

---

## Pytania, które mogą paść (ściągawka)

- **Gdzie tu inteligencja, skoro nie ma AI?** W jawnych regułach, ciągłej funkcji komfortu pogody, wzorze z rozpraszaniem ruchu `(1 - tłok)`, regułach domenowych (obiad, zakaz 2× gastro, zasięg) i kontekstowym filtrowaniu w Monitorze (w tym horyzont 2h).
- **Skąd bierzecie dane i jakie macie prawdziwe API?** Trzy darmowe API bez kluczy: Open-Meteo (prawdziwa 24h pogoda dla Gdańska w Node-RED), OSRM (prawdziwe trasy ulicami w przeglądarce) i OpenStreetMap/Leaflet (kafelki mapy). Same 72 atrakcje to realne miejsca w Gdańsku z prawdziwymi współrzędnymi GPS, ale wpisane na sztywno (hardcoded) w kodzie agenta; bazowy tłok jest szacowany.
- **Co, jeśli w sali nie ma internetu?** Cała logika działa lokalnie w Dockerze. Bez sieci OSRM automatycznie spada do przerywanych odcinków prostych, a panel pokazuje oś czasu, karty, metryki i log MQTT normalnie.
- **Co, jeśli klikniemy tłok na atrakcję zaplanowaną dopiero za 6 godzin?** Tłok bieżący ma horyzont `<= 2h` od aktualnej godziny zegara, więc Monitor go zignoruje. Jeśli tłok jest zaplanowany na konkretne godziny (np. `15:00-18:00`), Monitor sprawdza nakładanie okien i reaguje od razu.
- **Co, jeśli wszędzie jest tłok?** Przy umiarkowanym tłoku ranking wybiera najmniej zatłoczone miejsca. Przy skrajnym tłoku wszędzie (`0.95`) oceny spadają poniżej progu `0.15` i system świadomie nie wciska miejsc na siłę.
- **Co robi zimna pogoda i czy rower na nią reaguje?** Przy `0-4°C` komfort pleneru spada do `0.50` i plaża dostaje karę (wygrywają wnętrza, ale krótki spacer może wejść). Przy `≤ -5°C` leci alert `cold` i wszystko idzie pod dach. Rower na razie nie reaguje na pogodę - to świadome ograniczenie i dobry kierunek rozwoju.
- **Co, jeśli przyjdą dwie strefy tłoku albo dwa alerty naraz?** Dla wielu stref tłoku agent `Tłum` sumuje ich wpływ i wysyła jeden zbiorczy alert `crowd_zone` (1 przeplanowanie = 17 wiadomości). Dla dwóch różnych alertów każde uruchamia osobny przebieg z własnym `correlation_id`, a nowszy wynik wygrywa.
