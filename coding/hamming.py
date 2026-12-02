
# Rozszerzony kod Hamminga (8,4) - SECDED
# 4 bity danych -> 8 bitów kodowych
# Układ: P1 P2 D1 P4 D2 D3 D4 P0


def _encode_nibble(nibble): #f pomocnicza, bierze 4 bity, oblicza P1P2P4P0), tworzy 8 bitowe slowo
    # Wyciągamy cztery bity danych
    d1 = (nibble >> 3) & 1 #przesun bity o tyle pozycji i pozostaw najmlodszy
    d2 = (nibble >> 2) & 1
    d3 = (nibble >> 1) & 1
    d4 = nibble & 1

    # Obliczamy bity kontrolne (parzystość parzysta)
    p1 = d1 ^ d2 ^ d4
    p2 = d1 ^ d3 ^ d4
    p4 = d2 ^ d3 ^ d4

    # Parzystość całego słowa
    p0 = p1 ^ p2 ^ d1 ^ p4 ^ d2 ^ d3 ^ d4

    # Tworzymy słowo 8-bitowe
    bits = [p1, p2, d1, p4, d2, d3, d4, p0]

    result = 0
    for bit in bits:
        result = (result << 1) | bit

    return result


def _decode_codeword(codeword): #oblicza syndrom, spr parzystosc, ewentualnie zamienia pojedynczy bit
    # Rozdzielamy bajt na osiem bitów.
    # Indeksy 1-8 odpowiadają pozycjom kodu Hamminga.
    bits = [0] + [ #zamieniamy na liste 9 elem bo pierwszy bit = 0 jest pomocniczy zeby nam sie zgadzaly numerki
        (codeword >> (8 - i)) & 1
        for i in range(1, 9)
    ]

    # Sprawdzamy grupy kontrolne
    s1 = bits[1] ^ bits[3] ^ bits[5] ^ bits[7]
    s2 = bits[2] ^ bits[3] ^ bits[6] ^ bits[7]
    s4 = bits[4] ^ bits[5] ^ bits[6] ^ bits[7]

    # Syndrom wskazuje potencjalny błędny bit
    syndrome = s1 + 2 * s2 + 4 * s4 #mnozymy przez wagi binarne

    # Sprawdzamy parzystość całego słowa
    overall_parity = 0
    for bit in bits[1:]:
        overall_parity ^= bit

    # Decyzja dekodera SECDED
    if syndrome == 0 and overall_parity == 0:
        pass  # Brak wykrytego błędu

    elif syndrome != 0 and overall_parity == 1:
        # Jeden błąd na pozycji 1-7
        bits[syndrome] ^= 1 #od razu odwracamy

    elif syndrome == 0 and overall_parity == 1:
        # Uszkodzony dodatkowy bit P0
        bits[8] ^= 1

    else:
        # Syndrom != 0 i parzystość poprawna
        # Wykryto podwójny błąd (przy maks. 2 błędach)
        raise ValueError(
            "Hamming SECDED: wykryto błąd podwójny"
        )

    # Odczytujemy pierwotne cztery bity danych
    d1 = bits[3]
    d2 = bits[5]
    d3 = bits[6]
    d4 = bits[7]

    return (d1 << 3) | (d2 << 2) | (d3 << 1) | d4 #odzyskanie 4 bitow


def hamming_encode(data: bytes) -> bytes:
    encoded = bytearray()

    for byte in data:
        # Dzielimy bajt na dwie połówki po 4 bity
        high = (byte >> 4) & 0x0F
        low = byte & 0x0F

        # Każdą połówkę kodujemy na 8 bitów
        encoded.append(_encode_nibble(high))
        encoded.append(_encode_nibble(low))

    return bytes(encoded)


def hamming_decode(data: bytes) -> bytes:
    # Każdy oryginalny bajt odpowiada dwóm
    # bajtom zakodowanym
    if len(data) % 2 != 0:
        raise ValueError(
            "Niepoprawna długość danych Hamminga"
        )

    decoded = bytearray()

    for i in range(0, len(data), 2):
        high = _decode_codeword(data[i])
        low = _decode_codeword(data[i + 1])

        # Łączymy dwie połówki w oryginalny bajt
        decoded.append((high << 4) | low)

    return bytes(decoded)
