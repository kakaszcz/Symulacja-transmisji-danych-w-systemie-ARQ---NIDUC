
# Symulator niezawodnej transmisji danych ARQ

## 1. Cel projektu

Celem projektu jest symulacja transmisji plików przez
kanały komunikacyjne z błędami bitowymi oraz analiza
mechanizmów zapewniających niezawodność przesyłania danych.

W projekcie porównano trzy protokoły ARQ, warianty CRC
oraz wpływ kodowania Hamminga na retransmisje, czas
transmisji i przepustowość użyteczną.

## 2. Zaimplementowane mechanizmy

### Protokoły ARQ

- Stop-and-Wait
- Go-Back-N
- Selective Repeat

### Modele kanału

- BSC (Binary Symmetric Channel) — niezależne błędy bitowe
- Gilbert-Elliott — dwustanowy model kanału z błędami seryjnymi

### Ochrona danych

- CRC-8
- CRC-16
- CRC-32
- Hamming SECDED (8,4)

## 3. Format ramki

Wykorzystano własny format ramki:

NUMER | FLAGI | DŁUGOŚĆ | ŁADUNEK | CRC

| Pole | Rozmiar |
|---|---|
| Numer ramki | 2 bajty |
| Flagi | 1 bajt |
| Długość ładunku | 2 bajty |
| Ładunek | Zmienna długość |
| CRC | 1, 2 lub 4 bajty |

Wartości wielobajtowe są zapisywane w kolejności big-endian.

Zdefiniowane flagi:
- DATA — ramka danych
- ACK — potwierdzenie
- NACK — potwierdzenie negatywne
- LAST — ostatnia ramka pliku

CRC jest obliczane dla nagłówka i ładunku.

## 4. Warianty CRC

| Wariant | Wielomian | Parametry |
|---|---|---|
| CRC-8/SMBUS | 0x07 | init=0, bez odbicia, xorout=0 |
| CRC-16/XMODEM | 0x1021 | init=0, bez odbicia, xorout=0 |
| CRC-32 (wariant własny) | 0x04C11DB7 | init=0, bez odbicia, xorout=0 |

Zastosowany CRC-32 nie jest standardowym
CRC-32/Ethernet, mimo wykorzystania tego samego wielomianu.

## 5. Kodowanie Hamminga

Zastosowano kod Hamminga SECDED (8,4).

Każde 4 bity danych są zamieniane na 8 bitów kodowych.

Kod umożliwia:
- korekcję pojedynczego błędu bitowego,
- wykrycie dwóch błędów w jednym słowie kodowym.

Kodowanie zwiększa liczbę przesyłanych bitów.
Nie gwarantuje prawidłowej korekcji błędów wielobitowych.

## 6. Wymagania i uruchomienie

Wymagany jest Python 3.10 lub nowszy oraz biblioteka
Matplotlib do generowania wykresów.

Instalacja zależności:

    python3 -m pip install -r requirements.txt

Uruchomienie symulacji:

    python3 main.py

Parametry głównej demonstracji znajdują się w config.json.

Można ustawić między innymi:
- plik wejściowy,
- protokół ARQ,
- model kanału,
- prawdopodobieństwo błędu BSC,
- rodzaj CRC,
- kodowanie Hamminga,
- rozmiar fragmentu danych,
- rozmiar okna,
- przepustowość łącza,
- opóźnienie propagacji,
- timeout.

Parametry Gilberta-Elliotta w main.py mogą różnić się
od parametrów wykorzystanych w eksperymentach ARQ.

Pliki wejściowe znajdują się w data/input/.
Wyniki transmisji zapisywane są w data/output/.

Program porównuje transmisję z ARQ oraz bez ARQ.

## 7. Eksperymenty i wykresy

### Analiza CRC

    python3 -m tests.wykresy_crc

Powstają cztery wykresy:

- skutecznosc_crc.png
- niewykryte_bledy_crc.png
- uszkodzone_ramki_crc.png
- stabilizacja_crc.png

Folder: tests/charts/crc/

### Analiza protokołów ARQ

    python3 -m tests.wykresy_arq

Wykresy obejmują:
- porównanie liczby retransmisji,
- wpływ kodowania Hamminga,
- histogramy retransmisji dla różnych BER.

Folder: tests/charts/arq/

### Porównanie BSC i Gilberta-Elliotta

    python3 -m tests.wykresy_kanaly

Powstają wykresy:
- porownanie_kanalow_retransmisje.png
- porownanie_kanalow_procent.png

Folder: tests/charts/arq/kanaly/

### Czas transmisji i przepustowość

    python3 -m tests.wykresy_wydajnosc

Powstają wykresy:
- bsc_czas_transmisji.png
- bsc_przepustowosc.png
- gilbert_elliott_czas_transmisji.png
- gilbert_elliott_przepustowosc.png

Folder: tests/charts/arq/wydajnosc/

## 8. Parametry eksperymentów

### CRC

Warianty: CRC-8, CRC-16, CRC-32.

Rozmiary danych:
- 128 B
- 512 B
- 1024 B

BER:
- 0.0001
- 0.001
- 0.01
- 0.05

Liczba prób na konfigurację: 7000.

Dodatkowo wykonano analizę stabilizacji wyników
do 10000 prób.

### ARQ

Protokoły:
- Stop-and-Wait
- Go-Back-N
- Selective Repeat

Parametry:
- plik testowy: 8192 B,
- dane w ramce: 128 B,
- rozmiar okna: 4 ramki,
- liczba transmisji na konfigurację: 10,
- CRC-16,
- transmisja z Hammingiem i bez Hamminga.

BSC:
- BER = 0
- BER = 0.0001
- BER = 0.001

Gilbert-Elliott:
- p_gb = 0.00045
- p_bg = 0.05
- p_good = 0.0001
- p_bad = 0.1

Teoretyczny długookresowy średni BER dla tej
konfiguracji Gilberta-Elliotta wynosi około 0.000991.

## 9. Analizowane metryki

W eksperymentach ARQ analizowano:
- liczbę retransmisji,
- odsetek ramek wymagających retransmisji,
- histogram retransmisji,
- średni symulowany czas transmisji,
- przepustowość użyteczną.

Przepustowość użyteczną obliczano jako liczbę
poprawnie dostarczonych bitów pliku podzieloną
przez symulowany czas transmisji.

Czas transmisji wynika z uproszczonego modelu
uwzględniającego transmisję ramek, propagację,
potwierdzenia i timeouty.

Nie jest to rzeczywisty czas wykonywania programu
na komputerze ani pełny model sieci fizycznej.

## 10. Wnioski z eksperymentów

### Wykrywanie błędów CRC

Wzrost BER zwiększał częstość uszkadzania ramek.

Przy tej samej wartości BER dłuższe ramki były
bardziej narażone na wystąpienie przekłamania.

W eksperymentach zaobserwowano niewykryte błędy
dla CRC-8, natomiast dla CRC-16 i CRC-32
nie wystąpiły one w badanej liczbie prób.

Nie oznacza to stuprocentowej skuteczności
CRC-16 ani CRC-32.

### Porównanie protokołów ARQ

Stop-and-Wait charakteryzuje się prostą konstrukcją,
ale wymaga oczekiwania na potwierdzenie każdej ramki.

Go-Back-N wykonywał najwięcej retransmisji,
ponieważ może ponownie wysyłać również poprawne ramki
znajdujące się za niepotwierdzoną ramką.

Selective Repeat ograniczał liczbę zbędnych
retransmisji i osiągał bardzo dobre wyniki wydajności.

### Wpływ Hamminga

Przy braku błędów Hamming zwiększał czas transmisji
z powodu dodatkowych bitów kodowych.

Przy większym poziomie zakłóceń pozwalał ograniczać
liczbę retransmisji i poprawiać przepustowość.

Jego skuteczność zależała od charakteru błędów.

### Porównanie modeli kanału

BSC i Gilbert-Elliott dawały odmienne wyniki
nawet przy zbliżonym teoretycznym średnim BER.

Pokazuje to, że na działanie protokołów wpływa nie
tylko średnia częstość błędów, lecz także ich
rozmieszczenie w transmitowanym strumieniu.

### Czas i przepustowość

W badanych konfiguracjach protokoły z oknem
przesuwnym osiągały wyższą przepustowość
od Stop-and-Wait.

Selective Repeat osiągał szczególnie dobre wyniki
w warunkach zakłóceń.

Nie oznacza to jednak, że jeden protokół jest
najlepszy we wszystkich możliwych warunkach.

## 11. Ograniczenia eksperymentów

Wyniki CRC uzyskano na podstawie 7000 prób
na konfigurację.

Wyniki ARQ uzyskano na podstawie 10 transmisji
pliku na konfigurację.

Pozwala to obserwować główne tendencje, ale
nie stanowi podstawy do udowodnienia bardzo
małych różnic między protokołami.

Porównanie BSC z Gilbertem-Elliottem wykonano
dla zbliżonych teoretycznych średnich BER,
a nie identycznych sekwencji błędów.

Uzyskane czasy i przepustowości dotyczą
przyjętego uproszczonego modelu symulacyjnego.

## 12. Podsumowanie

Projekt pokazuje wpływ sposobu wykrywania
i korekcji błędów oraz wyboru protokołu ARQ
na niezawodność i wydajność transmisji danych.

Wyniki potwierdzają, że dobór protokołu oraz
mechanizmów ochrony danych powinien uwzględniać
warunki kanału, liczbę retransmisji i narzut
wprowadzany przez kodowanie.
