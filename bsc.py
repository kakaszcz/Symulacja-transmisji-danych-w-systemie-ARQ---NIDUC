import random


def bsc(frame, error_probability):

    received = bytearray(frame)

    for i in range(len(received)):

        for bit in range(8): #kazdy bit aktualnego bajtu

            if random.random() < error_probability:

                received[i] ^= (1 << bit) #obracamy za pomoca XOR

    return bytes(received)
