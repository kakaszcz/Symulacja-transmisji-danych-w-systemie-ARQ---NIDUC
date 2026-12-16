# Symulator transmisji danych ARQ

## 1. Opis projektu

Projekt przedstawia symulator transmisji plików przez kanały komunikacyjne z błędami bitowymi.

Program umożliwia przeprowadzanie transmisji z wykorzystaniem różnych protokołów ARQ, mechanizmów wykrywania i korekcji błędów oraz modeli kanału komunikacyjnego.

W ramach projektu zaimplementowano również testy i skrypty generujące wykresy, pozwalające porównywać działanie poszczególnych mechanizmów.

Szczegółowa analiza otrzymanych wyników oraz wnioski z eksperymentów znajdują się w osobnym sprawozdaniu.

## 2. Zaimplementowane mechanizmy

### Protokoły ARQ

- **Stop-and-Wait** – wysyłanie pojedynczej ramki i oczekiwanie na potwierdzenie.
- **Go-Back-N** – transmisja z oknem przesuwnym i możliwością retransmisji kolejnych ramek.
- **Selective Repeat** – transmisja z oknem przesuwnym i selektywną retransmisją ramek.

### Modele kanału komunikacyjnego

- **BSC (Binary Symmetric Channel)** – model niezależnych błędów bitowych o zadanym prawdopodobieństwie BER.
- **Gilbert-Elliott** – dwustanowy model kanału, uwzględniający występowanie błędów seryjnych.

### Mechanizmy ochrony danych

- CRC-8
- CRC-16
- CRC-32
- Hamming SECDED (8,4)

CRC służy do wykrywania błędów, natomiast kod Hamminga umożliwia korekcję wybranych błędów bitowych.

## 3. Format ramki

W projekcie zastosowano własny format ramki:

`NUMER | FLAGI | DŁUGOŚĆ | ŁADUNEK | CRC`

| Pole | Rozmiar |
|---|---|
| Numer ramki | 2 bajty |
| Flagi | 1 bajt |
| Długość ładunku | 2 bajty |
| Ładunek | Zmienna długość |
| CRC | 1, 2 lub 4 bajty |

Wartości wielobajtowe zapisywane są w kolejności big-endian.

Zdefiniowane flagi:

- `DATA` – ramka zawierająca dane.
- `ACK` – potwierdzenie odbioru.
- `NACK` – potwierdzenie negatywne.
- `LAST` – oznaczenie ostatniej ramki pliku.

CRC obliczane jest dla nagłówka i ładunku ramki.

## 4. Warianty CRC

W projekcie zaimplementowano trzy warianty CRC:

| Wariant | Wielomian | Parametry |
|---|---|---|
| CRC-8/SMBUS | `0x07` | init=0, bez odbicia, xorout=0 |
| CRC-16/XMODEM | `0x1021` | init=0, bez odbicia, xorout=0 |
| CRC-32  | `0x04C11DB7` | init=0, bez odbicia, xorout=0 |


W głównych eksperymentach protokołów ARQ wykorzystywano CRC-16.

## 5. Kodowanie Hamminga

Zastosowano kod Hamminga **SECDED (8,4)**.

Każde 4 bity danych kodowane są do 8-bitowego słowa kodowego.

Kod umożliwia:

- korekcję pojedynczego błędu bitowego w słowie kodowym,
- wykrycie dwóch błędów w jednym słowie kodowym.

Kodowanie zwiększa liczbę przesyłanych bitów. Nie gwarantuje prawidłowej korekcji błędów wielobitowych.

W eksperymentach porównywane są warianty transmisji z kodowaniem Hamminga oraz bez tego kodowania.

## 6. Wymagania i uruchomienie

### Wymagania

- Python 3.10 lub nowszy.
- Biblioteka Matplotlib.
- Pozostałe moduły wykorzystywane przez projekt pochodzą ze standardowej biblioteki Pythona.

Instalacja zależności:

`python3 -m pip install -r requirements.txt`

### Uruchomienie programu

W głównym katalogu projektu należy wykonać:

`python3 main.py`

Program przeprowadza transmisję wskazanego pliku zgodnie z konfiguracją zapisaną w `config.json`.

### Konfiguracja

W pliku `config.json` można ustawić:

- nazwę pliku wejściowego,
- protokół ARQ,
- model kanału,
- prawdopodobieństwo błędu dla BSC,
- rodzaj CRC,
- włączenie lub wyłączenie Hamminga,
- rozmiar fragmentu danych,
- rozmiar okna transmisyjnego,
- przepustowość łącza,
- opóźnienie propagacji,
- timeout,
- maksymalną liczbę prób transmisji.

Dostępne wartości protokołu:

- `stop_and_wait`
- `go_back_n`
- `selective_repeat`

Dostępne wartości kanału:

- `bsc`
- `gilbert_elliott`

Pliki wejściowe znajdują się w katalogu `data/input/`, natomiast pliki otrzymane po transmisji zapisywane są w `data/output/`.

Główna demonstracja umożliwia porównanie wyniku transmisji z wykorzystaniem ARQ oraz transmisji bez retransmisji ARQ.


## 7. Struktura projektu

Najważniejsze katalogi i pliki:

| Ścieżka | Zawartość |
|---|---|
| `main.py` | Główny program symulacji |
| `config.json` | Konfiguracja demonstracji |
| `channels/` | Modele kanałów BSC i Gilberta-Elliotta |
| `coding/` | Format ramki, CRC i kodowanie Hamminga |
| `protocols/` | Implementacje protokołów ARQ |
| `utils/` | Obsługa plików, podział danych i statystyki transmisji |
| `data/input/` | Pliki wejściowe |
| `data/output/` | Pliki otrzymane po transmisji |
| `tests/test/` | Kod eksperymentów CRC i ARQ |
| `tests/plots/` | Skrypty generujące wykresy |
| `tests/charts/` | Zapisane wykresy PNG |
| `tests/results/` | Zapisane wyniki pomocnicze |

## 8. Eksperymenty CRC

### Parametry testów

Porównywane warianty:

- CRC-8
- CRC-16
- CRC-32

Rozmiary danych:

- 128 B
- 512 B
- 1024 B

Wartości BER:

- 0.0001
- 0.001
- 0.01
- 0.05

**Liczba prób na konfigurację: 80 000.**

Łącznie badanych jest 36 kombinacji parametrów:

3 warianty CRC × 3 długości danych × 4 wartości BER.

Daje to 2 880 000 pojedynczych prób transmisji ramek w podstawowym eksperymencie CRC.

### Analiza stabilizacji wyników CRC

Osobno wykonywany jest eksperyment sprawdzający zmiany uzyskiwanych wyników wraz ze wzrostem liczby prób.

Parametry:

- CRC-8, CRC-16 i CRC-32,
- długość danych: 512 B,
- BER = 0.001,
- maksymalna liczba prób: 100 000 dla każdego CRC,
- zapisywanie wyników co 10 000 prób.

Eksperyment stabilizacji obejmuje łącznie 300 000 prób, po 100 000 dla każdego wariantu CRC.

### Wykresy CRC

W katalogu `tests/charts/crc/` znajdują się następujące wykresy:

| Plik | Przedstawiane dane |
|---|---|
| `skutecznosc_crc.png` | Skuteczność wykrywania błędów przez CRC-8, CRC-16 i CRC-32 |
| `niewykryte_bledy_crc.png` | Liczba błędów niewykrytych przez samo CRC |
| `uszkodzone_ramki_crc.png` | Odsetek ramek uszkodzonych przez BSC dla CRC-16 |
| `stabilizacja_crc.png` | Zmiana wyników wykrywania błędów wraz ze wzrostem liczby prób |

Na wykresie `uszkodzone_ramki_crc.png` przedstawiono tylko CRC-16, ponieważ wykres ten dotyczy przede wszystkim wpływu długości ramki oraz BER na częstość jej uszkadzania.

Porównanie wszystkich trzech wariantów CRC znajduje się na pozostałych wykresach.

Kod eksperymentów CRC:

`tests/test/test_crc.py`

Skrypt generujący wykresy:

`tests/plots/wykresy_crc.py`

Uruchomienie testów i generowania wykresów CRC:

`python3 -m tests.plots.wykresy_crc`

**Uwaga:** powyższa komenda przeprowadza eksperymenty ponownie, dlatego ich wykonanie może być czasochłonne.

## 9. Eksperymenty ARQ

### Parametry podstawowe

Porównywane protokoły:

- Stop-and-Wait
- Go-Back-N
- Selective Repeat

Parametry transmisji:

| Parametr | Wartość |
|---|---|
| Rozmiar pliku testowego | 8192 B |
| Rozmiar danych w ramce | 128 B |
| Liczba ramek na plik | 64 |
| Rozmiar okna Go-Back-N i Selective Repeat | 4 |
| Liczba transmisji na konfigurację | 10 |
| Kod detekcyjny | CRC-16 |
| Hamming | Włączony lub wyłączony |
| Przepustowość łącza | 1 000 000 bit/s |
| Opóźnienie propagacji | 5 ms |

Plik testowy jest generowany automatycznie podczas eksperymentu.

W każdej konfiguracji wykonywanych jest 10 transmisji całego pliku, co odpowiada **640 ramkom danych na protokół i konfigurację**.

### Kanał BSC

Wartości BER wykorzystywane w testach:

- 0
- 0.0001
- 0.001

Wartość BER = 0 jest wykorzystywana jako przypadek odniesienia bez błędów.

Na wykresach dotyczących retransmisji przedstawiane są tylko wartości **0.0001 i 0.001**, ponieważ przy BER = 0 nie występują retransmisje.

Na wykresach czasu transmisji i przepustowości BER = 0 pozostawiono do porównania wydajności transmisji bez zakłóceń.

### Kanał Gilberta-Elliotta

Parametry stosowane w eksperymentach ARQ:

| Parametr | Wartość |
|---|---:|
| `p_gb` | 0.00045 |
| `p_bg` | 0.05 |
| `p_good` | 0.0001 |
| `p_bad` | 0.1 |

Teoretyczny długookresowy średni BER dla tych parametrów wynosi około **0.000991**.

W eksperymencie porównawczym zestawiono ten model z kanałem BSC o BER = 0.001.

### Wykresy protokołów ARQ

Katalog: `tests/charts/arq/`

**Porównanie protokołów**

`protokoly/porownanie_protokolow.png`

Wykres przedstawia średnią liczbę retransmisji podczas przesyłania jednego pliku dla trzech protokołów ARQ, z Hammingiem i bez Hamminga.

Uwzględnione wartości BER:

- 0.0001
- 0.001

**Wpływ kodowania Hamminga**

`hamming/wplyw_hamminga.png`

Wykres przedstawia odsetek ramek wymagających retransmisji w wariantach z Hammingiem i bez niego.

Uwzględnione wartości BER:

- 0.0001
- 0.001

**Rozkład liczby retransmisji**

`retransmisje/rozklad_retransmisji_ber_0_0001.png`

`retransmisje/rozklad_retransmisji_ber_0_0010.png`

Histogramy przedstawiają, ile ramek wymagało określonej liczby retransmisji, osobno dla każdego protokołu.

Pod wykresami umieszczono tabele z liczbą ramek przypadających na poszczególne kategorie retransmisji.

Dodatkowo podawana jest **łączna liczba retransmisji z 10 transmisji pliku**.

Nie jest generowany osobny histogram dla BER = 0.

### Wykresy porównania kanałów

Katalog z gotowymi wykresami:

`tests/charts/arq/kanaly/`

Pliki:

- `porownanie_kanalow_retransmisje.png` – średnia liczba retransmisji na plik.
- `porownanie_kanalow_procent.png` – odsetek ramek wymagających retransmisji.

W obu przypadkach porównywane są kanały BSC i Gilberta-Elliotta, z kodowaniem Hamminga i bez niego.

### Wykresy czasu transmisji i przepustowości

Katalog z gotowymi wykresami:

`tests/charts/arq/wydajnosc/`

Pliki:

- `bsc_czas_transmisji.png`
- `bsc_przepustowosc.png`
- `gilbert_elliott_czas_transmisji.png`
- `gilbert_elliott_przepustowosc.png`

Wykresy przedstawiają średni symulowany czas transmisji oraz przepustowość użyteczną dla poszczególnych protokołów i wariantów kodowania.

### Kod eksperymentów ARQ

Plik:

`tests/test/test_arq.py`

Skrypty wykresów:

- `tests/plots/wykresy_arq.py`
- `tests/plots/wykresy_kanaly.py`
- `tests/plots/wykresy_wydajnosc.py`

Polecenia uruchomienia:

- Wykresy protokołów i retransmisji: `python3 -m tests.plots.wykresy_arq`
- Porównanie kanałów: `python3 -m tests.plots.wykresy_kanaly`
- Czas i przepustowość: `python3 -m tests.plots.wykresy_wydajnosc`

Skrypt `wykresy_arq.py` może wykorzystać zachowane wyniki w pliku `tests/results/wyniki_arq_do_wykresow.json`, dzięki czemu nie jest konieczne ponowne uruchamianie symulacji.

Skrypty porównania kanałów i wydajności przeprowadzają własne symulacje podczas uruchomienia.

## 10. Aktualizacja wybranych wykresów bez ponownego wykonywania testów

Do odświeżenia wybranych wykresów można wykorzystać zapisane wyniki.

Skrypt:

`tests/plots/odswiez_wykresy_bez_testow.py`

Uruchomienie z głównego katalogu projektu:

`python3 -m tests.plots.odswiez_wykresy_bez_testow`

Skrypt korzysta z pomocniczych plików JSON:

- `tests/results/wyniki_arq_do_wykresow.json`
- `tests/results/uszkodzone_crc16_z_wykresu.json`

Odświeżane są:

- porównanie protokołów ARQ,
- wpływ kodowania Hamminga,
- histogramy retransmisji,
- wykres odsetka ramek uszkodzonych przez BSC.

Skrypt nie uruchamia ponownie eksperymentów CRC ani ARQ.

**Uwaga dotycząca katalogów:** istniejące wykresy porównania kanałów i wydajności znajdują się w `tests/charts/arq/`, natomiast obecne skrypty `wykresy_kanaly.py` i `wykresy_wydajnosc.py` mogą zapisywać nowo generowane wykresy do `tests/plots/charts/arq/`. Przy ponownym generowaniu należy sprawdzić ścieżkę podaną przez program.

## 11. Analizowane metryki

W eksperymentach wykorzystano następujące metryki:

### Testy CRC

- Odsetek ramek uszkodzonych przez kanał.
- Liczba błędów wykrytych przez CRC.
- Liczba błędów niewykrytych przez samo CRC.
- Procentowa skuteczność wykrywania błędów.
- Zmiana skuteczności wykrywania błędów wraz ze wzrostem liczby prób.

### Testy ARQ

- Łączna liczba retransmisji.
- Średnia liczba retransmisji na plik.
- Odsetek ramek wymagających co najmniej jednej retransmisji.
- Rozkład liczby retransmisji przypadających na jedną ramkę.
- Średni symulowany czas transmisji pliku.
- Przepustowość użyteczna.

### Czas transmisji

Czas transmisji wyznaczany jest w uproszczonym modelu symulacyjnym, który uwzględnia m.in.:

- czas nadawania ramek,
- opóźnienie propagacji,
- przesyłanie potwierdzeń,
- retransmisje i timeouty,
- dodatkowy narzut wynikający z kodowania Hamminga.

Nie jest to rzeczywisty czas wykonywania programu na komputerze.

### Przepustowość użyteczna

Przepustowość użyteczna obliczana jest jako stosunek liczby poprawnie dostarczonych bitów pliku do symulowanego czasu jego transmisji.

Wyniki przedstawiane są w Mb/s.

## 12. Informacje dodatkowe

Eksperymenty wykorzystują losowe przekłamania bitowe. W testach zastosowano stałe ziarno generatora liczb pseudolosowych w celu ułatwienia powtarzania eksperymentów.

Liczba prób, parametry kanałów i pozostałe ustawienia eksperymentów są zdefiniowane bezpośrednio w plikach testowych.

Pliki CSV w `tests/results/` mogą pochodzić ze starszych uruchomień projektu i nie muszą odpowiadać aktualnej liczbie prób określonej w kodzie. Aktualne ustawienia eksperymentów znajdują się w `tests/test/test_crc.py` oraz `tests/test/test_arq.py`.

README opisuje implementację, sposób uruchomienia i organizację eksperymentów. Szczegółowe omówienie wykresów, interpretacja uzyskanych wartości i wnioski końcowe zostały przedstawione w osobnym sprawozdaniu.