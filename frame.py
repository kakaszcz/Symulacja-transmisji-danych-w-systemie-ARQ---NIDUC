import binascii

HEADER_SIZE = 5 #naglowek 5 bajtow
CRC_SIZE = 2 #czyli CRC-16

# Flagi
FLAG_DATA = 0b00000001 #ramka zawierajaca dane
FLAG_LAST = 0b00001000 #ostatnia ramka transmisji

def create_frame(number, payload, is_last):

    flags = FLAG_DATA 

    if is_last == True:
        flags = flags | FLAG_LAST

    # naglowek
    header = (
        number.to_bytes(2, "big") #zamiana numeru ramki na liczbe binarna na 2 bajtach, big czyi zapisujemy jako pierwszy bardziej znaczacy bajt
        + len(payload).to_bytes(2, "big") #dlugosc ladunku na dwoch bajtach
        + bytes([flags])
    )

    #laczenie naglowek + dane
    content = header + payload

    #obliczanie CRC
    crc = binascii.crc_hqx(content, 0xFFFF)

    #dolaczamy CRC do danych i naglowka (zamieniamy CRC na dwa bajty) 
    frame = content + crc.to_bytes(2, "big")

    return frame


#odczytanie i sprawdzenie ramki
def read_frame(frame):

    if len(frame) < HEADER_SIZE + CRC_SIZE:
        raise ValueError("Ramka jest za krótka") #funkcja przerywa dzialanie

    #oddzielanie  CRC od reszty i zapisanie reszty w content
    content = frame[:-CRC_SIZE]

    received_crc = int.from_bytes(
        frame[-CRC_SIZE:], "big" #pobieramy ostatnie dwa bajty od konca i zamieniamy spowrotem na int
    )

    #obliczamy CRC z otrzymanego naglowka i ladunku
    calculated_crc = binascii.crc_hqx(content, 0xFFFF)

    if received_crc != calculated_crc: #porownujemy CRC nowe obliczone z tym co odebralismy
        raise ValueError("Błąd CRC - ramka uszkodzona")

    # Odczytujemy nagłówek
    number = int.from_bytes(frame[0:2], "big")
    payload_length = int.from_bytes(frame[2:4], "big")
    flags = frame[4] #samo zwraca int

    # Odczytujemy ładunek
    payload = frame[HEADER_SIZE:-CRC_SIZE] #pobieramy od indeksu gdzie zaczyna sie ladunek do miejsca gdzie zaczyna sie CRC

    if len(payload) != payload_length: #spr dlugosci ladunku
        raise ValueError("Nieprawidłowa długość ładunku")

    if not (flags & FLAG_DATA): 
        raise ValueError("To nie jest ramka danych")

    is_last = bool(flags & FLAG_LAST)

    return number, payload, is_last
