import random


def bsc(frame, error_probability):

    received = bytearray(frame)

    for i in range(len(received)):

        for bit in range(8): #kazdy bit aktualnego bajtu

            if random.random() < error_probability:
                mask = 1 << bit #pomocniczy bajt ktory w miejscu bitu ktory chcemy obrocic ma 1 a reszte 0
                received[i] ^= mask #obracamy za pomoca XOR

    return bytes(received)