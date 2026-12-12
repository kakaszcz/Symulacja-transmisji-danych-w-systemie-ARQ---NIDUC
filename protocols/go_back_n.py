
from coding.frame import read_frame, create_frame


def go_back_n(
    frames,
    channel_fn,
    window_size=4,            # rozmiar okna przesuwnego N (ile ramek wysyłamy naraz bez czekania na ACK)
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

    # wyliczamy czasy fizyczne na podstawie pierwszej ramki i ACK
    # NOWE: uwzględniamy zwiększony rozmiar po kodowaniu Hamminga
    t_ack = (
        len(create_frame(0, frame_type="ACK", crc_type=crc_type))
        * 8 * wire_size_factor / bandwidth
    )

    t_frame = (
        len(frames[0]) * 8 * wire_size_factor / bandwidth
    )

    rtt = t_frame + t_ack + 2 * propagation_delay
    actual_timeout = timeout if timeout is not None else rtt * 1.2  # timeout z 20% zapasem ponad RTT

    total_frames = len(frames)
    base = 0                  # indeks najstarszej niepotwierdzonej ramki u nadawcy
    expected_number = 0       # numer kolejnej ramki, której oczekuje odbiorca
    received_data = []        # lista krotek (number, payload, is_last) zebranych w kolejności
    total_transmissions = 0   # łączna liczba wysłanych ramek DATA (pierwsze wysłania + retransmisje)
    elapsed_time = 0.0        # wirtualny stoper symulacji [s]
    stalled = 0               # licznik kolejnych rund bez przesunięcia okna

    while base < total_frames:
        window = frames[base : min(base + window_size, total_frames)]

        # NOWE: uwzględniamy narzut Hamminga dla całego okna
        t_window = sum(
            len(f) * 8 * wire_size_factor / bandwidth
            for f in window
        )

        total_transmissions += len(window)

        # Zapisujemy każde wysłanie ramki DATA
        # W Go-Back-N mogą być ponawiane również ramki,
        # które wcześniej dotarły poprawnie lub zostały odrzucone
        # z powodu błędu wcześniejszej ramki
        if stats is not None:
            for frame in window:
                frame_number = int.from_bytes(frame[:2], "big")
                stats.record_data_send(frame_number)

        if verbose:
            print(f"\n--- Okno [{base}..{base + len(window) - 1}] ---")

        # jeśli timeout jest krótszy niż RTT, żadne ACK nie zdąży wrócić na czas
        if actual_timeout < rtt:
            elapsed_time += actual_timeout
            stalled += 1
        else:
            # STRONA ODBIORCY: przyjmuje ramki ściśle po kolei i odsyła skumulowane ACK
            acks = []

            for frame in window:
                try:
                    ftype, num, payload, is_last = read_frame(
                        channel_fn(frame), crc_type
                    )

                    if ftype != "DATA":
                        raise ValueError

                    if num == expected_number:
                        # poprawna ramka w kolejności -> zapisujemy i czekamy na następną
                        received_data.append((num, payload, is_last))
                        expected_number += 1

                        acks.append(
                            create_frame(
                                num,
                                frame_type="ACK",
                                crc_type=crc_type
                            )
                        )

                    elif expected_number > 0:
                        # ramka poza kolejnością lub duplikat -> odrzucamy, odsyłamy skumulowane ACK
                        acks.append(
                            create_frame(
                                expected_number - 1,
                                frame_type="ACK",
                                crc_type=crc_type
                            )
                        )

                except ValueError:
                    # błąd CRC lub zła ramka -> odbiorca nie wysyła potwierdzenia
                    pass

            # STRONA NADAWCY: przesuwa początek okna najdalej jak pozwalają poprawne ACK
            new_base = base

            for ack in acks:
                try:
                    rtype, rnum, _, _ = read_frame(
                        channel_fn(ack), crc_type
                    )

                    if rtype == "ACK" and rnum >= new_base:
                        new_base = rnum + 1

                except ValueError:
                    # uszkodzone ACK w kanale zwrotnym
                    pass

            # rozliczenie czasu: pełny obieg przy całym oknie,
            # w przeciwnym razie czekanie na timeout
            full_window_ok = (new_base == base + len(window))

            elapsed_time += (
                (t_window + 2 * propagation_delay + t_ack)
                if full_window_ok
                else max(t_window, actual_timeout)
            )

            stalled = 0 if new_base > base else stalled + 1
            base = new_base

        if stalled >= max_attempts:
            raise RuntimeError(
                f"Przekroczono limit {max_attempts} prób bez postępu "
                f"dla ramki nr {base}"
            )

    return received_data, total_transmissions, elapsed_time
