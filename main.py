import random




def create_frame(data): 
    value = int.from_bytes(data, "big")


    ones = value.bit_count()


    if ones % 2 == 0:
        parity_bit = 0
    else:
        parity_bit = 1

    frame = (value<<1) | parity_bit #przesuwamy wszystkie bity o 1 miejsce w lewo i dopisujemy parity bit

    return frame.to_bytes(2, "big") #zapisuje wynik jako dwa bajty, big czyli najpierw zapisujemy bajt zawierajacy najbardziej znaczace bity



def bsc(frame, error_probability):
    received = bytearray(frame)

    for bit in range(9):
        if random.random() < error_probability:
            byte_index = len(received) - 1 - bit // 8 #w ktorym bajcie znajduje sie bit
            bit_index = bit % 8 #pozycja bitu w tym bajcie

            received[byte_index] ^= (1 << bit_index) #odwrocenie wskazanego bitu

    return bytes(received)




def check_frame(frame):
    ones = 0

    for byte in frame:
        ones += byte.bit_count()

    return ones % 2 == 0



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