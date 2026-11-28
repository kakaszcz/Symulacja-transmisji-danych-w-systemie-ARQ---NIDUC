
import random

from frame import create_frame, read_frame, _calc_crc, CRC_SIZES
from bsc import bsc
from wykresy_crc import generuj_wykresy


# Parametry testów
CRC_TYPES = ["crc8", "crc16"]
DATA_SIZES = [10, 100, 1000]
ERROR_PROBABILITIES = [0.001, 0.01, 0.05]
NUMBER_OF_TESTS = 1000


def test_crc(crc_type, data_size, error_probability):
    correct_frames = 0
    detected_crc = 0
    detected_other = 0
    undetected_errors = 0

    # Tworzymy przykładowe dane
    data = b"A" * data_size

    # Tworzymy ramkę
    frame = create_frame(0, data, is_last=True, crc_type=crc_type)

    for _ in range(NUMBER_OF_TESTS):

        # Przepuszczamy ramkę przez kanał BSC
        received = bsc(frame, error_probability)

        # Sprawdzamy, czy ramka została zmieniona
        if received == frame:
            correct_frames += 1
            continue

        # Oddzielamy zawartość od CRC
        crc_size = CRC_SIZES[crc_type]
        content = received[:-crc_size]
        received_crc = received[-crc_size:]

        # Sprawdzamy CRC
        if received_crc != _calc_crc(content, crc_type):
            detected_crc += 1
        else:
            try:
                read_frame(received, crc_type)
                undetected_errors += 1
            except ValueError:
                detected_other += 1

    return correct_frames, detected_crc, detected_other, undetected_errors


def main():
    random.seed(42)

    # Tutaj zapisujemy wyniki do wykresów
    results = []

    print("=== TESTY CRC-8 I CRC-16 ===")
    print("Liczba prób:", NUMBER_OF_TESTS)

    for crc_type in CRC_TYPES:
        print(f"\n===== {crc_type.upper()} =====")

        for data_size in DATA_SIZES:
            for error_probability in ERROR_PROBABILITIES:

                correct, detected_crc, detected_other, undetected = test_crc(
                    crc_type,
                    data_size,
                    error_probability
                )

                corrupted = detected_crc + detected_other + undetected

                if corrupted > 0:
                    detection_rate = detected_crc / corrupted * 100
                else:
                    detection_rate = 0

                # Zapisujemy wyniki jednego eksperymentu
                results.append({
                    "crc_type": crc_type,
                    "data_size": data_size,
                    "error_probability": error_probability,
                    "correct": correct,
                    "corrupted": corrupted,
                    "detected_crc": detected_crc,
                    "detected_other": detected_other,
                    "undetected": undetected,
                    "detection_rate": detection_rate
                })

                # Wyświetlamy wyniki
                print(f"\nDługość danych: {data_size} bajtów")
                print(f"Prawdopodobieństwo błędu bitu: {error_probability}")
                print(f"Ramki bez zmian: {correct}")
                print(f"Uszkodzone ramki: {corrupted}")
                print(f"Błędy wykryte przez CRC: {detected_crc}")
                print(f"Błędy wykryte przez inne kontrole: {detected_other}")
                print(f"Błędy niewykryte: {undetected}")
                print(f"Skuteczność CRC: {detection_rate:.2f}%")

    # Generujemy wykresy z zapisanych wyników
    generuj_wykresy(results)

    print("\nTesty i wykresy zakończone.")


if __name__ == "__main__":
    main()
