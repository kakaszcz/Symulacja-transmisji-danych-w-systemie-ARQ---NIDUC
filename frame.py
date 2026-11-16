import binascii

HEADER_SIZE = 5 #naglowek 5 bajtow
CRC_SIZES = {"crc8": 1, "crc16": 2, "crc32": 4} #kody crc

# Flagi
FLAG_DATA = 0b00000001 #ramka zawierajaca dane
FLAG_ACK  = 0b00000010 #ramka ACK
FLAG_NACK = 0b00000100 #ramka NACK
FLAG_LAST = 0b00001000 #ostatnia ramka transmisji

def _crc8(data: bytes) -> int: #wejscie bajty, wyjscie int (pozniej konwertujemy na bajt)
    crc = 0
    for byte in data:
        crc = crc ^ byte #gdy roznica daje 1, xor
        for _ in range(8):

            oldest_bit = crc & 0x80 #0x80 = 1000 0000, sprawdzamy czy jest 1

            crc = crc << 1 #przesuwamy bity w lewo

            if oldest_bit != 0: #jesli oldest bit było 1, to xor z 0000 0111
                crc = crc ^ 0x07 #0000 0111, gwarantuje najwyzsza wykrywalnosc

            crc = crc & 0xFF #0xFF = 1111 1111, ucinamy bity do 8

    return crc

def _crc16(data: bytes) -> int: #standard CRC-16-CCITT (wielomian 0x1021, start 0xFFFF)
    crc = 0xFFFF
    for byte in data:
        crc = crc ^ (byte << 8) #wrzucamy bajt danych na starszą połowę 16-bitowego rejestru
        for _ in range(8):
            oldest_bit = crc & 0x8000 #0x8000 = 1000 0000 0000 0000, sprawdzamy 16. bit
            crc = crc << 1 #przesuwamy bity w lewo

            if oldest_bit != 0: #jesli najstarszy bit byl 1, robimy xor z wielomianem 0x1021
                crc = crc ^ 0x1021

            crc = crc & 0xFFFF #ucinamy wynik do 16 bitow

    return crc


def _crc32(data: bytes) -> int: #standard CRC-32 IEEE 802.3 (wielomian odbity 0xEDB88320)
    #lustrzane odbicie, bo karty sieciowe wysylaja bity od najmlodszego (kod zgodny z rzeczywistoscia)
    crc = 0xFFFFFFFF
    for byte in data:
        crc = crc ^ byte #xor kolejnego bajtu z mlodsza czescia rejestru
        for _ in range(8):
            youngest_bit = crc & 1 #sprawdzamy najmlodszy bit (w CRC-32 przesuwamy w prawo)
            crc = crc >> 1 #przesuwamy bity w prawo

            if youngest_bit != 0: #jesli najmlodszy bit byl 1, robimy xor z odbitym wielomianem
                crc = crc ^ 0xEDB88320

    return crc ^ 0xFFFFFFFF #na koniec odwracamy wszystkie 32 bity


def _calc_crc(content: bytes, crc_type: str) -> bytes:
    #content = naglowek+ładunek
    if crc_type == "crc8":
        return _crc8(content).to_bytes(1, "big")
    if crc_type == "crc16":
        return _crc16(content).to_bytes(2, "big")
    if crc_type == "crc32":
        return _crc32(content).to_bytes(4, "big")
    raise ValueError(f"Nieznany typ CRC: {crc_type}")


def create_frame(number: int, payload: bytes = b"", frame_type: str = "DATA", is_last: bool = False, crc_type: str = "crc16") -> bytes:
    #w nawiasie wartosci domyslne

    #ustawiamy odpowiednia flage
    if frame_type == "DATA":
        flags = FLAG_DATA | (FLAG_LAST if is_last else 0)
    elif frame_type in ("ACK", "NACK"):
        flags = FLAG_ACK if frame_type == "ACK" else FLAG_NACK
        payload = b""
    else:
        raise ValueError(f"Nieznany typ ramki: {frame_type}")

    #sklejamy wszystkow w ramke (numer+dlugosc+flaga + ładunek + crc)
    content = number.to_bytes(2, "big") + len(payload).to_bytes(2, "big") + bytes([flags]) + payload
    return content + _calc_crc(content, crc_type)


def create_data_frame(number: int, payload: bytes, is_last: bool = False, crc_type: str = "crc16") -> bytes:
    return create_frame(number, payload=payload, frame_type="DATA", is_last=is_last, crc_type=crc_type)


def create_ack_frame(number: int, crc_type: str = "crc16") -> bytes:
    return create_frame(number, frame_type="ACK", crc_type=crc_type)


def create_nack_frame(number: int, crc_type: str = "crc16") -> bytes:
    return create_frame(number, frame_type="NACK", crc_type=crc_type)

def read_frame(frame: bytes, crc_type: str = "crc16") -> tuple[str, int, bytes, bool]:
    crc_size = CRC_SIZES[crc_type]
    #sprawdza minimalna dlugosc ramki (np dla ack naglowek+kod crc)
    if len(frame) < HEADER_SIZE + crc_size:
        raise ValueError("Ramka za krótka")

    #odcinamy crc z naszej ramki i sprawdzamy czy dlugosc crc jest odpowiednia
    content, received_crc = frame[:-crc_size], frame[-crc_size:]
    if received_crc != _calc_crc(content, crc_type):
        raise ValueError("Błąd CRC")

    #dzielimy ramke na odpowiednie czesci i pozniej sprawdzamy czy maja odpowiednia dlugosc
    number = int.from_bytes(frame[0:2], "big")
    payload_len = int.from_bytes(frame[2:4], "big")
    flags = frame[4]
    payload = frame[HEADER_SIZE:-crc_size]

    if len(payload) != payload_len:
        raise ValueError("Zła długość ładunku")

    types = []
    #sprawdzamy ktora flaga jest w ramce
    for f, t in ((FLAG_DATA, "DATA"), (FLAG_ACK, "ACK"), (FLAG_NACK, "NACK")):
        if (flags & f) != 0:  #andem sprawdzamy czy odpowiedni bit jest 1
            types.append(t)  #jesli tak, wrzucamy go do types

    if len(types) != 1:
        raise ValueError("Błędne flagi ramki")

    #zwracamy rozpakowaną ramke: typ, numer, ladunek, czy jest ostatnia
    #w tej kolejnosci, bo w tej odbiornik czyta ramke
    return types[0], number, payload, bool(flags & FLAG_LAST)