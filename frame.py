

def create_frame(data):
    value = int.from_bytes(data, "big")

    ones = value.bit_count()

    if ones % 2 == 0:
        parity_bit = 0
    else:
        parity_bit = 1

    frame = (value << 1) | parity_bit

    return frame.to_bytes(2, "big")


def check_frame(frame):
    ones = 0

    for byte in frame:
        ones += byte.bit_count()

    return ones % 2 == 0