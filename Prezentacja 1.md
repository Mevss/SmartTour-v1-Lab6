# SmartTour: prezentacja na lab 3 (9 slajdów, 10 minut, 3 osoby)

Tekst do slajdów z prezentacji. Każdy slajd ma tu dwie części: co jest na slajdzie i co mówimy. Tekst w części "Co mówimy" to propozycja, można go powiedzieć własnymi słowami.

## Podział

| # | Slajd | Czas | Osoba |
|---|---|---|---|
| 1 | Tytuł i pomysł | 0:45 | 1 |
| 2 | Architektura i agenci | 1:30 | 1 |
| 3 | Dane wejściowe | 0:55 | 1 |
| 4 | Dane wyjściowe | 0:35 | 2 |
| 5 | Jak komunikują się agenci | 1:15 | 2 |
| 6 | Co się dzieje po "zaplanuj dzień" | 1:15 | 2 |
| 7 | Jak agenci podejmują decyzje | 1:00 | 3 |
| 8 | Działania proaktywne | 1:15 | 3 |
| 9 | Przykład: deszcz od 12:00 | 1:30 | 3 |

Każda osoba ma trzy slajdy i jeden temat:
- osoba 1 (3:10): co to jest, z czego się składa i co do systemu wchodzi,
- osoba 2 (3:05): co z systemu wychodzi i jak płyną dane między agentami,
- osoba 3 (3:45): jak system decyduje i reaguje.


## Slajd 1. Tytuł i pomysł (0:45, osoba 1)

**Co mówimy**

Nasz temat to inteligentna turystyka. Kiedy zwiedzamy miasto, plan układamy zwykle raz, rano. Potem w ciągu dnia zaczyna padać albo pod muzeum stoi kolejka na godzinę i plan przestaje mieć sens. Nasz system to rozwiązuje. Układa plan pod to, co lubimy, i pod prognozę pogody, a potem pilnuje go przez cały dzień. Gdy coś się zmieni, sam poprawia plan i wysyła krótkie powiadomienie, na przykład: „O 12:00 zacznie padać, zamiast Parku Oliwskiego proponuję Bazylikę Mariacką”. Przy okazji omija zatłoczone miejsca, więc korzystają na tym też mieszkańcy, bo ruch rozkłada się po całym mieście.

## Slajd 2. Architektura i agenci (1:30, osoba 1)

**Co mówimy**

Nasz system składa się z ośmiu agentów. Każdy ma jedno zadanie i nie zna pozostałych. Można ich podzielić na trzy grupy.

Pierwsza to agenci danych. Profil wie, kim jest użytkownik i co lubi. Pogoda zna prognozę na cały dzień i ostrzega, gdy zacznie padać albo zrobi się upał. Atrakcje wiedzą, co jest otwarte, co zamknięte i jakie wydarzenia są w mieście. Tłum i Transport mówi, gdzie jest tłoczno i ile idzie się z jednego miejsca do drugiego.

Druga grupa to agenci decyzji. Rekomendacje oceniają każdą atrakcję, czyli jak bardzo pasuje nam o danej godzinie. Planowanie z tych ocen układa plan dnia z godzinami.

Trzecia grupa to agenci sterowania. Koordynator pyta pozostałych agentów po kolei i z ich odpowiedzi składa gotowy plan. Monitor pilnuje tego planu przez resztę dnia, a gdy coś się zmieni, prosi Koordynatora o poprawkę.

Agenci nie wywołują się nawzajem, tylko wysyłają wiadomości przez broker MQTT, a w Node-RED każdy z nich to osobna zakładka, więc jednego agenta można wymienić bez ruszania reszty.

## Slajd 3. Dane wejściowe (0:55, osoba 1)

**Co mówimy**

Zacznijmy od tego, co do systemu wchodzi. Od użytkownika potrzebujemy tylko dwóch rzeczy. Pierwsza to godziny zwiedzania, na przykład od 10:00 do 18:00. Druga to profil, czyli informacja, co ta osoba lubi. Rodzina z dzieckiem woli historię i spokojniejsze miejsca, para chętniej wybierze plażę, dobre jedzenie i rozrywkę. Profil zamieniamy na liczby: każdy typ atrakcji dostaje wagę od 0 do 1.

Resztę system zbiera sam. Najważniejsza jest prognoza pogody godzina po godzinie: szansa na opady, temperatura, smog i wiatr. Druga rzecz to lista atrakcji. Każda ma przypisany typ, na przykład muzeum, plaża czy park, żeby dało się ją dopasować do profilu. Wiemy też, w jakich godzinach jest otwarta, gdzie leży i czy jest pod dachem, czy na zewnątrz. To ostatnie decyduje o tym, co system zrobi, gdy zacznie padać. Do tego dochodzą zamknięcia i wydarzenia w mieście, na przykład festiwal, oraz obłożenie, czyli jak tłoczno jest w danym miejscu. Obłożenie zmienia się w ciągu dnia, więc system śledzi je na bieżąco. Jeśli w miejscu z naszego planu zrobi się tłok, zaproponuje coś innego.

## Slajd 4. Dane wyjściowe (0:35, osoba 2)

**Na slajdzie**

Trzy ramki:
- Plan dnia (dla użytkownika): lista atrakcji z godzinami, dopasowana do profilu, pogody i tłoku; pod spodem trzy przykładowe punkty planu
- Powiadomienia (dla użytkownika): co się zmieniło, co wypada z planu i co system proponuje w zamian; pod spodem przykład "O 12:00 zacznie padać..."
- Wewnątrz systemu: ranking atrakcji (ocena każdej atrakcji dla każdej godziny) i alerty (deszcz, upał, tłok, zamknięcie, nowe wydarzenie)

**Co mówimy**

Teraz to, co z systemu wychodzi. Użytkownik dostaje plan dnia: listę atrakcji z godzinami, ułożoną pod jego profil, pogodę i tłok. Dostaje też powiadomienia, gdy plan się zmienia. Każde mówi trzy rzeczy: co się stało, co wypada z planu i co system proponuje w zamian.

Trzecia ramka to dane, których użytkownik nie widzi, bo krążą między agentami. Ranking to ocena każdej atrakcji dla każdej godziny i z niego powstaje plan. Alerty to sygnały, że coś się zmieniło, i od nich zaczyna się każda poprawka planu.

## Slajd 5. Jak komunikują się agenci (1:15, osoba 2)

**Na slajdzie**

Koperta, czyli wspólny format każdej wiadomości (tu alert od Pogody):

```json
{
  "from": "weather",
  "to": "monitor",
  "type": "alert",
  "correlation_id": "numer sprawy",
  "payload": {
    "alert": "rain",
    "from": "12:00"
  }
}
```

| Temat MQTT | Kto do kogo |
|---|---|
| `smarttour/agent/{agent}/req` oraz `/res` | Koordynator pyta, agent odpowiada |
| `smarttour/{agent}/alert` | Pogoda, Atrakcje, Tłum → Monitor |
| `smarttour/monitor/replan` | Monitor → Koordynator |
| `smarttour/user/u1/plan` oraz `/notify` | Koordynator → Użytkownik |

- Dwa wzorce: pytanie i odpowiedź oraz ogłoszenie

**Co mówimy**

MQTT działa jak tablica ogłoszeń z tematami. Kto chce coś powiedzieć, publikuje wiadomość na temacie. Kto chce słuchać, subskrybuje temat. Broker tylko przekazuje wiadomości.

Każda wiadomość ma tę samą kopertę. Pola `from` i `to` mówią, kto wysyła i do kogo. Pole `type` mówi, czy to pytanie, odpowiedź czy alert. W `payload` jest właściwa treść, tutaj alert, że od 12:00 będzie padać. Jest jeszcze `correlation_id`, czyli numer sprawy. Dzięki niemu Koordynator wie, do którego planowania należy dana odpowiedź.

Używamy dwóch wzorców. Pytanie i odpowiedź: Koordynator pyta agenta, agent odpowiada. Ogłoszenie: agent sam publikuje alert i nie wie, kto go przeczyta.

## Slajd 6. Co się dzieje po "zaplanuj dzień" (1:15, osoba 2)

**Na slajdzie**

Sześć kroków:
1. Użytkownik → Koordynator: plan na 10:00 do 18:00, profil para
2. Koordynator → Profil, Pogoda, Atrakcje: trzy pytania równolegle
3. Koordynator → Tłum i Transport: obłożenie i czasy przejść
4. Koordynator → Rekomendacje: ranking atrakcji
5. Koordynator → Planowanie: harmonogram z godzinami
6. Koordynator → Użytkownik: plan i powiadomienie

- Po prawej schemat zakładki Koordynatora w Node-RED: trzy bloki z tematami, blok `koordynator`, blok `mqtt`
- Podpis: 15 wiadomości, zawsze w tej samej kolejności

**Co mówimy**

Jedno kliknięcie uruchamia 15 wiadomości. Koordynator zakłada sprawę z nowym numerem i równolegle pyta trzech agentów: o profil, pogodę i otwarte atrakcje. Gdy wszyscy trzej odpowiedzą, pyta Tłum o obłożenie i czasy przejść. Potem Rekomendacje układają ranking, a Planowanie zamienia go w harmonogram z godzinami. Na końcu Koordynator publikuje plan i go zapamiętuje.

Kolejność jest stała i wpisana w Koordynatora. System zachowuje się przewidywalnie i łatwo sprawdzić, na którym kroku coś poszło nie tak.

Schemat po prawej pokazuje zakładkę Koordynatora: po lewej trzy tematy, których słucha, w środku blok z jego kodem, po prawej blok, który wysyła wiadomości.

## Slajd 7. Jak agenci podejmują decyzje (1:00, osoba 3)

**Na slajdzie**

- **Pogoda, progi:** opady ≥ 60%, temperatura ≥ 30°C, PM10 ≥ 100, wiatr ≥ 50 km/h
- **Rekomendacje, wzór:** `ocena = waga z profilu × pogoda × (1 − tłok)`

| Przykład | Ocena |
|---|---|
| Westerplatte w słońcu: 0,8 × 0,95 × 0,8 | 0,61 |
| Westerplatte w deszczu: 0,8 × 0,15 × 0,8 | 0,10 |
| ECS pod dachem: 0,8 × 0,8 × 0,8 | 0,51 |

- **Planowanie, algorytm zachłanny:** zaczyna o 10:00, bierze najlepszą atrakcję, do której zdąży dojść i którą zdąży zwiedzić; dalekie dojście obniża ocenę; powtarza do końca dnia

**Co mówimy**

Decyzje agentów to reguły i proste algorytmy. Pogoda działa na progach: gdy szansa na opady dojdzie do 60%, wysyła alert. Rekomendacje liczą ocenę jednym wzorem: jak bardzo lubimy ten typ atrakcji, razy pogoda, razy to, jak mało jest tam ludzi. Westerplatte w słońcu ma 0,61 i wygrywa z muzeum. W deszczu spada do 0,10, a muzeum zostaje przy 0,51. Planowanie zaczyna o 10:00 i za każdym razem bierze najlepszą atrakcję, do której da się dojść i którą zdążymy zwiedzić.

## Slajd 8. Działania proaktywne (1:15, osoba 3)

**Na slajdzie**

Jeden mechanizm: alert → Monitor sprawdza plan → Koordynator przelicza resztę dnia → powiadomienie

| Alert | Od kogo | Co robi system |
|---|---|---|
| deszcz, smog, silny wiatr | Pogoda | zamienia plener na miejsca pod dachem |
| upał | Pogoda | przesuwa plener na rano i wieczór |
| pogoda plażowa | Pogoda | sam proponuje plażę |
| tłok w atrakcji | Tłum | zamienia ją na inną |
| zamknięcie atrakcji | Atrakcje | układa resztę dnia bez niej |
| nowe wydarzenie | Atrakcje | proponuje je tylko osobom, które lubią ten typ rozrywki |

- Alert spoza planu: Monitor go ignoruje, użytkownik nie dostaje zbędnych powiadomień
- Bez alertu: zatłoczone miejsca mają niższą ocenę już przy układaniu planu, więc ruch się rozkłada

**Co mówimy**

Po zaplanowaniu dnia zaczyna się praca z własnej inicjatywy systemu. Monitor nasłuchuje alertów od trzech agentów: Pogody, Tłumu i Atrakcji. Gdy przyjdzie alert, sprawdza, czy dotyczy czegoś, co jest w aktualnym planie. Jeśli nie, ignoruje go i użytkownik nie dostaje zbędnych powiadomień. Jeśli tak, prosi Koordynatora o przeliczenie reszty dnia.

Planowanie na żądanie i reagowanie z własnej inicjatywy to ten sam łańcuch agentów. Różni je tylko to, kto wysyła pierwszą wiadomość: użytkownik albo Monitor.

Jest jeszcze działanie, które nie potrzebuje alertu. Zatłoczone miejsca mają niższą ocenę już przy układaniu planu, więc system kieruje ludzi także w mniej oblegane miejsca.

## Slajd 9. Przykład: deszcz od 12:00 (1:30, osoba 3)

**Na slajdzie**

| Plan rano (profil para) | Po alercie o deszczu |
|---|---|
| 10:00 Plaża Brzeźno | 10:00 Plaża Brzeźno |
| 12:30 Park Oliwski (plener) | 12:45 Muzeum Narodowe |
| 14:20 Muzeum Narodowe | 14:35 Hala Targowa |
| 16:10 Hala Targowa | 15:30 Bazylika Mariacka |
| 17:05 Żuraw | 16:20 Żuraw |

- Powiadomienie: "O 12:00 zacznie padać. Zamiast: Park Oliwski. Proponuję: Bazylika Mariacka (15:30)."
- Festiwal 14:00 do 18:00: para dostaje go w planie o 14:20, rodzina nie dostaje nic
- Po prawej schemat zakładki Monitora z napisem "alert rain: przeplanowanie od 12:00" i okienko Panel Debug z nowym planem i powiadomieniem

**Co mówimy**

Zobaczmy to na przykładzie. Para ma plan na pogodny dzień. Zmieniamy prognozę: od 12:00 deszcz. Użytkownik nic nie klika. Plaża o 10:00 zostaje, bo skończy się przed deszczem. Park Oliwski wypada, reszta przesuwa się wcześniej, a w wolne miejsce wchodzi Bazylika. Użytkownik dostaje jedno zdanie: co się dzieje, co wypada i co w zamian.

Po prawej widać to od strony Node-RED: Monitor dostał alert, uznał, że dotyczy planu, i poprosił o przeplanowanie od 12:00. Niżej jest nowy plan i powiadomienie.

Drugi przykład pokazuje, po co nam profil. Miasto ogłasza festiwal muzyczny. Para lubi rozrywkę, więc system dokłada festiwal do planu. Rodzina ma niską wagę rozrywki, więc Monitor nie wysyła nic. To samo wydarzenie, dwie różne reakcje.

## Pytania, które mogą paść

- **Gdzie tu inteligencja, skoro nie ma AI?** W regułach i algorytmach: progi, wzór oceny, algorytm zachłanny, reguły Monitora.
- **Skąd wagi w profilach i progi?** Dobieramy je ręcznie, tak żeby wyniki były sensowne.
- **Skąd system wie, że prognoza się zmieniła?** Agent Pogody dostaje nową prognozę, porównuje ją z progami i wysyła alert tylko wtedy, gdy któryś próg jest przekroczony.
- **Co, jeśli alert dotyczy miejsca spoza planu?** Monitor go ignoruje i użytkownik nic nie dostaje.
- **Co, jeśli przyjdą dwa alerty naraz?** Każdy uruchamia osobne przeliczenie planu.
- **Czy plan jest optymalny?** Nie. Algorytm zachłanny wybiera najlepszy następny krok i nie cofa decyzji. Za to jest szybki i łatwo wyjaśnić każdy jego wybór.
