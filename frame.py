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

def _calc_crc(content: bytes, crc_type: str) -> bytes:
    #gotowe funkcje do liczenia crc (poza crc-8)
    #content = naglowek+ładunek
    #TODO liczenie crc recznie

    if crc_type == "crc8":
        return _crc8(content).to_bytes(1, "big")
    if crc_type == "crc16":
        return binascii.crc_hqx(content, 0xFFFF).to_bytes(2, "big")
    if crc_type == "crc32":
        return (binascii.crc32(content)).to_bytes(4, "big")
    raise ValueError(f"Nieznany typ CRC: {crc_type}")


def create_frame(number: int, payload: bytes = b"", frame_type: str = "DATA", is_last: bool = False, crc_type: str = "crc16") -> bytes:
    if frame_type == "DATA":
        flags = FLAG_DATA | (FLAG_LAST if is_last else 0)
    elif frame_type in ("ACK", "NACK"):
        flags = FLAG_ACK if frame_type == "ACK" else FLAG_NACK
        payload = b""
    else:
        raise ValueError(f"Nieznany typ ramki: {frame_type}")

    content = number.to_bytes(2, "big") + len(payload).to_bytes(2, "big") + bytes([flags]) + payload
    return content + _calc_crc(content, crc_type)


def create_ack_frame(number: int, crc_type: str = "crc16") -> bytes:
    return create_frame(number, frame_type="ACK", crc_type=crc_type)


def read_frame(frame: bytes, crc_type: str = "crc16") -> tuple[str, int, bytes, bool]:
    crc_size = CRC_SIZES[crc_type]
    if len(frame) < HEADER_SIZE + crc_size:
        raise ValueError("Ramka za krótka")

    content, received_crc = frame[:-crc_size], frame[-crc_size:]
    if received_crc != _calc_crc(content, crc_type):
        raise ValueError("Błąd CRC")

    number = int.from_bytes(frame[0:2], "big")
    payload_len = int.from_bytes(frame[2:4], "big")
    flags = frame[4]
    payload = frame[HEADER_SIZE:-crc_size]

    if len(payload) != payload_len:
        raise ValueError("Zła długość ładunku")

    types = [t for f, t in ((FLAG_DATA, "DATA"), (FLAG_ACK, "ACK"), (FLAG_NACK, "NACK")) if flags & f]
    if len(types) != 1:
        raise ValueError("Błędne flagi ramki")

    return types[0], number, payload, bool(flags & FLAG_LAST)