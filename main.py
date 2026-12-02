
import json

from channels.bsc import bsc
from channels.gilbert_elliott import GilbertElliott
from channels.hamming_channel import with_hamming
from protocols.stop_and_wait import stop_and_wait
from utils.file_transmitter import FileTransmitter

if __name__ == "__main__":
    # Konfiguracja pliku i kanału
    with open("config.json", "r", encoding="utf-8") as file:
        config = json.load(file)

    input_file = config["input_file"]
    chunk_size = config["chunk_size"]
    crc_type = config["crc_type"]
    error_probability = config["error_probability"]

    # Włączanie i wyłączanie kodu Hamminga
    use_hamming = config["use_hamming"]

    # Parametry transmisji
    bandwidth = config["bandwidth"]
    propagation_delay = config["propagation_delay"]
    timeout = config["timeout"]
    max_attempts = config["max_attempts"]
    verbose = config["verbose"]

    # Wybór kanału:
    raw_channel = lambda x: bsc(x, error_probability)
    # raw_channel = GilbertElliott(p_gb=0.01, p_bg=0.2, p_good=0.0001, p_bad=0.3)

    # Dodanie kodowania Hamminga do kanału
    channel = with_hamming(raw_channel) if use_hamming else raw_channel

    transmitter = FileTransmitter(
        input_dir="data/input",
        output_dir="data/output",
        chunk_size=chunk_size,
        crc_type=crc_type,
    )

    # 1. Transmisja z ARQ (odtworzone zdjęcie)
    stats_arq = transmitter.send(
        filename=input_file,
        protocol_fn=stop_and_wait,
        channel_fn=channel,
        verbose=verbose,
        protocol_kwargs={
    "bandwidth": bandwidth,
    "propagation_delay": propagation_delay,
    "timeout": timeout,
    "max_attempts": max_attempts,
    "wire_size_factor": 2 if use_hamming else 1,
},
    )

    # 2. Transmisja bez ARQ (popsute zdjęcie dla porównania)
    stats_raw = transmitter.send_raw(
        filename=input_file,
        channel_fn=raw_channel,
    )

    print("=== KONFIGURACJA ===")
    print("Hamming SECDED (8,4):", use_hamming)
    print("CRC:", crc_type)
    print("Prawdopodobieństwo błędu:", error_probability)
    print("Przepustowość łącza:", bandwidth, "bit/s")
    print("Opóźnienie propagacji:", propagation_delay, "s")
    print("Timeout:", timeout)
    print("Maksymalna liczba prób:", max_attempts)

    print("\n=== NADAWCA ===")
    print(f"Plik wejściowy: {stats_arq['input_file']} ({stats_arq['size_bytes']} bajtów)")
    print(f"Podzielono na {stats_arq['frames_count']} ramek (po max {chunk_size} B)")

    print("\n=== ODBIORCA (Z ARQ: Stop-and-Wait) ===")
    print(f"Zapisano plik: {stats_arq['output_file']}")
    print("Łączna liczba prób:", stats_arq["total_attempts"])
    print("Liczba retransmisji:", stats_arq["retransmissions"])
    print(f"Łączny czas transmisji: {stats_arq['total_time_ms']:.2f} ms")
    print("Czy pliki są identyczne (bit w bit)?", stats_arq["identical"])

    print("\n=== ODBIORCA (BEZ ARQ - SUROWY KANAŁ) ===")
    print(f"Zapisano plik: {stats_raw['output_file']}")
    print(f"Uszkodzonych ramek: {stats_raw['damaged_frames']} / {stats_raw['frames_count']}")
    print("Czy pliki są identyczne (bit w bit)?", stats_raw["identical"])
