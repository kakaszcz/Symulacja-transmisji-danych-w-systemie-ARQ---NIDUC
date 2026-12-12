
import inspect
from pathlib import Path

from coding.frame import create_data_frame, read_frame
from utils.packetizer import file_to_frames, frames_to_file
from utils.transmission_stats import TransmissionStats

CRC_SIZES = {"crc8": 1, "crc16": 2, "crc32": 4}


class FileTransmitter:
    # Zarządza wczytaniem pliku, podziałem na ramki, transmisją oraz odtworzeniem pliku.

    def __init__(
        self,
        input_dir: str | Path = "data/input",
        output_dir: str | Path = "data/output",
        chunk_size: int = 1024,
        crc_type: str = "crc16",
    ):
        self.input_dir = Path(input_dir)
        self.output_dir = Path(output_dir)
        self.chunk_size = chunk_size
        self.crc_type = crc_type

        self.input_dir.mkdir(parents=True, exist_ok=True)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def send(
        self,
        filename: str,
        protocol_fn,
        channel_fn,
        verbose: bool = False,
        protocol_kwargs: dict | None = None,
    ) -> dict:
        # Przesyła wskazany plik z input_dir i zapisuje wynik w output_dir.
        input_path = self.input_dir / filename
        output_path = self.output_dir / f"received_{input_path.name}"

        if not input_path.is_file():
            available = [
                f.name for f in self.input_dir.iterdir()
                if f.is_file()
            ]
            raise FileNotFoundError(
                f"Nie znaleziono '{input_path}'. "
                f"Dostępne pliki w {self.input_dir}: {available}"
            )

        # 1. Cięcie pliku na ramki
        frames_to_send = file_to_frames(
            input_path,
            chunk_size=self.chunk_size,
            crc_type=self.crc_type
        )

        # 2. Transmisja przez wskazany protokół ARQ i kanał
        received_frames = []
        total_attempts = 0
        total_time = 0.0

        # NOWE: osobny licznik dla każdej transmisji całego pliku
        stats = TransmissionStats()

        protocol_kwargs = dict(protocol_kwargs or {})
        protocol_kwargs["stats"] = stats

        if protocol_fn.__name__ == "stop_and_wait":

            for frame in frames_to_send:
                number, payload, is_last, attempts, elapsed_time = protocol_fn(
                    frame,
                    channel_fn=channel_fn,
                    crc_type=self.crc_type,
                    verbose=verbose,
                    **protocol_kwargs
                )

                received_frames.append(
                    create_data_frame(
                        number,
                        payload,
                        is_last=is_last,
                        crc_type=self.crc_type
                    )
                )

                total_attempts += attempts
                total_time += elapsed_time

        else:
            # Protokoły okienkowe otrzymują wszystkie ramki jednocześnie.
            available_kwargs = {
                "channel_fn": channel_fn,
                "crc_type": self.crc_type,
                "verbose": verbose,
                **protocol_kwargs
            }

            # Przekazujemy tylko argumenty obsługiwane przez dany protokół.
            parameters = inspect.signature(protocol_fn).parameters

            accepted_kwargs = {
                key: value
                for key, value in available_kwargs.items()
                if key in parameters
            }

            received_data, total_attempts, total_time = protocol_fn(
                frames_to_send,
                **accepted_kwargs
            )

            if isinstance(received_data, bytes):
                payloads = [
                    received_data[i:i + self.chunk_size]
                    for i in range(
                        0,
                        len(received_data),
                        self.chunk_size
                    )
                ]

            elif all(isinstance(item, bytes) for item in received_data):
                payloads = received_data

            elif all(
                isinstance(item, tuple) and len(item) >= 2
                for item in received_data
            ):
                ordered = sorted(
                    received_data,
                    key=lambda item: item[0]
                )
                payloads = [item[1] for item in ordered]

            else:
                raise ValueError(
                    "Nieobsługiwany format danych "
                    "zwracanych przez protokół"
                )

            if len(payloads) != len(frames_to_send):
                raise ValueError(
                    "Nie odebrano wszystkich fragmentów pliku"
                )

            for number, payload in enumerate(payloads):
                received_frames.append(
                    create_data_frame(
                        number,
                        payload,
                        is_last=(number == len(payloads) - 1),
                        crc_type=self.crc_type
                    )
                )

        # 3. Odtworzenie pliku i weryfikacja integralności
        reconstructed_data = frames_to_file(
            received_frames,
            output_path,
            crc_type=self.crc_type
        )

        original_data = input_path.read_bytes()

        # NOWE: pobieramy szczegółowe statystyki retransmisji
        stats_summary = stats.summary()

        return {
            "input_file": str(input_path),
            "output_file": str(output_path),
            "size_bytes": len(original_data),
            "frames_count": len(frames_to_send),
            "total_attempts": total_attempts,
            "retransmissions": total_attempts - len(frames_to_send),

            # NOWE: liczba ramek, które wymagały ponowienia
            "frames_retransmitted": stats_summary[
                "frames_retransmitted"
            ],

            # NOWE: ile ramek ponowiono 0, 1, 2, 3... razy
            "retransmission_histogram": stats_summary[
                "retransmission_histogram"
            ],

            # NOWE: liczba wysłań każdej konkretnej ramki
            "frame_send_counts": dict(stats.data_sends),

            "total_time_ms": total_time * 1000,
            "identical": original_data == reconstructed_data,
        }

    def send_raw(self, filename: str, channel_fn) -> dict:
        # Przesyła wskazany plik przez kanał bez retransmisji ARQ
        # i zapisuje jako corrupted_<plik>.
        input_path = self.input_dir / filename
        output_path = self.output_dir / f"corrupted_{input_path.name}"

        if not input_path.is_file():
            available = [
                f.name for f in self.input_dir.iterdir()
                if f.is_file()
            ]
            raise FileNotFoundError(
                f"Nie znaleziono '{input_path}'. "
                f"Dostępne pliki w {self.input_dir}: {available}"
            )

        # 1. Cięcie pliku na ramki
        frames_to_send = file_to_frames(
            input_path,
            chunk_size=self.chunk_size,
            crc_type=self.crc_type
        )

        # 2. Transmisja przez kanał bez retransmisji ARQ
        crc_len = CRC_SIZES[self.crc_type]
        raw_payloads = []
        damaged_count = 0

        for frame in frames_to_send:
            noisy_frame = channel_fn(frame)

            try:
                read_frame(
                    noisy_frame,
                    crc_type=self.crc_type
                )
            except ValueError:
                damaged_count += 1

            raw_payloads.append(noisy_frame[5:-crc_len])

        # 3. Zapisanie surowego pliku i weryfikacja integralności
        reconstructed_data = b"".join(raw_payloads)
        output_path.write_bytes(reconstructed_data)

        original_data = input_path.read_bytes()

        return {
            "output_file": str(output_path),
            "frames_count": len(frames_to_send),
            "damaged_frames": damaged_count,
            "identical": original_data == reconstructed_data,
        }
