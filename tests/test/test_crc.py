
import random

from coding.frame import create_frame, read_frame, _calc_crc, CRC_CONFIGS
from channels.bsc import bsc

# Parametry testów
CRC_TYPES = ["crc8", "crc16", "crc32"]
DATA_SIZES = [128, 512, 1024]
ERROR_PROBABILITIES = [0.0001, 0.001, 0.01, 0.05]
NUMBER_OF_TESTS = 80000

# Parametry eksperymentu ze zwiększaniem liczby prób
TEST_STEP = 10000
MAX_TESTS = 100000
CONVERGENCE_DATA_SIZE = 512
CONVERGENCE_BER = 0.001

# Stałe ziarno losowania pozwala powtórzyć eksperyment
RANDOM_SEED = 12345

SMALL_DATA_SIZES = [1, 32, 100]
SMALL_ERROR_PROBABILITIES = [0.001, 0.01]


def empty_counters():
    return {
        "correct_frames": 0,
        "detected_crc": 0,
        "detected_other": 0,
        "undetected_errors": 0
    }


def perform_trial(frame, crc_type, error_probability, counters):
    # Przesyłamy ramkę przez kanał BSC
    received = bsc(frame, error_probability)

    # Sprawdzamy, czy ramka zmieniła się podczas transmisji
    if received == frame:
        counters["correct_frames"] += 1
        return

    # Oddzielamy odebrane CRC od pozostałej zawartości ramki
    crc_size = CRC_CONFIGS[crc_type][0] // 8
    content = received[:-crc_size]
    received_crc = received[-crc_size:]

    # Porównujemy odebrane CRC z CRC obliczonym ponownie
    if received_crc != _calc_crc(content, crc_type):
        counters["detected_crc"] += 1
    else:
        # Jeśli CRC się zgadza, sprawdzamy pozostałe elementy ramki
        try:
            read_frame(received, crc_type)
            counters["undetected_errors"] += 1
        except ValueError:
            counters["detected_other"] += 1


def calculate_result(crc_type, data_size, error_probability,
                     number_of_tests, counters):
    correct = counters["correct_frames"]
    detected_crc = counters["detected_crc"]
    detected_other = counters["detected_other"]
    undetected = counters["undetected_errors"]

    damaged_frames = number_of_tests - correct
    detected_total = detected_crc + detected_other

    # Błędy niewykryte przez samo CRC
    # Obejmują również błędy wykryte później przez inne kontrole ramki
    crc_undetected = detected_other + undetected

    # Skuteczność samego CRC wśród uszkodzonych ramek
    if damaged_frames > 0:
        crc_detection_rate = detected_crc / damaged_frames * 100
        detection_rate = detected_total / damaged_frames * 100
        crc_miss_rate = crc_undetected / damaged_frames * 100
    else:
        # Brak uszkodzonych ramek oznacza brak podstaw do obliczenia skuteczności
        crc_detection_rate = float("nan")
        detection_rate = float("nan")
        crc_miss_rate = float("nan")

    return {
        "crc_type": crc_type,
        "data_size": data_size,
        "error_probability": error_probability,
        "number_of_tests": number_of_tests,
        "correct_frames": correct,
        "detected_crc": detected_crc,
        "detected_other": detected_other,
        "undetected_errors": undetected,
        "damaged_frames": damaged_frames,
        "detection_rate": detection_rate,
        "crc_detection_rate": crc_detection_rate,
        "crc_miss_rate": crc_miss_rate,
        "crc_undetected": crc_undetected,
        "damaged_rate": damaged_frames / number_of_tests * 100
    }


def run_crc_batch(crc_type, data_size, error_probability):
    # Jedna konfiguracja eksperymentu CRC
    counters = empty_counters()

    # Tworzymy dane testowe i ramkę z CRC
    data = b"A" * data_size
    frame = create_frame(
        0,
        data,
        is_last=True,
        crc_type=crc_type
    )

    # Powtarzamy transmisję tej samej ramki
    for _ in range(NUMBER_OF_TESTS):
        perform_trial(
            frame,
            crc_type,
            error_probability,
            counters
        )

    return (
        counters["correct_frames"],
        counters["detected_crc"],
        counters["detected_other"],
        counters["undetected_errors"]
    )

def run_small_payload_tests():
    results = []

    print("\n========================================")
    print("TEST NIEPEŁNEJ RAMKI KOŃCOWEJ (MAŁE ŁADUNKI)")
    print("Rozmiary danych:", SMALL_DATA_SIZES)
    print("BER:", SMALL_ERROR_PROBABILITIES)
    print("Liczba prób na konfigurację:", NUMBER_OF_TESTS)
    print("========================================")

    for data_size in SMALL_DATA_SIZES:
        for error_probability in SMALL_ERROR_PROBABILITIES:
            for crc_type in CRC_TYPES:
                correct, detected_crc, detected_other, undetected = run_crc_batch(
                    crc_type,
                    data_size,
                    error_probability
                )

                counters = {
                    "correct_frames": correct,
                    "detected_crc": detected_crc,
                    "detected_other": detected_other,
                    "undetected_errors": undetected
                }

                result = calculate_result(
                    crc_type,
                    data_size,
                    error_probability,
                    NUMBER_OF_TESTS,
                    counters
                )

                # Dodatkowe informacje o narzucie ramki
                crc_size = CRC_CONFIGS[crc_type][0] // 8
                frame_size = len(create_frame(0, b"A" * data_size, is_last=True, crc_type=crc_type))
                result["frame_size"] = frame_size
                result["crc_overhead_frame"] = crc_size / frame_size * 100
                result["crc_overhead_data"] = crc_size / data_size * 100

                results.append(result)

                print(
                    f"Dane: {data_size:3d} B | BER: {error_probability:<6} | "
                    f"{crc_type.upper():5s} | Ramka: {frame_size:3d} B "
                    f"(CRC: {result['crc_overhead_frame']:5.2f}% ramki) | "
                    f"Uszkodzone: {result['damaged_rate']:6.2f}% | "
                    f"Niewykryte CRC: {result['crc_undetected']:3d} | "
                    f"Skuteczność CRC: {result['crc_detection_rate']:.3f}%"
                )

    return results


def run_all_tests():
    results = []

    # Automatycznie sprawdzamy wszystkie kombinacje parametrów
    for crc_type in CRC_TYPES:
        for data_size in DATA_SIZES:
            for error_probability in ERROR_PROBABILITIES:

                correct, detected_crc, detected_other, undetected = run_crc_batch(
                    crc_type,
                    data_size,
                    error_probability
                )

                counters = {
                    "correct_frames": correct,
                    "detected_crc": detected_crc,
                    "detected_other": detected_other,
                    "undetected_errors": undetected
                }

                result = calculate_result(
                    crc_type,
                    data_size,
                    error_probability,
                    NUMBER_OF_TESTS,
                    counters
                )

                results.append(result)

                # Wyświetlamy wyniki aktualnej kombinacji
                print("\n----------------------------------------")
                print("CRC:", crc_type.upper())
                print("Rozmiar danych:", data_size, "B")
                print("BER:", error_probability)
                print("Liczba prób:", NUMBER_OF_TESTS)
                print("Ramki bez zmian:", correct)
                print("Ramki uszkodzone:", result["damaged_frames"])
                print("Błędy wykryte przez CRC:", detected_crc)
                print("Błędy wykryte przez inne kontrole:", detected_other)
                print("Błędy niewykryte przez wszystkie kontrole:", undetected)
                print("Błędy niewykryte przez samo CRC:", result["crc_undetected"])
                print(
                    f"Skuteczność samego CRC: "
                    f"{result['crc_detection_rate']:.3f}%"
                )

    print("\n========================================")
    print("ZAKOŃCZONO PODSTAWOWE TESTY CRC")
    print("Liczba kombinacji:", len(results))
    print("Łączna liczba prób:", len(results) * NUMBER_OF_TESTS)
    print("========================================")

    return results


def run_convergence_tests():
    results = []

    print("\n========================================")
    print("TEST STABILIZACJI WYNIKÓW CRC")
    print("Payload:", CONVERGENCE_DATA_SIZE, "B")
    print("BER:", CONVERGENCE_BER)
    print("Przyrost prób:", TEST_STEP)
    print("Maksymalna liczba prób:", MAX_TESTS)
    print("========================================")

    for crc_type in CRC_TYPES:
        counters = empty_counters()

        # Tworzymy jedną ramkę dla danego CRC
        data = b"A" * CONVERGENCE_DATA_SIZE
        frame = create_frame(
            0, data, is_last=True, crc_type=crc_type
        )

        # Liczba prób rośnie: 1000, 2000, ..., 10000
        # Nie powtarzamy prób od początku
        for number_of_tests in range(
            TEST_STEP, MAX_TESTS + 1, TEST_STEP
        ):
            for _ in range(TEST_STEP):
                perform_trial(
                    frame,
                    crc_type,
                    CONVERGENCE_BER,
                    counters
                )

            results.append(
                calculate_result(
                    crc_type,
                    CONVERGENCE_DATA_SIZE,
                    CONVERGENCE_BER,
                    number_of_tests,
                    counters
                )
            )

            result = results[-1]

            print(
                f"{crc_type.upper()} | "
                f"Próby: {number_of_tests:5d} | "
                f"Uszkodzone: {result['damaged_frames']:5d} | "
                f"Niewykryte przez CRC: {result['crc_undetected']:4d} | "
                f"Skuteczność CRC: "
                f"{result['crc_detection_rate']:.4f}%"
            )

    return results


# Uruchamiamy wszystkie kombinacje po wywołaniu tego pliku
if __name__ == "__main__":
    random.seed(RANDOM_SEED)

    # Uruchamiamy wszystkie kombinacje
    results = run_all_tests()

    # Uruchamiamy test ze zwiększaniem liczby prób
    convergence_results = run_convergence_tests()

    #small_results = run_small_payload_tests()