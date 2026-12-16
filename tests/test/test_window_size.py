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


# Parametry eksperymentu (spójne z test_arq.py)
WINDOW_PROTOCOLS = [go_back_n, selective_repeat]
WINDOW_SIZES = [1, 2, 4, 8, 16]
BER_VALUES = [0.0, 0.0001, 0.001]

NUMBER_OF_RUNS = 10
FILE_SIZE = 8192
CHUNK_SIZE = 128
RANDOM_SEED = 12345

OUTPUT_DIR = Path(__file__).resolve().parent.parent / "charts"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def create_test_file(input_dir: Path):
    test_data = (bytes(range(256)) * (FILE_SIZE // 256 + 1))[:FILE_SIZE]
    (input_dir / "test.bin").write_bytes(test_data)


def check_transmission(result, protocol):
    assert result["identical"], f"Błąd odtworzenia pliku: {protocol.__name__}"
    assert result["total_attempts"] == sum(result["frame_send_counts"].values())
    assert result["retransmissions"] == result["total_attempts"] - result["frames_count"]
    assert sum(result["retransmission_histogram"].values()) == result["frames_count"]


def run_single_config(transmitter, protocol, ber, window_size=None):
    times_ms = []
    retransmissions_list = []
    goodputs_mbps = []
    retransmitted_percents = []

    kwargs = {"wire_size_factor": 1}
    if window_size is not None:
        kwargs["window_size"] = window_size

    for run_number in range(NUMBER_OF_RUNS):
        random.seed(RANDOM_SEED + run_number)

        def raw_channel(data, ber=ber):
            return bsc(data, ber)

        res = transmitter.send(
            filename="test.bin",
            protocol_fn=protocol,
            channel_fn=raw_channel,
            protocol_kwargs=kwargs,
        )

        check_transmission(res, protocol)

        time_ms = res["total_time_ms"]
        time_s = time_ms / 1000.0
        payload_bits = res["size_bytes"] * 8
        goodput = (payload_bits / time_s / 1_000_000) if time_s > 0 else 0.0
        retr_pct = (res["frames_retransmitted"] / res["frames_count"]) * 100.0

        times_ms.append(time_ms)
        retransmissions_list.append(res["retransmissions"])
        goodputs_mbps.append(goodput)
        retransmitted_percents.append(retr_pct)

    row = {
        "ber": ber,
        "protocol": protocol.__name__,
        "window_size": window_size if window_size is not None else 1,
        "average_time_ms": statistics.mean(times_ms),
        "std_time_ms": statistics.stdev(times_ms) if len(times_ms) > 1 else 0.0,
        "throughput_mbps": statistics.mean(goodputs_mbps),
        "std_throughput_mbps": statistics.stdev(goodputs_mbps) if len(goodputs_mbps) > 1 else 0.0,
        "average_retransmissions": statistics.mean(retransmissions_list),
        "std_retransmissions": statistics.stdev(retransmissions_list) if len(retransmissions_list) > 1 else 0.0,
        "retransmitted_percent": statistics.mean(retransmitted_percents),
    }

    w_str = str(window_size) if window_size is not None else "-"
    print(
        f"BER={ber:<6} | {protocol.__name__:<16} | W={w_str:<2} | "
        f"Czas={row['average_time_ms']/1000:.3f}s | "
        f"Goodput={row['throughput_mbps']:.4f} Mb/s | "
        f"Retr={row['average_retransmissions']:.2f} "
        f"({row['retransmitted_percent']:.2f}%)"
    )
    return row


def run_window_size_tests():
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
            crc_type="crc16",
        )

        for ber in BER_VALUES:
            # Punkt odniesienia: Stop-and-Wait (bez parametru window_size)
            results.append(run_single_config(transmitter, stop_and_wait, ber, window_size=None))

            # Protokoły z oknem przesuwnym
            for protocol in WINDOW_PROTOCOLS:
                for window_size in WINDOW_SIZES:
                    results.append(run_single_config(transmitter, protocol, ber, window_size=window_size))

    csv_path = OUTPUT_DIR / "wplyw_okna_wyniki.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=results[0].keys())
        writer.writeheader()
        writer.writerows(results)
    print(f"\nZapisano wyniki do: {csv_path}")

    return results


def plot_metric(results, mean_key, std_key, ylabel, title, filename):
    fig, axes = plt.subplots(1, len(BER_VALUES), figsize=(14, 4.5), sharey=False)
    labels = {"go_back_n": "Go-Back-N", "selective_repeat": "Selective Repeat"}
    colors = {"go_back_n": "#1f77b4", "selective_repeat": "#2ca02c"}
    markers = {"go_back_n": "o", "selective_repeat": "s"}

    for ax, ber in zip(axes, BER_VALUES):
        # Pozioma linia bazowa dla Stop-and-Wait
        saw_row = next(
            r for r in results
            if r["ber"] == ber and r["protocol"] == "stop_and_wait"
        )
        ax.axhline(
            y=saw_row[mean_key],
            color="#d62728",
            linestyle="--",
            linewidth=1.8,
            label="Stop-and-Wait (ref.)",
        )

        for proto_name in ["go_back_n", "selective_repeat"]:
            subset = [
                r for r in results
                if r["ber"] == ber and r["protocol"] == proto_name
            ]
            xs = [r["window_size"] for r in subset]
            ys = [r[mean_key] for r in subset]
            yerr = [r[std_key] for r in subset]

            ax.errorbar(
                xs, ys, yerr=yerr,
                label=labels[proto_name],
                color=colors[proto_name],
                marker=markers[proto_name],
                linewidth=2,
                capsize=4,
            )

        ax.set_title(f"BER = {ber}")
        ax.set_xlabel("Rozmiar okna (window_size)")
        ax.set_xticks(WINDOW_SIZES)
        ax.grid(True, linestyle="--", alpha=0.5)
        if ax == axes[0]:
            ax.set_ylabel(ylabel)
        ax.legend()

    fig.suptitle(title, fontsize=13, fontweight="bold")
    plt.tight_layout()
    out_path = OUTPUT_DIR / filename
    plt.savefig(out_path, dpi=300)
    plt.close()
    print(f"Zapisano wykres: {out_path}")


if __name__ == "__main__":
    results = run_window_size_tests()

    plot_metric(
        results,
        mean_key="throughput_mbps",
        std_key="std_throughput_mbps",
        ylabel="Efektywna przepustowość [Mb/s]",
        title="Wpływ rozmiaru okna na efektywną przepustowość (goodput) w kanale BSC",
        filename="wplyw_okna_przepustowosc.png",
    )
    plot_metric(
        results,
        mean_key="average_retransmissions",
        std_key="std_retransmissions",
        ylabel="Średnia liczba retransmisji na plik",
        title="Wpływ rozmiaru okna na średnią liczbę retransmisji w kanale BSC",
        filename="wplyw_okna_retransmisje.png",
    )