import csv
import random
import statistics
from pathlib import Path
from tempfile import TemporaryDirectory

import matplotlib.pyplot as plt

from channels.bsc import bsc
from protocols.go_back_n import go_back_n
from protocols.selective_repeat import selective_repeat
from protocols.stop_and_wait import stop_and_wait
from utils.file_transmitter import FileTransmitter


# ==============================================================================
# KONFIGURACJA BAZOWA
# ==============================================================================
PROTOCOLS = [stop_and_wait, go_back_n, selective_repeat]
PROTOCOL_LABELS = {
    "stop_and_wait": "Stop-and-Wait",
    "go_back_n": "Go-Back-N",
    "selective_repeat": "Selective Repeat",
}
PROTOCOL_COLORS = {
    "stop_and_wait": "#d62728",
    "go_back_n": "#1f77b4",
    "selective_repeat": "#2ca02c",
}
PROTOCOL_MARKERS = {
    "stop_and_wait": "^",
    "go_back_n": "o",
    "selective_repeat": "s",
}

NUMBER_OF_RUNS = 10
FILE_SIZE = 8192
BASE_CHUNK_SIZE = 128
BASE_WINDOW_SIZE = 4
BASE_BANDWIDTH = 1_000_000      # 1 Mb/s
BASE_PROP_DELAY = 0.005         # 5 ms
HEADER_SIZE = 5                 # stały nagłówek ramki [B]
CRC16_SIZE = 2                  # rozmiar pola CRC-16 [B]
RANDOM_SEED = 12345

# Zapis bezpośrednio do istniejącego folderu charts/ w katalogu głównym projektu
OUTPUT_DIR = Path(__file__).resolve().parent.parent / "charts"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def create_test_file(input_dir: Path):
    test_data = (bytes(range(256)) * (FILE_SIZE // 256 + 1))[:FILE_SIZE]
    (input_dir / "test.bin").write_bytes(test_data)


def calculate_rtt(chunk_size: int, bandwidth: float, propagation_delay: float) -> float:
    """Wylicza RTT [s] zgodnie z modelem czasu ze sprawozdania."""
    l_frame = HEADER_SIZE + chunk_size + CRC16_SIZE
    l_ack = HEADER_SIZE + CRC16_SIZE
    t_frame = (l_frame * 8) / bandwidth
    t_ack = (l_ack * 8) / bandwidth
    return t_frame + t_ack + 2.0 * propagation_delay


def build_protocol_kwargs(
    protocol,
    window_size: int = BASE_WINDOW_SIZE,
    bandwidth: float = BASE_BANDWIDTH,
    propagation_delay: float = BASE_PROP_DELAY,
    timeout: float | None = None,
) -> dict:
    """
    UWAGA: Jeśli w Twojej implementacji bandwidth / propagation_delay / timeout
    przekazuje się do FileTransmitter(...) zamiast do protocol_kwargs,
    przenieś odpowiednie klucze do konstruktora FileTransmitter.
    """
    kwargs = {
        "wire_size_factor": 1,
        "bandwidth": bandwidth,
        "propagation_delay": propagation_delay,
    }
    if timeout is not None:
        kwargs["timeout"] = timeout
    if protocol != stop_and_wait:
        kwargs["window_size"] = window_size
    return kwargs


def save_csv(rows: list[dict], filename: str):
    path = OUTPUT_DIR / filename
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"Zapisano CSV: {path}")


def run_batch(
    transmitter: FileTransmitter,
    protocol,
    ber: float,
    protocol_kwargs: dict,
) -> dict:
    """Uruchamia NUMBER_OF_RUNS transmisji i bezpiecznie obsługuje przerwanie max_attempts."""
    success_runs = 0
    times_ms = []
    goodputs_mbps = []
    retransmissions_list = []

    for run_number in range(NUMBER_OF_RUNS):
        random.seed(RANDOM_SEED + run_number)

        def raw_channel(data, ber=ber):
            return bsc(data, ber)

        try:
            res = transmitter.send(
                filename="test.bin",
                protocol_fn=protocol,
                channel_fn=raw_channel,
                protocol_kwargs=protocol_kwargs,
            )
            assert res["identical"], f"Błąd integralności: {protocol.__name__}"

            time_ms = res["total_time_ms"]
            time_s = time_ms / 1000.0
            payload_bits = res["size_bytes"] * 8
            goodput = (payload_bits / time_s / 1_000_000) if time_s > 0 else 0.0

            success_runs += 1
            times_ms.append(time_ms)
            goodputs_mbps.append(goodput)
            retransmissions_list.append(res["retransmissions"])

        except Exception:
            # Kontrolowane przerwanie przez bezpiecznik max_attempts
            pass

    return {
        "success_runs": success_runs,
        "success_rate_percent": (success_runs / NUMBER_OF_RUNS) * 100.0,
        "average_time_ms": statistics.mean(times_ms) if times_ms else None,
        "std_time_ms": statistics.stdev(times_ms) if len(times_ms) > 1 else 0.0,
        "throughput_mbps": statistics.mean(goodputs_mbps) if goodputs_mbps else 0.0,
        "std_throughput_mbps": statistics.stdev(goodputs_mbps) if len(goodputs_mbps) > 1 else 0.0,
        "average_retransmissions": statistics.mean(retransmissions_list) if retransmissions_list else None,
        "std_retransmissions": statistics.stdev(retransmissions_list) if len(retransmissions_list) > 1 else 0.0,
    }


# ==============================================================================
# TEST 1: WPŁYW ROZMIARU RAMKI (chunk_size) NA ARQ
# ==============================================================================
def run_chunk_size_tests():
    chunk_sizes = [32, 64, 128, 256, 512, 1024]
    ber_values = [0.0, 0.0001, 0.001]
    results = []

    print("\n================ TEST 1: WPŁYW CHUNK_SIZE ================")
    with TemporaryDirectory() as temp_dir:
        root = Path(temp_dir)
        input_dir = root / "input"
        output_dir = root / "output"
        input_dir.mkdir()
        create_test_file(input_dir)

        for ber in ber_values:
            for chunk_size in chunk_sizes:
                transmitter = FileTransmitter(
                    input_dir=input_dir,
                    output_dir=output_dir,
                    chunk_size=chunk_size,
                    crc_type="crc16",
                )
                for protocol in PROTOCOLS:
                    kwargs = build_protocol_kwargs(protocol)
                    stats = run_batch(transmitter, protocol, ber, kwargs)
                    row = {
                        "ber": ber,
                        "chunk_size": chunk_size,
                        "protocol": protocol.__name__,
                        **stats,
                    }
                    results.append(row)

                    t_str = f"{row['average_time_ms']/1000:.3f}s" if row["average_time_ms"] is not None else "FAIL"
                    print(
                        f"BER={ber:<6} | chunk={chunk_size:<4} B | {protocol.__name__:<16} | "
                        f"Sukces={row['success_rate_percent']:5.1f}% | "
                        f"Czas={t_str:<7} | Goodput={row['throughput_mbps']:.4f} Mb/s"
                    )

    save_csv(results, "wplyw_chunk_size_wyniki.csv")

    # Wykres przepustowości od chunk_size (3 panele dla różnych BER)
    fig, axes = plt.subplots(1, len(ber_values), figsize=(14, 4.5), sharey=False)
    for ax, ber in zip(axes, ber_values):
        for proto in PROTOCOL_LABELS:
            subset = [r for r in results if r["ber"] == ber and r["protocol"] == proto]
            xs = [r["chunk_size"] for r in subset]
            ys = [r["throughput_mbps"] for r in subset]
            yerr = [r["std_throughput_mbps"] for r in subset]
            ax.errorbar(
                xs, ys, yerr=yerr,
                label=PROTOCOL_LABELS[proto],
                color=PROTOCOL_COLORS[proto],
                marker=PROTOCOL_MARKERS[proto],
                linewidth=2, capsize=4,
            )
        ax.set_title(f"BER = {ber}")
        ax.set_xlabel("Rozmiar ładunku chunk_size [B]")
        ax.set_xscale("log", base=2)
        ax.set_xticks(chunk_sizes)
        ax.set_xticklabels([str(c) for c in chunk_sizes])
        ax.grid(True, linestyle="--", alpha=0.5)
        if ax == axes[0]:
            ax.set_ylabel("Efektywna przepustowość [Mb/s]")
        ax.legend()

    fig.suptitle("Wpływ rozmiaru ramki (chunk_size) na efektywną przepustowość ARQ", fontsize=13, fontweight="bold")
    plt.tight_layout()
    out_path = OUTPUT_DIR / "wplyw_chunk_size_przepustowosc.png"
    plt.savefig(out_path, dpi=300)
    plt.close()
    print(f"Zapisano wykres: {out_path}")


# ==============================================================================
# TEST 2: WPŁYW OPÓŹNIENIA PROPAGACJI (propagation_delay / RTT)
# ==============================================================================
def run_propagation_delay_tests():
    prop_delays = [0.001, 0.005, 0.01, 0.025, 0.05, 0.1]  # 1 ms .. 100 ms
    ber_values = [0.0, 0.0001]
    results = []

    print("\n================ TEST 2: WPŁYW PROPAGATION_DELAY / RTT ================")
    with TemporaryDirectory() as temp_dir:
        root = Path(temp_dir)
        input_dir = root / "input"
        output_dir = root / "output"
        input_dir.mkdir()
        create_test_file(input_dir)

        transmitter = FileTransmitter(
            input_dir=input_dir,
            output_dir=output_dir,
            chunk_size=BASE_CHUNK_SIZE,
            crc_type="crc16",
        )

        for ber in ber_values:
            for delay in prop_delays:
                rtt_ms = calculate_rtt(BASE_CHUNK_SIZE, BASE_BANDWIDTH, delay) * 1000.0
                for protocol in PROTOCOLS:
                    kwargs = build_protocol_kwargs(protocol, propagation_delay=delay)
                    stats = run_batch(transmitter, protocol, ber, kwargs)
                    row = {
                        "ber": ber,
                        "propagation_delay_ms": delay * 1000.0,
                        "rtt_ms": rtt_ms,
                        "protocol": protocol.__name__,
                        **stats,
                    }
                    results.append(row)

                    print(
                        f"BER={ber:<6} | t_prop={delay*1000:5.1f} ms (RTT={rtt_ms:6.2f} ms) | "
                        f"{protocol.__name__:<16} | Czas={row['average_time_ms']/1000:.3f}s | "
                        f"Goodput={row['throughput_mbps']:.4f} Mb/s"
                    )

    save_csv(results, "wplyw_rtt_wyniki.csv")

    # Wykres goodput od propagation_delay
    fig, axes = plt.subplots(1, len(ber_values), figsize=(12, 4.8), sharey=True)
    for ax, ber in zip(axes, ber_values):
        for proto in PROTOCOL_LABELS:
            subset = [r for r in results if r["ber"] == ber and r["protocol"] == proto]
            xs = [r["propagation_delay_ms"] for r in subset]
            ys = [r["throughput_mbps"] for r in subset]
            yerr = [r["std_throughput_mbps"] for r in subset]
            ax.errorbar(
                xs, ys, yerr=yerr,
                label=PROTOCOL_LABELS[proto],
                color=PROTOCOL_COLORS[proto],
                marker=PROTOCOL_MARKERS[proto],
                linewidth=2, capsize=4,
            )
        ax.set_title(f"BER = {ber}")
        ax.set_xlabel("Opóźnienie propagacji w jedną stronę [ms]")
        ax.grid(True, linestyle="--", alpha=0.5)
        ax.legend()

    axes[0].set_ylabel("Efektywna przepustowość [Mb/s]")
    fig.suptitle("Wpływ opóźnienia propagacji (RTT) na przewagę GBN i SR nad Stop-and-Wait", fontsize=13, fontweight="bold")
    plt.tight_layout()
    out_path = OUTPUT_DIR / "wplyw_rtt_przepustowosc.png"
    plt.savefig(out_path, dpi=300)
    plt.close()
    print(f"Zapisano wykres: {out_path}")


# ==============================================================================
# TEST 3: WPŁYW WARTOŚCI TIMEOUT WZGLĘDEM RTT
# ==============================================================================
def run_timeout_tests():
    # Mnożniki RTT: <1 (brak postępu), ~1.2 (optymalny), >2 (przestoje po błędach)
    timeout_multipliers = [0.5, 0.8, 1.05, 1.2, 2.0, 5.0]
    ber = 0.001
    rtt_s = calculate_rtt(BASE_CHUNK_SIZE, BASE_BANDWIDTH, BASE_PROP_DELAY)
    results = []

    print(f"\n================ TEST 3: WPŁYW TIMEOUT (RTT = {rtt_s*1000:.3f} ms, BER = {ber}) ================")
    with TemporaryDirectory() as temp_dir:
        root = Path(temp_dir)
        input_dir = root / "input"
        output_dir = root / "output"
        input_dir.mkdir()
        create_test_file(input_dir)

        transmitter = FileTransmitter(
            input_dir=input_dir,
            output_dir=output_dir,
            chunk_size=BASE_CHUNK_SIZE,
            crc_type="crc16",
        )

        for mult in timeout_multipliers:
            timeout_val = mult * rtt_s
            for protocol in PROTOCOLS:
                kwargs = build_protocol_kwargs(protocol, timeout=timeout_val)
                stats = run_batch(transmitter, protocol, ber, kwargs)
                row = {
                    "timeout_rtt_ratio": mult,
                    "timeout_ms": timeout_val * 1000.0,
                    "rtt_ms": rtt_s * 1000.0,
                    "ber": ber,
                    "protocol": protocol.__name__,
                    **stats,
                }
                results.append(row)

                t_str = f"{row['average_time_ms']/1000:.3f}s" if row["average_time_ms"] is not None else "ZAŁAMANIE"
                print(
                    f"timeout={mult:4.2f}*RTT ({timeout_val*1000:6.2f} ms) | {protocol.__name__:<16} | "
                    f"Sukces={row['success_rate_percent']:5.1f}% | Czas={t_str:<9} | "
                    f"Goodput={row['throughput_mbps']:.4f} Mb/s"
                )

    save_csv(results, "wplyw_timeout_wyniki.csv")

    # Wykres dwupanelowy: skuteczność dostarczenia [%] oraz goodput [Mb/s]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 4.8))
    x_pos = list(range(len(timeout_multipliers)))
    x_labels = [f"{m}×RTT" for m in timeout_multipliers]

    for proto in PROTOCOL_LABELS:
        subset = [r for r in results if r["protocol"] == proto]
        success_ys = [r["success_rate_percent"] for r in subset]
        goodput_ys = [r["throughput_mbps"] for r in subset]

        ax1.plot(
            x_pos, success_ys,
            label=PROTOCOL_LABELS[proto],
            color=PROTOCOL_COLORS[proto],
            marker=PROTOCOL_MARKERS[proto],
            linewidth=2,
        )
        ax2.plot(
            x_pos, goodput_ys,
            label=PROTOCOL_LABELS[proto],
            color=PROTOCOL_COLORS[proto],
            marker=PROTOCOL_MARKERS[proto],
            linewidth=2,
        )

    ax1.set_title("Skuteczność zakończenia transmisji")
    ax1.set_xlabel("Wartość timeout względem RTT")
    ax1.set_ylabel("Udane transmisje [%]")
    ax1.set_xticks(x_pos)
    ax1.set_xticklabels(x_labels)
    ax1.set_ylim(-5, 108)
    ax1.grid(True, linestyle="--", alpha=0.5)
    ax1.legend()

    ax2.set_title("Efektywna przepustowość (goodput)")
    ax2.set_xlabel("Wartość timeout względem RTT")
    ax2.set_ylabel("Przepustowość [Mb/s]")
    ax2.set_xticks(x_pos)
    ax2.set_xticklabels(x_labels)
    ax2.grid(True, linestyle="--", alpha=0.5)
    ax2.legend()

    fig.suptitle(f"Wpływ wartości timeout względem RTT w kanale BSC (BER = {ber})", fontsize=13, fontweight="bold")
    plt.tight_layout()
    out_path = OUTPUT_DIR / "wplyw_timeout_rtt.png"
    plt.savefig(out_path, dpi=300)
    plt.close()
    print(f"Zapisano wykres: {out_path}")


if __name__ == "__main__":
    run_chunk_size_tests()
    run_propagation_delay_tests()
    run_timeout_tests()