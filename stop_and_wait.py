from bsc import bsc
from frame import read_frame


def stop_and_wait(frame, error_probability):

    attempts = 0

    while True:

        attempts += 1

        print("\nPróba:", attempts)

        received = bsc(frame, error_probability)

        try:
            number, payload, is_last = read_frame(received)

            print("ACK - ramka przeszła kontrolę CRC!")
            return number, payload, is_last, attempts

        except ValueError:
            print("BŁĄD CRC - wysyłam ponownie!")
