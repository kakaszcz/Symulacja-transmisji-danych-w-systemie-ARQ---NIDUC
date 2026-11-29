from pathlib import Path
from coding.frame import create_data_frame, read_frame


def file_to_frames(file_path: str | Path, chunk_size: int = 1024, crc_type: str = "crc16") -> list[bytes]:
    #Wczytuje plik z dysku i dzieli go na gotowe ramki DATA.
    if not (1 <= chunk_size <= 65535):
        raise ValueError("chunk_size musi być z zakresu 1–65535 bajtów")

    raw_data = Path(file_path).read_bytes()
    # max(..., 1) sprawia, że pusty plik (0 B) wygeneruje 1 pustą ramkę z is_last=True
    total_frames = (max(len(raw_data), 1) + chunk_size - 1) // chunk_size

    if total_frames > 65536:
        raise ValueError(f"Za dużo ramek ({total_frames} > 65536). Zwiększ chunk_size.")

    return [
        create_data_frame(
            seq_num,
            raw_data[seq_num * chunk_size : (seq_num + 1) * chunk_size],
            is_last=(seq_num == total_frames - 1),
            crc_type=crc_type,
        )
        for seq_num in range(total_frames)
    ]


def frames_to_file(frames: list[bytes], output_path: str | Path, crc_type: str = "crc16") -> bytes:
    #Składa odebrane ramki DATA w kolejności numerów i zapisuje plik na dysk.
    if not frames:
        raise ValueError("Brak ramek do złożenia pliku")

    packets = {}
    for raw_frame in frames:
        frame_type, seq_num, payload, is_last = read_frame(raw_frame, crc_type=crc_type)
        if frame_type != "DATA":
            raise ValueError(f"Oczekiwano ramki DATA, otrzymano: {frame_type}")
        packets[seq_num] = (payload, is_last)

    count = len(packets)
    if set(packets.keys()) != set(range(count)):
        raise ValueError("Niekompletny zestaw ramek (brakuje części numerów)")

    if not packets[count - 1][1]:
        raise ValueError("Brak ramki końcowej (IS_LAST)")

    reconstructed = b"".join(packets[i][0] for i in range(count))
    Path(output_path).write_bytes(reconstructed)
    return reconstructed