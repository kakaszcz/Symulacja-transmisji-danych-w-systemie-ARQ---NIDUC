import csv
import random
import statistics
from pathlib import Path
from tempfile import TemporaryDirectory

import matplotlib.pyplot as plt

from channels.bsc import bsc
from channels.hamming_channel import with_hamming
from protocols.go_back_n import go_back_n
from protocols.selective_repeat import selective_repeat
from protocols.stop_and_wait import stop_and_wait
from utils.file_transmitter import FileTransmitter


# Parametry eksperymentu
PROTOCOLS = [stop_and_wait, go_back_n, selective_repeat]
HAMMING_OPTIONS = [False, True]

# Zakres BER od kanału idealnego aż do wyraźnego progu załamania
BER_VALUES = [
    0.0,
    0.0001,
    0.0005,
    0.001,
    0.002,
    0.003,
    0.005,
    0.01,
    0.02,
    0.05,
]

NUMBER_OF_RUNS = 10
FILE_SIZE = 8192
CHUNK_SIZE = 128
WINDOW_SIZE = 4
RANDOM_SEED = 12345

OUTPUT_DIR = Path("testy arq")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def create_test_file(input_dir: Path):
    test_data = (bytes(range(256)) * (FILE_SIZE // 256 + 1))[:FILE_SIZE]
    (input_dir / "test.bin").write_bytes(test_data)


def protocol_parameters(protocol, use_hamming: bool) -> dict:
    wire_size_factor = 2 if use_hamming else 1
    if protocol == stop_and_wait:
        return {"wire_size_factor": wire_size_factor}
    return {
        "window_size": WINDOW_SIZE,
        "wire_size_factor": wire_size_factor,
    }


def run_breakdown_tests():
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

        for use_hamming in HAMMING_OPTIONS:
            for protocol in PROTOCOLS:
                for ber in BER_VALUES:
                    success_runs = 0
                    failed_runs = 0
                    times_ms = []
                    goodputs_mbps = []
                    retransmissions_list = []

                    for run_number in range(NUMBER_OF_RUNS):
                        random.seed(RANDOM_SEED + run_number)

                        def raw_channel(data, ber=ber):
                            return bsc(data, ber)

                        channel_fn = (
                            with_hamming(raw_channel)
                            if use_hamming
                            else raw_channel
                        )
                        kwargs = protocol_parameters(protocol, use_hamming)

                        try:
                            res = transmitter.send(
                                filename="test.bin",
                                protocol_fn=protocol,
                                channel_fn=channel_fn,
                                protocol_kwargs=kwargs,
                            )
                            assert res["identical"], "Błąd integralności pliku!"

                            time_ms = res["total_time_ms"]
                            time_s = time_ms / 1000.0
                            payload_bits = res["size_bytes"] * 8
                            goodput = (
                                payload_bits / time_s / 1_000_000
                                if time_s > 0
                                else 0.0
                            )

                            success_runs += 1
                            times_ms.append(time_ms)
                            goodputs_mbps.append(goodput)
                            retransmissions_list.append(res["retransmissions"])

                        except Exception:
                            # Przerwanie przez bezpiecznik max_attempts
                            failed_runs += 1

                    success_rate = (success_runs / NUMBER_OF_RUNS) * 100.0
                    avg_time_ms = statistics.mean(times_ms) if times_ms else None
                    avg_goodput = (
                        statistics.mean(goodputs_mbps) if goodputs_mbps else 0.0
                    )
                    avg_retrans = (
                        statistics.mean(retransmissions_list)
                        if retransmissions_list
                        else None
                    )

                    row = {
                        "hamming": use_hamming,
                        "protocol": protocol.__name__,
                        "ber": ber,
                        "success_runs": success_runs,
                        "failed_runs": failed_runs,
                        "success_rate_percent": success_rate,
                        "average_time_ms": avg_time_ms,
                        "throughput_mbps": avg_goodput,
                        "average_retransmissions": avg_retrans,
                    }
                    results.append(row)

                    time_str = (
                        f"{avg_time_ms/1000:.3f}s"
                        if avg_time_ms is not None
                        else "ZAŁAMANIE"
                    )
                    retr_str = (
                        f"{avg_retrans:.1f}"
                        if avg_retrans is not None
                        else "-"
                    )
                    print(
                        f"Hamming={str(use_hamming):<5} | {protocol.__name__:<16} | "
                        f"BER={ber:<6} | Sukces={success_runs:>2}/{NUMBER_OF_RUNS} "
                        f"({success_rate:5.1f}%) | Czas={time_str:<9} | "
                        f"Goodput={avg_goodput:.4f} Mb/s | Retr={retr_str}"
                    )

    csv_path = OUTPUT_DIR / "bsc_prog_zalamania_wyniki.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=results[0].keys())
        writer.writeheader()
        writer.writerows(results)
    print(f"\nZapisano wyniki do: {csv_path}")

    return results


def plot_breakdown(results, metric_key, ylabel, title, filename):
    fig, axes = plt.subplots(1, 2, figsize=(13, 5), sharey=True)
    labels = {
        "stop_and_wait": "Stop-and-Wait",
        "go_back_n": "Go-Back-N",
        "selective_repeat": "Selective Repeat",
    }
    colors = {
        "stop_and_wait": "#d62728",
        "go_back_n": "#1f77b4",
        "selective_repeat": "#2ca02c",
    }
    markers = {
        "stop_and_wait": "^",
        "go_back_n": "o",
        "selective_repeat": "s",
    }

    x_positions = list(range(len(BER_VALUES)))
    x_labels = [str(b) for b in BER_VALUES]

    for ax, use_hamming in zip(axes, HAMMING_OPTIONS):
        for proto in ["stop_and_wait", "go_back_n", "selective_repeat"]:
            subset = [
                r
                for r in results
                if r["hamming"] == use_hamming and r["protocol"] == proto
            ]
            ys = [r[metric_key] for r in subset]
            ax.plot(
                x_positions,
                ys,
                label=labels[proto],
                color=colors[proto],
                marker=markers[proto],
                linewidth=2,
            )

        ax.set_title("Z Hammingiem (8,4)" if use_hamming else "Bez Hamminga")
        ax.set_xlabel("Prawdopodobieństwo błędu bitu (BER)")
        ax.set_xticks(x_positions)
        ax.set_xticklabels(x_labels, rotation=45)
        ax.grid(True, linestyle="--", alpha=0.5)
        ax.legend()

    axes[0].set_ylabel(ylabel)
    fig.suptitle(title, fontsize=13, fontweight="bold")
    plt.tight_layout()
    out_path = OUTPUT_DIR / filename
    plt.savefig(out_path, dpi=300)
    plt.close()
    print(f"Zapisano wykres: {out_path}")


if __name__ == "__main__":
    results = run_breakdown_tests()

    plot_breakdown(
        results,
        metric_key="success_rate_percent",
        ylabel="Odsetek udanych transmisji [%]",
        title="Próg załamania transmisji w kanale BSC (skuteczność dostarczenia pliku)",
        filename="bsc_prog_zalamania_skutecznosc.png",
    )
    plot_breakdown(
        results,
        metric_key="throughput_mbps",
        ylabel="Efektywna przepustowość [Mb/s]",
        title="Spadek efektywnej przepustowości (goodput) w kanale BSC aż do załamania",
        filename="bsc_prog_zalamania_przepustowosc.png",
    )