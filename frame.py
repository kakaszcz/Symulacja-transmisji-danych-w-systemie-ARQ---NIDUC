HEADER_SIZE = 5 #naglowek 5 bajtow
CRC_CONFIGS = { #kody crc: (liczba bitow, wielomian)
    "crc8": (8, 0x07), # standard CRC-8-CCITT / ITU-T I.432.1 (ATM)
    "crc16": (16, 0x1021), # CRC-16-CCITT (XMODEM)
    "crc32": (32, 0x04C11DB7), # CRC-32 IEEE 802.3 (wielomian Ethernet)
}

# Flagi
FLAG_DATA = 0b00000001 #ramka zawierajaca dane
FLAG_ACK  = 0b00000010 #ramka ACK
FLAG_NACK = 0b00000100 #ramka NACK
FLAG_LAST = 0b00001000 #ostatnia ramka transmisji


def _crc(data: bytes, width: int, poly: int) -> int: #jedna funkcja dla dowolnego CRC (wejscie bajty, wyjscie int)
    mask = (1 << width) - 1 #maska ucinajaca wynik do `width` bitow (np. 0xFF, 0xFFFF, 0xFFFFFFFF)
    top_bit = 1 << (width - 1) #najstarszy bit rejestru (np. 0x80, 0x8000, 0x80000000)
    crc = 0

    for byte in data:
        crc = crc ^ (byte << (width - 8)) #wrzucamy bajt danych na najstarsze bity rejestru (xor)
        for _ in range(8):
            oldest_bit = crc & top_bit #sprawdzamy czy najstarszy bit jest 1
            crc = crc << 1 #przesuwamy bity w lewo

            if oldest_bit != 0: #jesli oldest bit bylo 1, to xor z wielomianem
                crc = crc ^ poly

            crc = crc & mask #ucinamy bity do `width`

    return crc


def _calc_crc(content: bytes, crc_type: str) -> bytes:
    #content = naglowek+ładunek
    if crc_type not in CRC_CONFIGS:
        raise ValueError(f"Nieznany typ CRC: {crc_type}")

    width, poly = CRC_CONFIGS[crc_type]
    return _crc(content, width, poly).to_bytes(width // 8, "big") #Network Byte Order - standard RFC 1700 / IETF


def create_frame(number: int, payload: bytes = b"", frame_type: str = "DATA", is_last: bool = False, crc_type: str = "crc16") -> bytes:
    # w nawiasie wartosci domyslne

    #ustawiamy odpowiednia flage
    if frame_type == "DATA":
        flags = FLAG_DATA | (FLAG_LAST if is_last else 0)
    elif frame_type in ("ACK", "NACK"):
        flags = FLAG_ACK if frame_type == "ACK" else FLAG_NACK
        payload = b""
    else:
        raise ValueError(f"Nieznany typ ramki: {frame_type}")

    #sklejamy wszystko w ramke (numer+flaga+dlugosc + ładunek + crc)
    content = number.to_bytes(2, "big") + bytes([flags]) + len(payload).to_bytes(2, "big") + payload
    return content + _calc_crc(content, crc_type)


def create_data_frame(number: int, payload: bytes, is_last: bool = False, crc_type: str = "crc16") -> bytes:
    return create_frame(number, payload=payload, frame_type="DATA", is_last=is_last, crc_type=crc_type)


def create_ack_frame(number: int, crc_type: str = "crc16") -> bytes:
    return create_frame(number, frame_type="ACK", crc_type=crc_type)


def create_nack_frame(number: int, crc_type: str = "crc16") -> bytes:
    return create_frame(number, frame_type="NACK", crc_type=crc_type)


def read_frame(frame: bytes, crc_type: str = "crc16") -> tuple[str, int, bytes, bool]:
    if crc_type not in CRC_CONFIGS:
        raise ValueError(f"Nieznany typ CRC: {crc_type}")

    crc_size = CRC_CONFIGS[crc_type][0] // 8
    #sprawdza minimalna dlugosc ramki (np dla ack naglowek+kod crc)
    if len(frame) < HEADER_SIZE + crc_size:
        raise ValueError("Ramka za krótka")

    #odcinamy crc z naszej ramki i sprawdzamy czy dlugosc crc jest odpowiednia
    content, received_crc = frame[:-crc_size], frame[-crc_size:]
    if received_crc != _calc_crc(content, crc_type):
        raise ValueError("Błąd CRC")

    #dzielimy ramke na odpowiednie czesci i pozniej sprawdzamy czy maja odpowiednia dlugosc
    number = int.from_bytes(frame[0:2], "big")
    flags = frame[2]
    payload_len = int.from_bytes(frame[3:5], "big")
    payload = frame[HEADER_SIZE:-crc_size]

    if len(payload) != payload_len:
        raise ValueError("Zła długość ładunku")

    types = []
    #sprawdzamy ktora flaga jest w ramce
    for f, t in (
        (FLAG_DATA, "DATA"),
        (FLAG_ACK, "ACK"),
        (FLAG_NACK, "NACK")):
        if (flags & f) != 0:  #andem sprawdzamy czy odpowiedni bit jest 1
            types.append(t)  #jesli tak, wrzucamy go do types

    if len(types) != 1:
        raise ValueError("Błędne flagi ramki")

    #zwracamy rozpakowaną ramke: typ, numer, ladunek, czy jest ostatnia
    # w tej kolejnosci, bo w tej odbiornik czyta ramke
    return types[0], number, payload, bool(flags & FLAG_LAST)