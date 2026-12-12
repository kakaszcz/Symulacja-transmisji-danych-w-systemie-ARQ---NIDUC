
from coding.frame import read_frame, create_frame


def stop_and_wait(
    frame,
    channel_fn,
    crc_type="crc16",
    bandwidth=1_000_000,      # przepustowość łącza [bit/s], domyślnie 1 Mb/s
    propagation_delay=0.005,  # czas lotu sygnału w jedną stronę [s], domyślnie 5 ms
    timeout=None,             # None = automatyczny (1.2 * RTT), można też podać własny [s]
    max_attempts=1000,        # bezpiecznik przerywający pętlę przy ekstremalnym szumie
    verbose=False,
    wire_size_factor=1,       # 1 = bez Hamminga, 2 = Hamming SECDED (8,4)
    stats=None,               # NOWE: opcjonalny licznik transmisji ramek
):
    if bandwidth <= 0:
        raise ValueError("bandwidth musi być większe od zera")

    if wire_size_factor < 1:
        raise ValueError("wire_size_factor musi być >= 1")

    elapsed_time = 0.0  # wirtualny stoper symulacji [s]
    _, expected_number, _, _ = read_frame(frame, crc_type)  # odczytujemy numer wysyłanej ramki (_ to zmienna ignorowana)
    saved_data = None  # tu odbiorca zapisze odebrane dane przy pierwszym poprawnym odbiorze

    # wyliczamy fizyczne czasy transmisji na podstawie parametrów łącza
    # uwzględniamy zwiększony rozmiar ramki i ACK po kodowaniu Hamminga
    t_frame = (len(frame) * 8 * wire_size_factor) / bandwidth  # czas nadawania ramki DATA [s] (bity/przepustowosc)
    t_ack = (len(create_frame(0, frame_type="ACK", crc_type=crc_type)) * 8 * wire_size_factor) / bandwidth  # czas nadawania ACK [s]
    rtt = t_frame + t_ack + 2 * propagation_delay  # pełny czas obiegu (DATA + lot tam + ACK + lot z powrotem)

    if timeout is not None:
        actual_timeout = timeout
    else:
        actual_timeout = rtt * 1.2  # timeout z 20% zapasem ponad RTT

    for attempt in range(1, max_attempts + 1):
        # NOWE: rejestrujemy każdą próbę wysłania ramki DATA
        # Pierwsze wysłanie liczy się jako transmisja,
        # każde następne jako retransmisja
        if stats is not None:
            stats.record_data_send(expected_number)

        if verbose:
            print(f"\nPróba: {attempt}")

        # jeśli ktoś ręcznie ustawił timeout krótszy niż RTT, zegar wybije zanim ACK fizycznie zdąży wrócić
        if actual_timeout < rtt:
            elapsed_time += actual_timeout
            if verbose:
                print(f"Nadawca: timeout ({actual_timeout*1000:.2f} ms) krótszy niż RTT ({rtt*1000:.2f} ms) - retransmisja")
            continue

        # STRONA ODBIORCY
        try:
            # ramka przechodzi przez kanał (channel_fn), a odbiorca sprawdza CRC i nagłówek
            frame_type, number, payload, is_last = read_frame(channel_fn(frame), crc_type)
            if frame_type != "DATA" or number != expected_number:
                raise ValueError

            # zapisujemy dane tylko raz (gdyby poprzednie ACK zginęło, kolejne przyjście tej ramki to duplikat)
            if saved_data is None:
                saved_data = (number, payload, is_last)
                if verbose:
                    print("Odbiorca: przyjęto dane")
            elif verbose:
                print("Odbiorca: duplikat, odrzucam dane, ale odsyłam ACK")

            # odbiorca generuje potwierdzenie ACK dla tej ramki
            response = create_frame(number, frame_type="ACK", crc_type=crc_type)
            if verbose:
                print("Odbiorca: wysyłam ACK")

        except ValueError:
            # ramka uległa uszkodzeniu w kanale — odbiorca milczy (nie wysyła nic)
            response = b""
            if verbose:
                print("Odbiorca: wykryto błąd, brak odpowiedzi")

        # STRONA NADAWCY
        try:
            # potwierdzenie ACK również wraca przez zaszumiony kanał
            if response:
                ack_raw = channel_fn(response)
            else:
                ack_raw = b""

            resp_type, resp_number, _, _ = read_frame(ack_raw, crc_type)
            if resp_type != "ACK" or resp_number != expected_number:
                raise ValueError

            # sukces: doliczamy czas pełnego obiegu (RTT) i zwracamy wynik
            elapsed_time += rtt
            if verbose:
                print(f"Nadawca: otrzymano ACK! (+{rtt*1000:.2f} ms)")
            return *saved_data, attempt, elapsed_time

        except ValueError:
            # brak odpowiedzi (cisza po błędzie DATA) lub uszkodzone ACK — nadawca czeka pełny czas timeoutu
            elapsed_time += actual_timeout
            if verbose:
                print(f"Nadawca: brak lub błędne ACK - timeout (+{actual_timeout*1000:.2f} ms)")

    raise RuntimeError(f"Przekroczono limit {max_attempts} prób dla ramki nr {expected_number}")
