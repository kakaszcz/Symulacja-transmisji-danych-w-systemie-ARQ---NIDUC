
from coding.frame import read_frame, create_frame


def selective_repeat(
    frames,
    channel_fn,
    window_size=4,            # rozmiar okna N (maks. liczba ramek w locie i buforze)
    crc_type="crc16",
    bandwidth=1_000_000,      # przepustowość łącza [bit/s], domyślnie 1 Mb/s
    propagation_delay=0.005,  # czas lotu sygnału w jedną stronę [s], domyślnie 5 ms
    timeout=None,             # None = automatyczny (1.2 * RTT), można też podać własny [s]
    max_attempts=1000,        # bezpiecznik: maks. liczba kolejnych rund bez przesunięcia okna
    verbose=False,
    stats=None,               # opcjonalny licznik transmisji ramek DATA
    wire_size_factor=1,       # NOWE: 1 = bez Hamminga, 2 = Hamming SECDED (8,4)
):
    if window_size < 1:
        raise ValueError("window_size musi być >= 1")

    if bandwidth <= 0:
        raise ValueError("bandwidth musi być większe od zera")

    if wire_size_factor < 1:
        raise ValueError("wire_size_factor musi być >= 1")

    if not frames:
        return [], 0, 0.0

    # Wyliczamy czasy fizyczne na podstawie pierwszej ramki i ACK
    # NOWE: uwzględniamy zwiększony rozmiar po kodowaniu Hamminga
    t_ack = (
        len(create_frame(0, frame_type="ACK", crc_type=crc_type))
        * 8 * wire_size_factor / bandwidth
    )

    t_frame = (
        len(frames[0]) * 8 * wire_size_factor / bandwidth
    )

    rtt = t_frame + t_ack + 2 * propagation_delay

    actual_timeout = (
        timeout if timeout is not None else rtt * 1.2
    )

    total_frames = len(frames)
    base = 0                  # najstarsza niepotwierdzona ramka u nadawcy
    next_expected = 0         # najstarsza ramka oczekiwana do oddania w kolejności u odbiorcy
    acked = set()             # numery ramek potwierdzonych w bieżącym oknie nadawczym
    receiver_buffer = {}      # bufor odbiorcy: {nr_ramki: (num, payload, is_last)}
    ordered_output = []       # odebrane ramki ułożone w ścisłej kolejności
    total_transmissions = 0   # łączna liczba wysłanych ramek DATA (pierwsze wysłania + retransmisje)
    elapsed_time = 0.0        # wirtualny stoper symulacji [s]
    no_progress_rounds = 0    # licznik kolejnych rund bez przesunięcia base

    def flush_buffer():
        # Przenosi ciągłe ramki z bufora odbiorcy na wyjście
        # w ścisłej kolejności
        nonlocal next_expected

        while next_expected in receiver_buffer:
            ordered_output.append(
                receiver_buffer.pop(next_expected)
            )
            next_expected += 1

    while base < total_frames:
        window_end = min(base + window_size, total_frames)

        # Wysyłamy wyłącznie ramki z okna,
        # które nie mają jeszcze potwierdzenia
        to_send = [
            i for i in range(base, window_end)
            if i not in acked
        ]

        # NOWE: uwzględniamy narzut Hamminga dla całego okna
        t_window = sum(
            len(frames[i]) * 8 * wire_size_factor / bandwidth
            for i in to_send
        )

        total_transmissions += len(to_send)

        # Rejestrujemy każde wysłanie ramki DATA
        # Ramki, które zostały już potwierdzone,
        # nie są wysyłane ponownie
        if stats is not None:
            for i in to_send:
                frame_number = int.from_bytes(
                    frames[i][:2], "big"
                )
                stats.record_data_send(frame_number)

        if verbose:
            print(
                f"\n--- Okno [{base}..{window_end - 1}] "
                f"| wysyłam: {to_send} ---"
            )

        # Jeśli timeout jest krótszy niż RTT,
        # żadne ACK nie zdąży wrócić na czas
        if actual_timeout < rtt:
            elapsed_time += actual_timeout
            no_progress_rounds += 1

        else:
            # STRONA ODBIORCY: buforuje poprawne ramki
            # w oknie i odsyła indywidualne ACK
            acks = []

            for i in to_send:
                try:
                    ftype, num, payload, is_last = read_frame(
                        channel_fn(frames[i]),
                        crc_type
                    )

                    if ftype != "DATA":
                        raise ValueError

                    if next_expected <= i < next_expected + window_size:
                        # Nowa ramka w oknie odbiorczym
                        receiver_buffer.setdefault(
                            i,
                            (num, payload, is_last)
                        )

                        flush_buffer()

                        acks.append(
                            create_frame(
                                i,
                                frame_type="ACK",
                                crc_type=crc_type
                            )
                        )

                    elif i < next_expected:
                        # Duplikat ramki już oddanej
                        # Odsyłamy ACK, żeby nadawca mógł
                        # przesunąć okno
                        acks.append(
                            create_frame(
                                i,
                                frame_type="ACK",
                                crc_type=crc_type
                            )
                        )

                except ValueError:
                    # Błąd CRC lub zła ramka
                    # Brak ACK dla tej ramki
                    pass

            # STRONA NADAWCY: zapisuje potwierdzenia
            # dla pojedynczych ramek
            newly_acked = 0

            for ack in acks:
                try:
                    rtype, ridx, _, _ = read_frame(
                        channel_fn(ack),
                        crc_type
                    )

                    if (
                        rtype == "ACK"
                        and base <= ridx < window_end
                        and ridx not in acked
                    ):
                        acked.add(ridx)
                        newly_acked += 1

                except ValueError:
                    # Uszkodzone ACK w kanale zwrotnym
                    pass

            # Przesuwamy początek okna base
            # po ciągłych potwierdzeniach
            prev_base = base

            while base in acked:
                acked.discard(base)
                base += 1

            # Rozliczenie czasu: pełny obieg przy sukcesie
            # całej paczki, w przeciwnym razie timeout
            all_sent_acked = (
                bool(to_send)
                and newly_acked == len(to_send)
            )

            elapsed_time += (
                (t_window + 2 * propagation_delay + t_ack)
                if all_sent_acked
                else max(t_window, actual_timeout)
            )

            no_progress_rounds = (
                0 if base > prev_base
                else no_progress_rounds + 1
            )

        if no_progress_rounds >= max_attempts:
            raise RuntimeError(
                f"Przekroczono limit {max_attempts} prób bez postępu "
                f"dla ramki nr {base}"
            )

    flush_buffer()

    return ordered_output, total_transmissions, elapsed_time
