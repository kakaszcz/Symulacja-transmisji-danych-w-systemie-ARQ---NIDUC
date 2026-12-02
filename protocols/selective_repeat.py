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
):
    if window_size < 1:
        raise ValueError("window_size musi być >= 1")
    if not frames:
        return [], 0, 0.0

    # wyliczamy czasy fizyczne na podstawie pierwszej ramki i ACK
    t_ack = (len(create_frame(0, frame_type="ACK", crc_type=crc_type)) * 8) / bandwidth
    t_frame = (len(frames[0]) * 8) / bandwidth
    rtt = t_frame + t_ack + 2 * propagation_delay
    actual_timeout = timeout if timeout is not None else rtt * 1.2  # timeout z 20% zapasem ponad RTT

    total_frames = len(frames)
    base = 0                  # najstarsza niepotwierdzona ramka u nadawcy
    next_expected = 0              # najstarsza ramka oczekiwana do oddania w kolejności u odbiorcy
    acked = set()             # numery ramek potwierdzonych w bieżącym oknie nadawczym
    receiver_buffer = {}      # bufor odbiorcy: {nr_ramki: (num, payload, is_last)}
    ordered_output = []       # odebrane ramki ułożone w ścisłej kolejności
    total_transmissions = 0   # łączna liczba wysłanych ramek DATA (pierwsze wysłania + retransmisje)
    elapsed_time = 0.0        # wirtualny stoper symulacji [s]
    no_progress_rounds = 0               # licznik kolejnych rund bez przesunięcia base

    def flush_buffer():
        # przenosi ciągłe ramki z bufora odbiorcy na wyjście w ścisłej kolejności
        nonlocal next_expected
        while next_expected in receiver_buffer:
            ordered_output.append(receiver_buffer.pop(next_expected))
            next_expected += 1

    while base < total_frames:
        window_end = min(base + window_size, total_frames)
        # wysyłamy wyłącznie ramki z okna, które nie mają jeszcze potwierdzenia
        to_send = [i for i in range(base, window_end) if i not in acked]
        t_window = sum((len(frames[i]) * 8) / bandwidth for i in to_send)
        total_transmissions += len(to_send)

        if verbose:
            print(f"\n--- Okno [{base}..{window_end - 1}] | wysyłam: {to_send} ---")

        # jeśli timeout jest krótszy niż RTT, żadne ACK nie zdąży wrócić na czas
        if actual_timeout < rtt:
            elapsed_time += actual_timeout
            no_progress_rounds += 1
        else:
            # STRONA ODBIORCY: buforuje poprawne ramki w oknie i odsyła indywidualne ACK
            acks = []
            for id in to_send:
                try:
                    ftype, num, payload, is_last = read_frame(channel_fn(frames[id]), crc_type)
                    if ftype != "DATA":
                        raise ValueError

                    if next_expected <= id < next_expected + window_size:
                        # nowa ramka w oknie odbiorczym -> zapisujemy w buforze i opróżniamy ciągłe
                        receiver_buffer.setdefault(id, (num, payload, is_last))
                        flush_buffer()
                        acks.append(create_frame(id, frame_type="ACK", crc_type=crc_type))
                    elif id < next_expected:
                        # duplikat ramki już oddanej -> odsyłamy ACK, by nadawca mógł przesunąć okno
                        acks.append(create_frame(id, frame_type="ACK", crc_type=crc_type))
                except ValueError:
                    # błąd CRC lub zła ramka -> brak ACK dla tej ramki
                    pass

            # STRONA NADAWCY: zapisuje potwierdzenia dla pojedynczych ramek
            newly_acked = 0
            for ack in acks:
                try:
                    rtype, ridx, _, _ = read_frame(channel_fn(ack), crc_type)
                    if rtype == "ACK" and base <= ridx < window_end and ridx not in acked:
                        acked.add(ridx)
                        newly_acked += 1
                except ValueError:
                    # uszkodzone ACK w kanale zwrotnym
                    pass

            # przesuwamy początek okna base po ciągłych potwierdzeniach
            prev_base = base
            while base in acked:
                acked.discard(base)
                base += 1

            # rozliczenie czasu: pełny obieg przy sukcesie całej paczki, w przeciwnym razie timeout
            all_sent_acked = bool(to_send) and (newly_acked == len(to_send))
            elapsed_time += (t_window + 2 * propagation_delay + t_ack) if all_sent_acked else max(t_window, actual_timeout)
            no_progress_rounds = 0 if base > prev_base else no_progress_rounds + 1

        if no_progress_rounds >= max_attempts:
            raise RuntimeError(f"Przekroczono limit {max_attempts} prób bez postępu dla ramki nr {base}")

    flush_buffer()
    return ordered_output, total_transmissions, elapsed_time