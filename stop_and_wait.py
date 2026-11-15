from bsc import bsc
from frame import read_frame, create_frame


def stop_and_wait(frame, error_probability, crc_type="crc16"): #domyslne crc to 16

    attempts = 0
    _, expected_number, _, _ = read_frame(frame, crc_type) #odczytanie numeru oryginalnej ramki
    data_received = False #zapamietujemy czy odbiorca juz przyjal dane

    while True: #petla konczy sie dopiero gdzy otrzymamy ACK

        attempts += 1

        print("\nPróba:", attempts)

        received = bsc(frame, error_probability) #nadawca wysyla ramke przez BSC

        try: #odbiorca spodziewa sie ramki typu data i sprawdza
            frame_type, number, payload, is_last = read_frame(received, crc_type) #wrzucamy do read_frame ramke ktora przeszla przez BSC, jesli CRC jest poprawne funkcja zwr 4 wartosci

            if frame_type != "DATA":
                raise ValueError("Odebrano niewłaściwy typ ramki")
            if number != expected_number:
                raise ValueError("Nieprawidłowy numer ramki")
            if not data_received:
                saved_number = number
                saved_payload = payload
                saved_is_last = is_last
                data_received = True
                print("Odbiorca: przyjęto dane")
            else: print("Odbiorca: duplikat, nie zapisuję")
            
        #odbiorca tworzy ACK lub NACK
            response = create_frame(number, frame_type="ACK", crc_type=crc_type)
            print("Odbiorca: wysyłam ACK")

        except ValueError:
            response = create_frame(expected_number, frame_type="NACK", crc_type=crc_type) 
            print("Odbiorca: wykryto błąd, wysyłam NACK")

        received_response = bsc(response, error_probability) #ACK lub NACK tez przechodzi przez BSC
        try:
            response_type, response_number, _, _ = read_frame(received_response, crc_type)
            if response_number != expected_number:
                raise ValueError("Nieprawidłowy numer potwierdzenia")
        except ValueError:
            print("Nadawca: uszkodzone ACK/NACK - timeout")
            print("Nadawca: retransmisja")
            continue

        if response_type == "ACK":
            if not data_received:
                print("Nadawca: nieoczekiwane ACK - ponawiam")
                continue

            print("Nadawca: otrzymano ACK!")
            return saved_number, saved_payload, saved_is_last, attempts
        elif response_type == "NACK": 
            print("Nadawca: otrzymano NACK - retransmisja")

        else:
            print("Nadawca: otrzymano NACK - ponawiam transmisję")
