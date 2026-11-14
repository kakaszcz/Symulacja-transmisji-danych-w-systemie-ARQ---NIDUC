import random

def bsc(frame, error_probability):
    received = bytearray(frame)

    for bit in range(9):
        if random.random() < error_probability:
            byte_index = len(received) - 1 - bit //8
            bit_index = bit% 8

            received[byte_index] ^= (1<<bit_index)
    return bytes(received)
