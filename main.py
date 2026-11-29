from channels.bsc import bsc
from channels.gilbert_elliott import GilbertElliott
from protocols.stop_and_wait import stop_and_wait
from utils.file_transmitter import FileTransmitter

if __name__ == "__main__":
    # Konfiguracja pliku i kanału
    input_file = "zdjecie.jpg"
    chunk_size = 512
    crc_type = "crc16"
    error_probability = 0.0001

    # Wybór kanału:
    channel = lambda x: bsc(x, error_probability)
    # channel = GilbertElliott(p_gb=0.01, p_bg=0.2, p_good=0.0001, p_bad=0.3)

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
        verbose=False,
    )

    # 2. Transmisja bez ARQ (popsute zdjęcie dla porównania)
    stats_raw = transmitter.send_raw(
        filename=input_file,
        channel_fn=channel,
    )

    print("=== NADAWCA ===")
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