
import random
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from channels.bsc import bsc
from channels.gilbert_elliott import GilbertElliott
from channels.hamming_channel import with_hamming

from protocols.stop_and_wait import stop_and_wait
from protocols.go_back_n import go_back_n
from protocols.selective_repeat import selective_repeat

from utils.file_transmitter import FileTransmitter


# Parametry eksperymentu
PROTOCOLS = [
    stop_and_wait,
    go_back_n,
    selective_repeat
]

BER_VALUES = [0.0, 0.0001, 0.001]
HAMMING_OPTIONS = [False, True]

NUMBER_OF_RUNS = 10
FILE_SIZE = 8192
CHUNK_SIZE = 128
WINDOW_SIZE = 4

RANDOM_SEED = 12345


# Parametry kanału Gilberta-Elliotta
# GOOD - stan z małym prawdopodobieństwem błędu
# BAD  - stan z dużym prawdopodobieństwem błędu
#
# Parametry dobrano tak, aby średni BER był
# zbliżony do 0.001 (jak w jednym z testów BSC).
GE_PARAMETERS = {
    "p_gb": 0.00045,
    "p_bg": 0.05,
    "p_good": 0.0001,
    "p_bad": 0.1
}


def expected_ge_ber():
    # Przybliżony średni BER kanału w stanie stacjonarnym
    # Nie jest to dokładny BER pojedynczej transmisji
    p_gb = GE_PARAMETERS["p_gb"]
    p_bg = GE_PARAMETERS["p_bg"]

    probability_bad = p_gb / (p_gb + p_bg)
    probability_good = 1 - probability_bad

    return (
        probability_good * GE_PARAMETERS["p_good"]
        + probability_bad * GE_PARAMETERS["p_bad"]
    )


def format_histogram(histogram):
    # Grupujemy ramki według liczby retransmisji
    # To zestawienie służy wyłącznie do wyświetlania
    # Dokładny histogram zachowujemy w wynikach
    groups = {
        "0": histogram.get(0, 0),
        "1": histogram.get(1, 0),
        "2": histogram.get(2, 0),
        "3": histogram.get(3, 0),
        "4": histogram.get(4, 0),
        "5+": sum(
            count
            for retries, count in histogram.items()
            if retries >= 5
        )
    }

    return " | ".join(
        f"{retries}: {count}"
        for retries, count in groups.items()
    )


def create_test_file(input_dir):
    # Tworzymy plik testowy o wybranym rozmiarze
    # Nie nadpisujemy zdjęć znajdujących się w projekcie
    test_data = (
        bytes(range(256)) * (FILE_SIZE // 256 + 1)
    )[:FILE_SIZE]

    (input_dir / "test.bin").write_bytes(test_data)


def protocol_parameters(protocol, use_hamming):
    # Hamming SECDED (8,4) podwaja liczbę przesyłanych bitów
    wire_size_factor = 2 if use_hamming else 1

    # Stop-and-Wait nie używa okna przesuwnego
    if protocol == stop_and_wait:
        return {
            "wire_size_factor": wire_size_factor
        }

    # Go-Back-N i Selective Repeat używają okna
    # i również muszą uwzględniać narzut Hamminga
    return {
        "window_size": WINDOW_SIZE,
        "wire_size_factor": wire_size_factor
    }


def check_transmission(result, protocol):
    # Sprawdzamy poprawność odtworzenia pliku
    assert result["identical"], (
        f"Błąd odtworzenia pliku: {protocol.__name__}"
    )

    # Sprawdzamy spójność liczników retransmisji
    assert result["total_attempts"] == sum(
        result["frame_send_counts"].values()
    )

    assert result["retransmissions"] == (
        result["total_attempts"]
        - result["frames_count"]
    )

    assert sum(
        result["retransmission_histogram"].values()
    ) == result["frames_count"]


def run_configuration(
    transmitter,
    protocol,
    use_hamming,
    channel_name,
    ber,
    channel_factory
):
    # Wspólne zbieranie wyników dla kanałów BSC i GE
    total_retransmissions = 0
    total_retransmitted_frames = 0

    # Łączny symulowany czas wszystkich transmisji pliku
    total_time_ms = 0.0
    total_payload_bits = 0

    all_histograms = Counter()
    frames_per_run = 0

    # Każde powtórzenie przesyła cały plik od początku
    for run_number in range(NUMBER_OF_RUNS):

        # Powtarzalne, ale różne losowania dla kolejnych uruchomień
        random.seed(RANDOM_SEED + run_number)

        # Osobny kanał dla każdej transmisji
        # Jest to szczególnie ważne dla Gilberta-Elliotta,
        # ponieważ zapamiętuje swój stan GOOD/BAD.
        raw_channel = channel_factory()

        # Opcjonalna korekcja Hamminga
        channel_fn = (
            with_hamming(raw_channel)
            if use_hamming
            else raw_channel
        )

        kwargs = protocol_parameters(
            protocol,
            use_hamming
        )

        result = transmitter.send(
            filename="test.bin",
            protocol_fn=protocol,
            channel_fn=channel_fn,
            protocol_kwargs=kwargs
        )

        check_transmission(result, protocol)

        # Zbieramy czas transmisji i liczbę
        # poprawnie dostarczonych bitów użytkownika
        total_time_ms += result["total_time_ms"]
        total_payload_bits += result["size_bytes"] * 8

        frames_per_run = result["frames_count"]

        total_retransmissions += result["retransmissions"]

        total_retransmitted_frames += (
            result["frames_retransmitted"]
        )

        all_histograms.update(
            result["retransmission_histogram"]
        )

    total_unique_frames = frames_per_run * NUMBER_OF_RUNS

    average_retransmissions = (
        total_retransmissions / NUMBER_OF_RUNS
    )

    retransmitted_percent = (
        total_retransmitted_frames
        / total_unique_frames * 100
    )

    # Średni symulowany czas przesłania jednego pliku
    average_time_ms = total_time_ms / NUMBER_OF_RUNS

    # Przepustowość użyteczna w Mb/s
    # Liczymy wyłącznie poprawnie dostarczone dane użytkownika,
    # bez nagłówków, CRC, ACK, Hamminga i retransmisji.
    total_time_seconds = total_time_ms / 1000

    throughput_mbps = (
        total_payload_bits / total_time_seconds / 1_000_000
        if total_time_seconds > 0 else 0.0
    )

    # Zapisujemy wyniki eksperymentu
    experiment_result = {
        "protocol": protocol.__name__,
        "channel": channel_name,
        "ber": ber,
        "hamming": use_hamming,
        "runs": NUMBER_OF_RUNS,
        "frames_per_run": frames_per_run,
        "total_retransmissions": total_retransmissions,
        "average_retransmissions": average_retransmissions,
        "retransmitted_percent": retransmitted_percent,
        "histogram": dict(sorted(all_histograms.items())),
        "average_time_ms": average_time_ms,
        "throughput_mbps": throughput_mbps,
    }

    # Czytelne podsumowanie konfiguracji
    print("\n----------------------------------------")
    print("Protokół:", protocol.__name__)
    print("Kanał:", channel_name)

    if channel_name == "BSC":
        print("BER:", ber)
    else:
        print(f"Szacowany średni BER: {ber:.6f}")

    print("Hamming:", use_hamming)
    print("Liczba transmisji:", NUMBER_OF_RUNS)
    print("Ramki na transmisję:", frames_per_run)

    print(
        "Średnie retransmisje na plik:",
        f"{average_retransmissions:.2f}"
    )

    print(
        "Ramki wymagające retransmisji:",
        f"{retransmitted_percent:.2f}%"
    )

    print(
        "Rozkład retransmisji:",
        format_histogram(all_histograms)
    )

    # NOWE: wyświetlamy wyniki czasowe
    # osobno dla każdej konfiguracji
    print(
        "Średni czas transmisji pliku:",
        f"{average_time_ms:.3f} ms"
    )

    print(
        "Przepustowość użyteczna:",
        f"{throughput_mbps:.4f} Mb/s"
    )

    return experiment_result


def run_arq_tests():
    # Dotychczasowe testy BSC
    # Funkcja zwraca WYŁĄCZNIE wyniki BSC,
    # dzięki czemu obecne wykresy nadal działają.
    results = []

    with TemporaryDirectory() as temp_dir:
        root = Path(temp_dir)
        input_dir = root / "input"
        output_dir = root / "output"

        input_dir.mkdir()
        create_test_file(input_dir)

        transmitter = FileTransmitter(
            input_dir=input_dir,
            output_dir=output_dir,
            chunk_size=CHUNK_SIZE,
            crc_type="crc16"
        )

        # Testujemy różne warunki kanału BSC
        for ber in BER_VALUES:
            for use_hamming in HAMMING_OPTIONS:
                for protocol in PROTOCOLS:

                    # Funkcja tworząca kanał BSC
                    def channel_factory(ber=ber):
                        def raw_channel(data):
                            return bsc(data, ber)

                        return raw_channel

                    result = run_configuration(
                        transmitter=transmitter,
                        protocol=protocol,
                        use_hamming=use_hamming,
                        channel_name="BSC",
                        ber=ber,
                        channel_factory=channel_factory
                    )

                    results.append(result)

    print("\n========================================")
    print("ZAKOŃCZONO TESTY ARQ - BSC")
    print("Liczba konfiguracji:", len(results))
    print(
        "Łączna liczba transmisji pliku:",
        len(results) * NUMBER_OF_RUNS
    )
    print("========================================")

    return results


def run_gilbert_elliott_tests():
    # Testy protokołów ARQ dla kanału Gilberta-Elliotta
    results = []

    print("\n========================================")
    print("TESTY ARQ - GILBERT-ELLIOTT")
    print("========================================")

    print("Parametry kanału:")
    for name, value in GE_PARAMETERS.items():
        print(f"{name}: {value}")

    average_ber = expected_ge_ber()

    print(f"Szacowany średni BER: {average_ber:.6f}")
    print("Porównywalny BSC: BER = 0.001")

    with TemporaryDirectory() as temp_dir:
        root = Path(temp_dir)
        input_dir = root / "input"
        output_dir = root / "output"

        input_dir.mkdir()
        create_test_file(input_dir)

        transmitter = FileTransmitter(
            input_dir=input_dir,
            output_dir=output_dir,
            chunk_size=CHUNK_SIZE,
            crc_type="crc16"
        )

        for use_hamming in HAMMING_OPTIONS:
            for protocol in PROTOCOLS:

                # Tworzymy nową instancję GE dla każdej
                # transmisji, aby nie przenosić stanu
                # GOOD/BAD z poprzedniego eksperymentu.
                def channel_factory():
                    return GilbertElliott(**GE_PARAMETERS)

                result = run_configuration(
                    transmitter=transmitter,
                    protocol=protocol,
                    use_hamming=use_hamming,
                    channel_name="Gilbert-Elliott",
                    ber=average_ber,
                    channel_factory=channel_factory
                )

                # Zapisujemy także parametry modelu,
                # żeby wyniki można było odtworzyć
                result["ge_parameters"] = dict(GE_PARAMETERS)

                results.append(result)

    print("\n========================================")
    print("ZAKOŃCZONO TESTY ARQ - GILBERT-ELLIOTT")
    print("Liczba konfiguracji:", len(results))
    print(
        "Łączna liczba transmisji pliku:",
        len(results) * NUMBER_OF_RUNS
    )
    print("========================================")

    return results


if __name__ == "__main__":
    # Dotychczasowe testy BSC
    results_bsc = run_arq_tests()

    # Testy Gilberta-Elliotta
    results_ge = run_gilbert_elliott_tests()
