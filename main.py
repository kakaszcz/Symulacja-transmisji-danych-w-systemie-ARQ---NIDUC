import random




def create_frame(data): 
    ones = data.count("1") #ile jedynek wystepuje w tym stringu

    if ones % 2 == 0:
        parity_bit = "0"
    else:
        parity_bit = "1"

    return data + parity_bit



def bsc(frame, error_probability):
    received = ""

    for bit in frame:

        # Losujemy liczbę od 0 do 1
        if random.random() < error_probability: #daje losowa liczbe od0.0 do 1.0

            # Odwracamy bit
            if bit == "0":
                received += "1"
            else:
                received += "0"

        else:
            received += bit

    return received




def check_frame(frame):
    ones = frame.count("1")

    # Poprawna ramka ma parzystą liczbę jedynek
    return ones % 2 == 0



def send(data, error_probability):

    frame = create_frame(data)

    attempts = 0

    while True:

        attempts += 1

        print("\nPróba:", attempts)
        print("Wysyłam:  ", frame)

        received = bsc(frame, error_probability)

        print("Odebrano: ", received)

        if check_frame(received):
            print("ACK - ramka poprawna!")
            break
        else:
            print("BŁĄD - wysyłam ponownie!")

    print("\nLiczba prób:", attempts)



send("10110010", 0.1)