from frame import create_frame, read_frame
from bsc import bsc

error_probability = 0.01


#przykładowe dane, obiekt typu bytes - 10 bajtow danych
data = b"HelloWorld"


# tworzymy ramkę numer 0
frame = create_frame(0, data, True)


print("=== NADAWCA ===")
print("Dane:", data)
print("Ramka (hex):", frame.hex())
print("Długość ramki:", len(frame), "B")

#przesylanie przez BSC
received = bsc(frame, error_probability)

print("\n=== KANAŁ BSC ===")
print("Prawdopodobieństwo błędu:", error_probability)
print("Odebrana ramka:", received.hex())


#odbiorca sprawdza CRC
print("\n=== ODBIORCA ===")

try:

    number, payload, is_last = read_frame(received)

    print("CRC poprawne!")

    print("Numer ramki:", number)

    print("Odebrane dane:", payload)

    print("Ostatnia ramka:", is_last)

except ValueError as error:

    print("Wykryto błąd:", error)