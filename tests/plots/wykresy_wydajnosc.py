
from pathlib import Path

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt

from tests.test.test_arq import (
    PROTOCOLS,
    BER_VALUES,
    NUMBER_OF_RUNS,
    expected_ge_ber,
    run_arq_tests,
    run_gilbert_elliott_tests
)


# Folder na wykresy czasu i przepustowości
CHARTS_DIR = (
    Path(__file__).resolve().parent
    / "charts"
    / "arq"
    / "wydajnosc"
)

CHARTS_DIR.mkdir(parents=True, exist_ok=True)


# Czytelne nazwy protokołów na wykresach
PROTOCOL_NAMES = {
    "stop_and_wait": "Stop-and-Wait",
    "go_back_n": "Go-Back-N",
    "selective_repeat": "Selective Repeat"
}


# Kolory wariantów transmisji
COLORS = {
    False: "tab:blue",
    True: "tab:orange"
}


# Metryki, które chcemy porównać
METRICS = [
    {
        "key": "average_time_ms",
        "title": "Średni czas transmisji pliku",
        "ylabel": "Czas transmisji [ms]",
        "unit": "ms",
        "filename": "czas_transmisji"
    },
    {
        "key": "throughput_mbps",
        "title": "Przepustowość użyteczna",
        "ylabel": "Przepustowość [Mb/s]",
        "unit": "Mb/s",
        "filename": "przepustowosc"
    }
]


def format_value(value, unit):
    # Formatowanie liczb do tabelek
    if unit == "ms":
        return f"{value:.3f} ms"

    return f"{value:.4f} Mb/s"


def prepare_values(results, metric_key):
    # Tworzymy słownik:
    # (nazwa protokołu, Hamming) -> wynik
    lookup = {
        (result["protocol"], result["hamming"]): result
        for result in results
    }

    without_hamming = []
    with_hamming = []

    for protocol in PROTOCOLS:
        protocol_name = protocol.__name__

        without_hamming.append(
            lookup[(protocol_name, False)][metric_key]
        )

        with_hamming.append(
            lookup[(protocol_name, True)][metric_key]
        )

    return without_hamming, with_hamming


def draw_table(
    ax,
    values_without,
    values_with,
    unit
):
    # Tabelka z dokładnymi wartościami pod wykresem
    ax.axis("off")

    protocol_labels = [
        PROTOCOL_NAMES[p.__name__]
        for p in PROTOCOLS
    ]

    table = ax.table(
        cellText=[
            [
                format_value(value, unit)
                for value in values_without
            ],
            [
                format_value(value, unit)
                for value in values_with
            ]
        ],
        colLabels=protocol_labels,
        rowLabels=[
            "Bez Hamminga",
            "Z Hammingiem"
        ],
        cellLoc="center",
        rowLoc="center",
        loc="center"
    )

    table.auto_set_font_size(False)
    table.set_fontsize(10)
    table.scale(1, 1.6)

    # Delikatne formatowanie tabelek
    for (row, col), cell in table.get_celld().items():
        cell.set_edgecolor("#C9D1D9")
        cell.set_linewidth(0.6)

        if row == 0:
            cell.set_facecolor("#E8EDF3")
            cell.set_text_props(weight="bold")
        elif row == 2:
            cell.set_facecolor("#F4F6F8")

        if col == -1:
            cell.set_text_props(weight="bold")


def draw_chart(
    ax,
    table_ax,
    results,
    metric,
    title,
    common_y_max
):
    # Przygotowujemy dane osobno dla obu wariantów
    values_without, values_with = prepare_values(
        results,
        metric["key"]
    )

    positions = list(range(len(PROTOCOLS)))
    bar_width = 0.36

    # Słupki bez kodowania Hamminga
    ax.bar(
        [x - bar_width / 2 for x in positions],
        values_without,
        width=bar_width,
        color=COLORS[False],
        label="Bez Hamminga"
    )

    # Słupki z kodowaniem Hamminga
    ax.bar(
        [x + bar_width / 2 for x in positions],
        values_with,
        width=bar_width,
        color=COLORS[True],
        label="Z Hammingiem"
    )

    ax.set_title(title, fontsize=12, fontweight="bold")
    ax.set_ylabel(metric["ylabel"])

    ax.set_xticks(positions)
    ax.set_xticklabels([
        PROTOCOL_NAMES[p.__name__]
        for p in PROTOCOLS
    ])

    # Wspólna skala Y dla porównywanych paneli
    ax.set_ylim(0, common_y_max)

    ax.grid(
        axis="y",
        linestyle="--",
        alpha=0.35
    )

    ax.set_axisbelow(True)
    ax.legend(loc="upper right", fontsize=9)

    draw_table(
        table_ax,
        values_without,
        values_with,
        metric["unit"]
    )


def generate_bsc_chart(results, metric):
    # Jeden wykres PNG zawiera wszystkie trzy wartości BER
    # i wspólną skalę Y dla wszystkich paneli.

    max_value = max(
        result[metric["key"]]
        for result in results
    )

    common_y_max = (
        max_value * 1.12
        if max_value > 0
        else 1.0
    )

    fig = plt.figure(figsize=(15, 17))

    gs = fig.add_gridspec(
        6,
        1,
        height_ratios=[3.2, 1.1] * 3,
        hspace=0.5
    )

    for index, ber in enumerate(BER_VALUES):
        # Wybieramy wyniki dla jednego BER
        ber_results = [
            result
            for result in results
            if result["ber"] == ber
        ]

        ax = fig.add_subplot(gs[index * 2])
        table_ax = fig.add_subplot(gs[index * 2 + 1])

        draw_chart(
            ax=ax,
            table_ax=table_ax,
            results=ber_results,
            metric=metric,
            title=f"BSC — BER = {ber:g}",
            common_y_max=common_y_max
        )

    fig.suptitle(
        f"BSC — {metric['title']}\n"
        f"3 protokoły ARQ, 10 transmisji na konfigurację",
        fontsize=16,
        fontweight="bold"
    )

    fig.subplots_adjust(
        top=0.92,
        bottom=0.04,
        left=0.15,
        right=0.96
    )

    output_path = (
        CHARTS_DIR
        / f"bsc_{metric['filename']}.png"
    )

    fig.savefig(
        output_path,
        dpi=160,
        bbox_inches="tight"
    )

    plt.close(fig)

    print("Zapisano:", output_path)


def generate_ge_chart(results, metric):
    # Gilbert-Elliott ma jedną konfigurację
    # parametrów kanału, więc wystarczy jeden panel.

    max_value = max(
        result[metric["key"]]
        for result in results
    )

    common_y_max = (
        max_value * 1.12
        if max_value > 0
        else 1.0
    )

    fig = plt.figure(figsize=(14, 7))

    gs = fig.add_gridspec(
        2,
        1,
        height_ratios=[3.4, 1.1],
        hspace=0.45
    )

    ax = fig.add_subplot(gs[0])
    table_ax = fig.add_subplot(gs[1])

    draw_chart(
        ax=ax,
        table_ax=table_ax,
        results=results,
        metric=metric,
        title=(
            "Gilbert-Elliott — "
            f"średni teoretyczny BER = "
            f"{expected_ge_ber():.6f}"
        ),
        common_y_max=common_y_max
    )

    fig.suptitle(
        f"Gilbert-Elliott — {metric['title']}\n"
        f"3 protokoły ARQ, 10 transmisji na konfigurację",
        fontsize=16,
        fontweight="bold"
    )

    fig.subplots_adjust(
        top=0.83,
        bottom=0.06,
        left=0.16,
        right=0.96
    )

    output_path = (
        CHARTS_DIR
        / f"gilbert_elliott_{metric['filename']}.png"
    )

    fig.savefig(
        output_path,
        dpi=160,
        bbox_inches="tight"
    )

    plt.close(fig)

    print("Zapisano:", output_path)


def generate_performance_charts(
    results_bsc,
    results_ge
):
    # Sprawdzamy, czy mamy wszystkie konfiguracje
    assert len(results_bsc) == 18
    assert len(results_ge) == 6

    all_results = results_bsc + results_ge

    for result in all_results:
        assert result["average_time_ms"] > 0
        assert result["throughput_mbps"] > 0

    # Dla każdej metryki generujemy osobny wykres
    # BSC i osobny wykres Gilberta-Elliotta.
    for metric in METRICS:
        generate_bsc_chart(results_bsc, metric)
        generate_ge_chart(results_ge, metric)

    print("\n========================================")
    print("ZAKOŃCZONO GENEROWANIE WYKRESÓW WYDAJNOŚCI")
    print("Liczba wykresów PNG:", len(METRICS) * 2)
    print("Folder:", CHARTS_DIR)
    print("========================================")


if __name__ == "__main__":
    # Uruchamiamy pełne testy BSC
    # BER = 0, 0.0001 oraz 0.001
    print("\nTESTY WYDAJNOŚCI — BSC")
    results_bsc = run_arq_tests()

    # Uruchamiamy testy Gilberta-Elliotta
    print("\nTESTY WYDAJNOŚCI — GILBERT-ELLIOTT")
    results_ge = run_gilbert_elliott_tests()

    print("\nGENEROWANIE WYKRESÓW")
    generate_performance_charts(
        results_bsc,
        results_ge
    )

    print(
        "\nŁączna liczba transmisji pliku:",
        (len(results_bsc) + len(results_ge))
        * NUMBER_OF_RUNS
    )
