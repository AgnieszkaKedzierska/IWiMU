### Konsultacja wstecz
Przykładowa konsultacja systemu ekspertowego wspomagającego
wybór zwierzęcia domowego:

Czy masz uczulenie na sierść? (tak/nie) nie

Jak duże masz mieszkanie? (małe/duże) duże

Ile minut dziennie na opiekę? 120

Czy możesz wyprowadzać na spacery? (tak/nie) nie

Jaki kontakt preferujesz? (obserwacja/bliski kontakt) bliski kontakt

Polecam: kot

Reguły: R2 -> R9 -> R24

Silnik rozpoczyna wnioskowanie od celu, którym jest wybór
zwierzęcia domowego, a następnie zadaje użytkownikowi pytania
niezbędne do podjęcia decyzji.

- R2 – określenie czasu opieki na co najmniej 60 minut.
- R9 – ustalenie pośredniego profilu opieki.
- R24 – wybór kota na podstawie braku możliwości
  wyprowadzania na spacery i preferencji bliskiego kontaktu.

System zadał pięć pytań i na podstawie uzyskanych odpowiedzi
oraz reguł z bazy wiedzy wyznaczył decyzję końcową.

### Strategia rozwiązywania konfliktów reguł
W silniku zastosowano strategię pierwszej pasującej reguły.
Jeżeli warunki kilku reguł są spełnione, a ich wnioski są
sprzeczne, pierwszeństwo ma reguła sprawdzona jako pierwsza.

W celu przeprowadzenia testu konfliktu utworzono kopię bazy
wiedzy i usunięto warunek dotyczący spacerów z reguły R24.
Dzięki temu dla tych samych danych wejściowych spełnione
zostały dwie reguły:
- R22 – wybór psa.
- R24 – wybór kota.

### Wyniki testu konfliktu

| Kolejność reguł | Wynik |
|---|---|
| R22 przed R24 | pies |
| R24 przed R22 | kot |

Reguła R22 ma pierwszeństwo w pierwotnej kolejności,
ponieważ możliwość wyprowadzania zwierzęcia na spacery
w tej gałęzi drzewa prowadzi do wyboru psa.

Test pokazuje, że kolejność reguł ma wpływ na wynik
wnioskowania. Konflikt został celowo wywołany na kopii
bazy wiedzy, bez modyfikowania oryginalnego pliku dziedziny.



### Moduł wyjaśnień

System obsługuje trzy rodzaje wyjaśnień:

- Jak? – pokazuje reguły wykorzystane do uzyskania wyniku.
- Dlaczego? – wyjaśnia, dlaczego system zadaje pytanie.
- Co to? – przedstawia opis poleconego zwierzęcia.

### Weryfikacja bazy wiedzy

Weryfikator sprawdza:
- Powtórzone identyfikatory reguł.
- Niezadeklarowane atrybuty i nieznane operatory.
- Wartości spoza dziedziny.
- Nieużywane atrybuty i wartości.
- Warunki niemożliwe do spełnienia.
- Duplikaty, sprzeczności i pochłanianie reguł.
- Osiągalność celu głównego.

Wynik weryfikacji własnej bazy:
[Tutaj wpisz rzeczywisty wynik programu]

### Ograniczenia

Weryfikator nie wykrywa wszystkich konfliktów
dotyczących nakładających się przedziałów liczbowych.
Nie gwarantuje również pokrycia wszystkich możliwych
kombinacji danych wejściowych.

System upraszcza czas opieki do dwóch kategorii:
poniżej 60 minut oraz co najmniej 60 minut.

Poprawność struktury bazy nie gwarantuje trafności
rekomendacji zwierzęcia.

### Uzasadnienie wyboru modelu

Do strojenia drzewa decyzyjnego wykorzystano GridSearchCV 
oraz pięciokrotną walidację krzyżową StratifiedGroupKFold. 
Przetestowano 21 kombinacji parametrów, a najlepszy model wybrano 
na podstawie najwyższej wartości macro-F1. 
W przypadku remisu preferowano prostsze drzewo, aby ograniczyć ryzyko przeuczenia.

Zastosowany model dobrze odtwarza decyzje systemu ekspertowego.
