
from collections import Counter


class TransmissionStats:
    def __init__(self):
        # Liczba wysłań każdej ramki DATA
        # Klucz: numer ramki, wartość: liczba wysłań
        self.data_sends = {}

    def record_data_send(self, frame_number):
        # Rejestrujemy każde wysłanie ramki,
        # zarówno pierwsze, jak i kolejne
        self.data_sends[frame_number] = (
            self.data_sends.get(frame_number, 0) + 1
        )

    def retransmissions_for_frame(self, frame_number):
        # Pierwsze wysłanie nie jest retransmisją
        sends = self.data_sends.get(frame_number, 0)
        return max(0, sends - 1)

    def retransmission_histogram(self):
        # Liczymy, ile ramek ponowiono 0, 1, 2, 3... razy
        histogram = Counter()

        for frame_number in self.data_sends:
            retries = self.retransmissions_for_frame(frame_number)
            histogram[retries] += 1

        return dict(sorted(histogram.items()))

    def summary(self):
        # Podsumowanie wszystkich wysłań ramek DATA
        unique_frames = len(self.data_sends)
        total_sends = sum(self.data_sends.values())
        retransmissions = total_sends - unique_frames

        frames_retransmitted = sum(
            1 for sends in self.data_sends.values()
            if sends > 1
        )

        return {
            "unique_frames": unique_frames,
            "total_data_sends": total_sends,
            "total_retransmissions": retransmissions,
            "frames_retransmitted": frames_retransmitted,
            "retransmission_histogram": (
                self.retransmission_histogram()
            )
        }
