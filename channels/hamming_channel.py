
from coding.hamming import hamming_encode, hamming_decode


def with_hamming(channel_fn):
    def channel_with_hamming(frame):
        # Kodujemy całą ramkę razem z CRC
        encoded = hamming_encode(frame)

        # Przesyłamy zakodowaną ramkę przez kanał
        received = channel_fn(encoded)

        # Próbujemy poprawić błędy i odzyskać ramkę
        decoded = hamming_decode(received)

        return decoded

    return channel_with_hamming
