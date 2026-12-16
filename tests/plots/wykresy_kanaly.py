
from pathlib import Path
from tempfile import TemporaryDirectory

import matplotlib.pyplot as plt

from channels.bsc import bsc

from tests.test.test_arq import (
    PROTOCOLS,
    HAMMING_OPTIONS,
    NUMBER_OF_RUNS,
    CHUNK_SIZE,
    create_test_file,
    run_configuration,
    run_gilbert_elliott_tests,
    expected_ge_ber
)

from utils.file_transmitter import FileTransmitter


# Folder na wykresy porównujące kanały
BASE_DIR = Path(__file__).parent
CHARTS_DIR = BASE_DIR / "charts" / "arq" / "kanaly"
CHARTS_DIR.mkdir(parents=True, exist_ok=True)

# Porównujemy BSC z kanałem Gilberta-Elliotta
# o zbliżonym teoretycznym średnim BER
BSC_BER = 0.001

PROTOCOL_NAMES = {
    "stop_and_wait": "Stop-and-Wait",
    "go_back_n": "Go-Back-N",
    "selective_repeat": "Selective Repeat"
}

CHANNEL_COLORS = {
    "BSC": "tab:blue",
    "Gilbert-Elliott": "tab:orange"
}


def run_bsc_reference_tests():
    # Uruchamiamy tylko BSC z BER = 0.001
    # Nie powtarzamy wszystkich pozostałych testów BSC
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
            crc_type="crc16"
        )

        for use_hamming in HAMMING_OPTIONS:
            for protocol in PROTOCOLS:

                # Osobny kanał dla każdej transmisji
                def channel_factory():
                    def raw_channel(data):
                        return bsc(data, BSC_BER)

                    return raw_channel

                result = run_configuration(
                    transmitter=transmitter,
                    protocol=protocol,
                    use_hamming=use_hamming,
                    channel_name="BSC",
                    ber=BSC_BER,
                    channel_factory=channel_factory
                )

                results.append(result)

    return results


def dodaj_tabele(ax, protocols, bsc_values, ge_values,
                 percent=False):
    # Tabela z dokładnymi wartościami pod wykresem
    ax.axis("off")

    def format_number(value):
        if percent:
            return f"{value:.2f}%"
        return f"{value:.2f}"

    table = ax.table(
        cellText=[
            [format_number(v) for v in bsc_values],
            [format_number(v) for v in ge_values]
        ],
        colLabels=[
            PROTOCOL_NAMES[p]
            for p in protocols
        ],
        rowLabels=["BSC", "Gilbert-Elliott"],
        cellLoc="center",
        rowLoc="center",
        loc="center"
    )

    table.auto_set_font_size(False)
    table.set_fontsize(9)
    table.scale(1, 1.7)

    # Kolory nagłówków i wierszy
    for (row, col), cell in table.get_celld().items():
        cell.set_edgecolor("#C9D1D9")
        cell.set_linewidth(0.6)

        if row == 0:
            cell.set_facecolor("#DCE7F3")
            cell.set_text_props(weight="bold")
        elif row % 2 == 0:
            cell.set_facecolor("#F2F5F9")
        else:
            cell.set_facecolor("white")

        if col == -1:
            cell.set_text_props(weight="bold")


def generuj_porownanie(results_bsc, results_ge):
    # Zamieniamy listy wyników na słowniki
    # Klucz: (nazwa protokołu, Hamming)
    bsc_data = {
        (r["protocol"], r["hamming"]): r
        for r in results_bsc
    }

    ge_data = {
        (r["protocol"], r["hamming"]): r
        for r in results_ge
    }

    protocols = [p.__name__ for p in PROTOCOLS]

    # Dwa wykresy:
    # 1. Średnie retransmisje
    # 2. Procent ramek wymagających retransmisji
    metrics = [
        (
            "average_retransmissions",
            "Średnia liczba retransmisji na plik",
            "porownanie_kanalow_retransmisje.png",
            False
        ),
        (
            "retransmitted_percent",
            "Ramki wymagające retransmisji [%]",
            "porownanie_kanalow_procent.png",
            True
        )
    ]

    for metric_key, ylabel, filename, percent in metrics:

        fig = plt.figure(figsize=(16, 9))

        gs = fig.add_gridspec(
            2, 2,
            height_ratios=[3.5, 1.5],
            hspace=0.45,
            wspace=0.35
        )

        # Wspólna skala Y dla obu wariantów Hamminga
        all_values = []

        for use_hamming in HAMMING_OPTIONS:
            for protocol in protocols:
                all_values.append(
                    bsc_data[
                        (protocol, use_hamming)
                    ][metric_key]
                )
                all_values.append(
                    ge_data[
                        (protocol, use_hamming)
                    ][metric_key]
                )

        common_y_max = max(1, max(all_values) * 1.12)

        for col, use_hamming in enumerate(HAMMING_OPTIONS):
            ax = fig.add_subplot(gs[0, col])
            table_ax = fig.add_subplot(gs[1, col])

            positions = list(range(len(protocols)))
            bar_width = 0.35

            bsc_values = [
                bsc_data[
                    (protocol, use_hamming)
                ][metric_key]
                for protocol in protocols
            ]

            ge_values = [
                ge_data[
                    (protocol, use_hamming)
                ][metric_key]
                for protocol in protocols
            ]

            # Słupki kanału BSC
            ax.bar(
                [x - bar_width / 2 for x in positions],
                bsc_values,
                width=bar_width,
                color=CHANNEL_COLORS["BSC"],
                label="BSC"
            )

            # Słupki kanału Gilberta-Elliotta
            ax.bar(
                [x + bar_width / 2 for x in positions],
                ge_values,
                width=bar_width,
                color=CHANNEL_COLORS["Gilbert-Elliott"],
                label="Gilbert-Elliott"
            )

            ax.set_title(
                "Z Hammingiem"
                if use_hamming
                else "Bez Hamminga"
            )

            ax.set_xticks(positions)
            ax.set_xticklabels([
                PROTOCOL_NAMES[p]
                for p in protocols
            ])

            ax.set_ylabel(ylabel)
            ax.set_ylim(0, common_y_max)

            ax.grid(
                axis="y",
                linestyle="--",
                alpha=0.4
            )

            ax.set_axisbelow(True)
            ax.legend()

            dodaj_tabele(
                table_ax,
                protocols,
                bsc_values,
                ge_values,
                percent=percent
            )

        fig.suptitle(
            "Porównanie kanałów BSC i Gilberta-Elliotta\n"
            f"BSC: BER = {BSC_BER}; "
            f"GE: teoretyczny średni BER = "
            f"{expected_ge_ber():.6f}",
            fontsize=15
        )

        fig.subplots_adjust(
            top=0.87,
            bottom=0.06
        )

        fig.savefig(
            CHARTS_DIR / filename,
            dpi=150,
            bbox_inches="tight"
        )

        plt.close(fig)

        print("Zapisano:", CHARTS_DIR / filename)


if __name__ == "__main__":
    print("\nTESTY BSC - KONFIGURACJA PORÓWNAWCZA")
    results_bsc = run_bsc_reference_tests()

    print("\nTESTY GILBERTA-ELLIOTTA")
    results_ge = run_gilbert_elliott_tests()

    # Generujemy wykresy z wyników obu kanałów
    generuj_porownanie(results_bsc, results_ge)

    print("\n========================================")
    print("ZAKOŃCZONO PORÓWNANIE KANAŁÓW")
    print("BSC:", len(results_bsc) * NUMBER_OF_RUNS,
          "transmisji pliku")
    print("Gilbert-Elliott:", len(results_ge) * NUMBER_OF_RUNS,
          "transmisji pliku")
    print("========================================")
