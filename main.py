
from frame import create_frame, read_frame


#przykładowe dane, obiekt typu bytes - 10 bajtow danych
data = b"HelloWorld"


# tworzymy ramkę numer 0
frame = create_frame(0, data, True)


print("=== NADAWCA ===")
print("Dane:", data)
print("Długość danych:", len(data), "B")
print("Długość ramki:", len(frame), "B")
print("Ramka (hex):", frame.hex())


#odbiorca odczytuje ramke
number, payload, is_last = read_frame(frame) #przypisanie wynikow do zmiennych


print("\n=== ODBIORCA ===")
print("Numer ramki:", number)
print("Odebrane dane:", payload)
print("Ostatnia ramka:", is_last)
print("Czy dane są identyczne?", data == payload)


#test wykrywania bledu
print("\n=== TEST BŁĘDU ===")

damaged = bytearray(frame) #kopiujemy nasza ramke do nowej zmiennej

#odwracamy jeden bit dla testu
damaged[5] ^= 1

try:
    read_frame(bytes(damaged))
    print("Nie wykryto błędu!")

except ValueError as error:
    print("Wykryto błąd:", error)
