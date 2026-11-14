from frame import create_frame, read_frame
from stop_and_wait import stop_and_wait

error_probability = 0.01

#przykładowe dane, obiekt typu bytes - 10 bajtow danych
data = b"HelloWorld"

# tworzymy ramkę numer 0
frame = create_frame(0, data, True)


print("=== NADAWCA ===")
print("Dane:", data)
print("Wysylana ramka:", frame.hex())

#stop and wait:
number, payload, is_last, attempts = stop_and_wait(frame, error_probability)

print("\n=== ODBIORCA ===")
print("Numer ramki:", number)
print("Odebrane dane:", payload)
print("Ostatnia ramka:", is_last)
print("Liczba prób:", attempts)
print("Liczba retransmisji:", attempts - 1) #bo pierwsze wyslanie nie jest retransmisja
print("Czy dane są identyczne?", data == payload)