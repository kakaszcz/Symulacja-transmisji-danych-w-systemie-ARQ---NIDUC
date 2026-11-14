from bsc import bsc
from frame import create_frame, check_frame

def send(data, error_probability):

    frame = create_frame(data)

    attempts = 0

    while True:

        attempts += 1

        print("\nPróba:", attempts)
        print("Wysyłam:  ", format(int.from_bytes(frame, "big"), "09b"))

        received = bsc(frame, error_probability)

        print("Odebrano: ", format(int.from_bytes(received, "big"), "09b"))

        if check_frame(received):
            print("ACK - ramka poprawna!")
            break
        else:
            print("BŁĄD - wysyłam ponownie!")

    print("\nLiczba prób:", attempts)



send(bytes([0b10110010]), 0.1)