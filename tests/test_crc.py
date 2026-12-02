
from coding.frame import create_frame, read_frame, _calc_crc, CRC_CONFIGS
from channels.bsc import bsc

# Parametry testów
CRC_TYPES = ["crc8", "crc16"]
DATA_SIZES = [128, 512, 1024]
ERROR_PROBABILITIES = [0.0001, 0.001, 0.01, 0.05]
NUMBER_OF_TESTS = 1000


def test_crc(crc_type, data_size, error_probability):
    correct_frames = 0
    detected_crc = 0
    detected_other = 0
    undetected_errors = 0

    # Tworzymy dane testowe i ramkę z CRC
    data = b"A" * data_size
    frame = create_frame(0, data, is_last=True, crc_type=crc_type)
    crc_size = CRC_CONFIGS[crc_type][0] // 8

    # Powtarzamy transmisję tej samej ramki 1000 razy
    for _ in range(NUMBER_OF_TESTS):
        received = bsc(frame, error_probability)

        # Sprawdzamy, czy ramka zmieniła się podczas transmisji
        if received == frame:
            correct_frames += 1
            continue

        # Oddzielamy odebrane CRC od pozostałej zawartości ramki
        content = received[:-crc_size]
        received_crc = received[-crc_size:]

        # Porównujemy odebrane CRC z CRC obliczonym ponownie
        if received_crc != _calc_crc(content, crc_type):
            detected_crc += 1
        else:
            # Jeśli CRC się zgadza, sprawdzamy pozostałe elementy ramki
            try:
                read_frame(received, crc_type)
                undetected_errors += 1
            except ValueError:
                detected_other += 1

    return correct_frames, detected_crc, detected_other, undetected_errors


def run_all_tests():
    results = []

    # Automatycznie sprawdzamy wszystkie kombinacje parametrów
    for crc_type in CRC_TYPES:
        for data_size in DATA_SIZES:
            for error_probability in ERROR_PROBABILITIES:

                correct, detected_crc, detected_other, undetected = test_crc(
                    crc_type,
                    data_size,
                    error_probability
                )

                damaged_frames = NUMBER_OF_TESTS - correct
                detected_total = detected_crc + detected_other

                # Skuteczność wykrywania błędów wśród uszkodzonych ramek
                if damaged_frames > 0:
                    detection_rate = detected_total / damaged_frames * 100
                else:
                    detection_rate = 0.0

                # Zapisujemy wyniki do późniejszego wykorzystania
                result = {
                    "crc_type": crc_type,
                    "data_size": data_size,
                    "error_probability": error_probability,
                    "correct_frames": correct,
                    "detected_crc": detected_crc,
                    "detected_other": detected_other,
                    "undetected_errors": undetected,
                    "damaged_frames": damaged_frames,
                    "detection_rate": detection_rate
                }

                results.append(result)

                # Wyświetlamy wyniki aktualnej kombinacji
                print("\n----------------------------------------")
                print("CRC:", crc_type)
                print("Rozmiar danych:", data_size, "B")
                print("Prawdopodobieństwo błędu:", error_probability)
                print("Liczba prób:", NUMBER_OF_TESTS)
                print("Ramki bez zmian:", correct)
                print("Błędy wykryte przez CRC:", detected_crc)
                print("Błędy wykryte przez inne kontrole:", detected_other)
                print("Błędy niewykryte:", undetected)
                print(f"Skuteczność wykrywania: {detection_rate:.2f}%")

    print("\n========================================")
    print("ZAKOŃCZONO WSZYSTKIE TESTY CRC")
    print("Liczba kombinacji:", len(results))
    print("Łączna liczba prób:", len(results) * NUMBER_OF_TESTS)
    print("========================================")

    return results


# Uruchamiamy wszystkie kombinacje po wywołaniu tego pliku
if __name__ == "__main__":
    results = run_all_tests()
