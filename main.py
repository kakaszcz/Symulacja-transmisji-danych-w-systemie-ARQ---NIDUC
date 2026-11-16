from frame import create_frame
from stop_and_wait import stop_and_wait
from bsc import bsc
from gilbert_elliott import GilbertElliott

error_probability = 0.01

# przykładowe dane, obiekt typu bytes - 10 bajtów danych
data = b"HelloWorld"

# tworzymy ramkę numer 0 (is_last=True, bo to jedyna ramka)
frame = create_frame(0, data, is_last=True)

print("=== NADAWCA ===")
print("Dane:", data)
print("Wysyłana ramka:", frame.hex())

# wybór kanału:
channel = lambda x: bsc(x, error_probability)
#channel = GilbertElliott(p_gb=0.01, p_bg=0.2, p_good=0.0001, p_bad=0.3)

number, payload, is_last, attempts, elapsed_time = stop_and_wait(
    frame,
    channel_fn=channel,
    verbose=True
)

print("\n=== ODBIORCA ===")
print("Numer ramki:", number)
print("Odebrane dane:", payload)
print("Ostatnia ramka:", is_last)
print("Liczba prób:", attempts)
print("Liczba retransmisji:", attempts - 1)  # bo pierwsze wysłanie nie jest retransmisją
print(f"Czas transmisji: {elapsed_time * 1000:.2f} ms")
print("Czy dane są identyczne?", data == payload)