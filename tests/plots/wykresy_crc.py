
import random
import math
from pathlib import Path

import matplotlib.pyplot as plt

from tests.test.test_crc import (
    run_all_tests,
    run_convergence_tests,
    RANDOM_SEED,
    NUMBER_OF_TESTS
)

# Folder na wykresy
BASE_DIR = Path(__file__).parent
CHARTS_DIR = BASE_DIR / "charts" / "crc"
CHARTS_DIR.mkdir(parents=True, exist_ok=True)

# Style dla poszczególnych typów CRC
CRC_STYLES = {
    "crc8": {
        "color": "tab:blue",
        "marker": "o",
        "markersize": 7,
        "linestyle": "-",
        "linewidth": 1.8
    },
    "crc16": {
        "color": "tab:orange",
        "marker": "s",
        "markersize": 11,
        "markerfacecolor": "none",
        "markeredgewidth": 1.8,
        "linestyle": "--",
        "linewidth": 1.8
    },
    "crc32": {
        "color": "tab:green",
        "marker": "^",
        "markersize": 6,
        "linestyle": ":",
        "linewidth": 1.8
    }
}

BER_COLORS = [
    "tab:blue",
    "tab:orange",
    "tab:green",
    "tab:red"
]


def crc_label(crc_type):
    return crc_type.upper().replace("CRC", "CRC-")


def format_value(value, decimals=3):
    # Brak pomiaru oznaczamy kreską, a nie zerem
    if isinstance(value, float) and math.isnan(value):
        return "—"
    return f"{value:.{decimals}f}"


def dodaj_tabele(ax, col_labels, row_labels, data,
                 font_size=9, scale_y=1.5):
    # Tworzymy tabelę bezpośrednio pod danym wykresem
    ax.axis("off")

    table = ax.table(
        cellText=data,
        colLabels=col_labels,
        rowLabels=row_labels,
        cellLoc="center",
        rowLoc="center",
        loc="center"
    )

    table.auto_set_font_size(False)
    table.set_fontsize(font_size)
    table.scale(1, scale_y)

    # Kolorujemy nagłówki i naprzemienne wiersze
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

    return table


def pobierz_wyniki(results, crc_type, error_probability):
    return sorted(
        (
            r for r in results
            if r["crc_type"] == crc_type
            and r["error_probability"] == error_probability
        ),
        key=lambda r: r["data_size"]
    )


def rysuj_slupki(ax, results, crc_type,
                 error_probs, data_sizes, result_key):
    # Grupujemy słupki według rozmiaru payloadu i BER
    positions = list(range(len(data_sizes)))
    bar_width = 0.18
    number_of_ber = len(error_probs)

    for index, error_probability in enumerate(error_probs):
        selected = pobierz_wyniki(
            results, crc_type, error_probability
        )

        values = [r[result_key] for r in selected]

        offset = (index - (number_of_ber - 1) / 2) * bar_width
        shifted_positions = [x + offset for x in positions]

        ax.bar(
            shifted_positions,
            values,
            width=bar_width,
            color=BER_COLORS[index % len(BER_COLORS)],
            label=f"BER = {error_probability}"
        )

    ax.set_xticks(positions)
    ax.set_xticklabels([str(size) for size in data_sizes])
    ax.set_xlabel("Długość payloadu [bajty]")
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.set_axisbelow(True)
    ax.legend(fontsize=8)


def generuj_wykresy(results, convergence_results):
    # Pobieramy unikalne typy CRC, rozmiary danych i wartości BER
    crc_types = list(dict.fromkeys(r["crc_type"] for r in results))
    data_sizes = sorted(set(r["data_size"] for r in results))
    error_probs = sorted(set(r["error_probability"] for r in results))

    # ============================================================
    # 1. PORÓWNANIE SKUTECZNOŚCI CRC
    # Punkty bez linii, pod każdym wykresem tabela z procentami
    # ============================================================

    fig = plt.figure(figsize=(16, 13))
    gs = fig.add_gridspec(
        4, 2,
        height_ratios=[3.2, 1.5, 3.2, 1.5],
        hspace=0.45,
        wspace=0.30
    )

    for index, error_probability in enumerate(error_probs):
        row = index // 2
        col = index % 2

        ax = fig.add_subplot(gs[row * 2, col])
        table_ax = fig.add_subplot(gs[row * 2 + 1, col])

        table_data = []
        row_labels = []

        for crc_type in crc_types:
            selected = pobierz_wyniki(
                results, crc_type, error_probability
            )

            sizes = [r["data_size"] for r in selected]
            effectiveness = [
                r["crc_detection_rate"] for r in selected
            ]

            # Wykres punktowy - nie łączymy pomiarów liniami
            style = CRC_STYLES[crc_type].copy()
            style["linestyle"] = "None"

            ax.plot(
                sizes,
                effectiveness,
                label=crc_label(crc_type),
                **style
            )

            row_labels.append(crc_label(crc_type))
            table_data.append([
                format_value(value, 3) + "%"
                for value in effectiveness
            ])

        ax.set_title(f"BER = {error_probability}")
        ax.set_xlabel("Długość payloadu [bajty]")
        ax.set_ylabel("Skuteczność CRC [%]")
        ax.set_xticks(data_sizes)
        ax.set_ylim(95, 100.2)
        ax.grid(True, linestyle="--", alpha=0.5)
        ax.legend(fontsize=9)

        dodaj_tabele(
            table_ax,
            [f"{size} B" for size in data_sizes],
            row_labels,
            table_data,
            font_size=9
        )

    fig.suptitle(
        "Porównanie skuteczności CRC-8, CRC-16 i CRC-32 - kanał BSC",
        fontsize=15
    )
    fig.subplots_adjust(top=0.94, bottom=0.04)
    fig.savefig(
        CHARTS_DIR / "skutecznosc_crc.png",
        dpi=150,
        bbox_inches="tight"
    )
    plt.close(fig)

    # ============================================================
    # 2. LICZBA BŁĘDÓW NIEWYKRYTYCH PRZEZ CRC
    # Słupki + tabela z dokładną liczbą błędów
    # ============================================================

    fig = plt.figure(figsize=(19, 9))
    gs = fig.add_gridspec(
        2, len(crc_types),
        height_ratios=[3.8, 1.8],
        hspace=0.35,
        wspace=0.28
    )

    for index, crc_type in enumerate(crc_types):
        ax = fig.add_subplot(gs[0, index])
        table_ax = fig.add_subplot(gs[1, index])

        rysuj_slupki(
            ax,
            results,
            crc_type,
            error_probs,
            data_sizes,
            "crc_undetected"
        )

        ax.set_title(crc_label(crc_type))
        ax.set_ylabel("Liczba niewykrytych uszkodzeń")
        ax.set_ylim(bottom=0)

        table_data = []
        row_labels = []

        for error_probability in error_probs:
            selected = pobierz_wyniki(
                results, crc_type, error_probability
            )

            table_data.append([
                str(r["crc_undetected"]) for r in selected
            ])
            row_labels.append(f"BER {error_probability}")

        dodaj_tabele(
            table_ax,
            [f"{size} B" for size in data_sizes],
            row_labels,
            table_data,
            font_size=8.5,
            scale_y=1.45
        )

    fig.suptitle(
    "Uszkodzenia niewykryte przez samo CRC - kanał BSC "
    f"({NUMBER_OF_TESTS} prób na konfigurację)",
    fontsize=15
    )
    fig.subplots_adjust(top=0.90, bottom=0.06)
    fig.savefig(
        CHARTS_DIR / "niewykryte_bledy_crc.png",
        dpi=150,
        bbox_inches="tight"
    )
    plt.close(fig)

    # ============================================================
    # 3. ODSETEK RAMEK USZKODZONYCH PRZEZ BSC
    # Słupki + tabela z dokładnym procentem uszkodzeń
    # ============================================================

    fig = plt.figure(figsize=(19, 9))
    gs = fig.add_gridspec(
        2, len(crc_types),
        height_ratios=[3.8, 1.8],
        hspace=0.35,
        wspace=0.28
    )

    for index, crc_type in enumerate(crc_types):
        ax = fig.add_subplot(gs[0, index])
        table_ax = fig.add_subplot(gs[1, index])

        rysuj_slupki(
            ax,
            results,
            crc_type,
            error_probs,
            data_sizes,
            "damaged_rate"
        )

        ax.set_title(crc_label(crc_type))
        ax.set_ylabel("Uszkodzone ramki [%]")
        ax.set_ylim(0, 105)

        table_data = []
        row_labels = []

        for error_probability in error_probs:
            selected = pobierz_wyniki(
                results, crc_type, error_probability
            )

            table_data.append([
                format_value(r["damaged_rate"], 2) + "%"
                for r in selected
            ])
            row_labels.append(f"BER {error_probability}")

        dodaj_tabele(
            table_ax,
            [f"{size} B" for size in data_sizes],
            row_labels,
            table_data,
            font_size=8.5,
            scale_y=1.45
        )

    fig.suptitle(
        "Odsetek ramek uszkodzonych przez kanał BSC",
        fontsize=15
    )
    fig.subplots_adjust(top=0.90, bottom=0.06)
    fig.savefig(
        CHARTS_DIR / "uszkodzone_ramki_crc.png",
        dpi=150,
        bbox_inches="tight"
    )
    plt.close(fig)

    # ============================================================
    # 4. STABILIZACJA WYNIKÓW CRC
    # Linie zostają - pokazują zmiany przy rosnącej liczbie prób
    # Pod każdym wykresem tabela z wynikami co 1000 prób
    # ============================================================

    fig = plt.figure(figsize=(18, 12))
    gs = fig.add_gridspec(
        2, 2,
        height_ratios=[3.2, 3.4],
        hspace=0.20,
        wspace=0.35
    )

    ax_effectiveness = fig.add_subplot(gs[0, 0])
    ax_missed = fig.add_subplot(gs[0, 1])

    table_effectiveness_ax = fig.add_subplot(gs[1, 0])
    table_missed_ax = fig.add_subplot(gs[1, 1])

    attempts = sorted(set(
        r["number_of_tests"] for r in convergence_results
    ))

    # Wiersze tabel to liczby prób, kolumny to rodzaje CRC
    effectiveness_by_crc = {}
    missed_by_crc = {}

    for crc_type in crc_types:
        selected = sorted(
            (
                r for r in convergence_results
                if r["crc_type"] == crc_type
            ),
            key=lambda r: r["number_of_tests"]
        )

        x_values = [r["number_of_tests"] for r in selected]
        effectiveness = [
            r["crc_detection_rate"] for r in selected
        ]
        missed_rate = [
            r["crc_miss_rate"] for r in selected
        ]

        effectiveness_by_crc[crc_type] = {
            r["number_of_tests"]: r["crc_detection_rate"]
            for r in selected
        }
        missed_by_crc[crc_type] = {
            r["number_of_tests"]: r["crc_miss_rate"]
            for r in selected
        }

        ax_effectiveness.plot(
            x_values,
            effectiveness,
            label=crc_label(crc_type),
            **CRC_STYLES[crc_type]
        )

        ax_missed.plot(
            x_values,
            missed_rate,
            label=crc_label(crc_type),
            **CRC_STYLES[crc_type]
        )

    ax_effectiveness.set_title("Skuteczność wykrywania uszkodzeń")
    ax_effectiveness.set_ylabel("Skuteczność CRC [%]")

    ax_missed.set_title("Odsetek niewykrytych uszkodzeń")
    ax_missed.set_ylabel("Niewykryte przez CRC [%]")
    ax_missed.set_ylim(bottom=0)

    for ax in [ax_effectiveness, ax_missed]:
        ax.set_xlabel("Liczba prób")
        ax.set_xticks(attempts)
        ax.tick_params(axis="x", rotation=45)
        ax.grid(True, linestyle="--", alpha=0.5)
        ax.legend()

    effectiveness_table = []
    missed_table = []

    for number_of_tests in attempts:
        effectiveness_table.append([
            format_value(
                effectiveness_by_crc[crc_type].get(
                    number_of_tests, float("nan")
                ),
                4
            ) + "%"
            for crc_type in crc_types
        ])

        missed_table.append([
            format_value(
                missed_by_crc[crc_type].get(
                    number_of_tests, float("nan")
                ),
                4
            ) + "%"
            for crc_type in crc_types
        ])

    row_labels = [str(n) for n in attempts]
    col_labels = [crc_label(c) for c in crc_types]

    dodaj_tabele(
        table_effectiveness_ax,
        col_labels,
        row_labels,
        effectiveness_table,
        font_size=9,
        scale_y=1.5
    )

    dodaj_tabele(
        table_missed_ax,
        col_labels,
        row_labels,
        missed_table,
        font_size=9,
        scale_y=1.5
    )

    fig.suptitle(
        "Stabilizacja wyników CRC - payload 512 B, BER = 0.001",
        fontsize=15
    )
    fig.subplots_adjust(top=0.94, bottom=0.04)
    fig.savefig(
        CHARTS_DIR / "stabilizacja_crc.png",
        dpi=150,
        bbox_inches="tight"
    )
    plt.close(fig)

    print("\n========================================")
    print("ZAPISANO 4 WYKRESY Z TABELAMI")
    print("Folder:", CHARTS_DIR)
    print("- skutecznosc_crc.png")
    print("- niewykryte_bledy_crc.png")
    print("- uszkodzone_ramki_crc.png")
    print("- stabilizacja_crc.png")
    print("========================================")

def generuj_wykres_male_ladunki(small_results):
    if not small_results:
        return

    crc_types = list(dict.fromkeys(r["crc_type"] for r in small_results))
    sizes = sorted(set(r["data_size"] for r in small_results))
    ber_list = sorted(set(r["error_probability"] for r in small_results))

    # Wybieramy wyższy BER (np. 0.01 lub ostatni dostępny) do słupków uszkodzeń
    target_ber = 0.01 if 0.01 in ber_list else ber_list[-1]

    fig = plt.figure(figsize=(17, 9))
    gs = fig.add_gridspec(
        2, 2,
        height_ratios=[3.6, 1.9],
        hspace=0.35,
        wspace=0.28
    )

    ax_narzut = fig.add_subplot(gs[0, 0])
    ax_uszkodzone = fig.add_subplot(gs[0, 1])
    ax_tab_narzut = fig.add_subplot(gs[1, 0])
    ax_tab_uszkodzone = fig.add_subplot(gs[1, 1])

    positions = list(range(len(sizes)))
    width = 0.24

    # Lewy wykres: narzut CRC [% długości całej ramki]
    for idx, crc_type in enumerate(crc_types):
        vals = [
            next(
                r["crc_overhead_frame"]
                for r in small_results
                if r["crc_type"] == crc_type
                and r["data_size"] == s
                and r["error_probability"] == target_ber
            )
            for s in sizes
        ]
        offsets = [p + (idx - (len(crc_types) - 1) / 2) * width for p in positions]
        ax_narzut.bar(
            offsets,
            vals,
            width=width,
            color=CRC_STYLES[crc_type]["color"],
            label=crc_label(crc_type)
        )

    ax_narzut.set_title(f"Udział CRC w całkowitej długości ramki (BER = {target_ber})")
    ax_narzut.set_xlabel("Długość ładunku [bajty]")
    ax_narzut.set_ylabel("Narzut CRC / ramka [%]")
    ax_narzut.set_xticks(positions)
    ax_narzut.set_xticklabels([f"{s} B" for s in sizes])
    ax_narzut.set_ylim(0, max(50, 1.15))
    ax_narzut.grid(axis="y", linestyle="--", alpha=0.4)
    ax_narzut.set_axisbelow(True)
    ax_narzut.legend(fontsize=9)

    # Prawy wykres: odsetek uszkodzonych ramek dla wszystkich badanych BER
    ber_positions = list(range(len(sizes)))
    ber_width = 0.12
    total_bars = len(crc_types) * len(ber_list)

    bar_idx = 0
    for crc_type in crc_types:
        for b_idx, ber in enumerate(ber_list):
            vals = [
                next(
                    r["damaged_rate"]
                    for r in small_results
                    if r["crc_type"] == crc_type
                    and r["data_size"] == s
                    and r["error_probability"] == ber
                )
                for s in sizes
            ]
            shift = (bar_idx - (total_bars - 1) / 2) * ber_width
            ax_uszkodzone.bar(
                [p + shift for p in ber_positions],
                vals,
                width=ber_width,
                color=BER_COLORS[b_idx % len(BER_COLORS)],
                alpha=0.65 + 0.35 * (crc_types.index(crc_type) / max(1, len(crc_types) - 1)),
                label=f"{crc_label(crc_type)}, BER={ber}"
            )
            bar_idx += 1

    ax_uszkodzone.set_title("Odsetek ramek uszkodzonych w kanale BSC")
    ax_uszkodzone.set_xlabel("Długość ładunku [bajty]")
    ax_uszkodzone.set_ylabel("Uszkodzone ramki [%]")
    ax_uszkodzone.set_xticks(ber_positions)
    ax_uszkodzone.set_xticklabels([f"{s} B" for s in sizes])
    ax_uszkodzone.set_ylim(0, 105)
    ax_uszkodzone.grid(axis="y", linestyle="--", alpha=0.4)
    ax_uszkodzone.set_axisbelow(True)
    ax_uszkodzone.legend(fontsize=7.5, ncol=2)

    # Tabela lewa: narzut CRC / ramka oraz długość ramki
    col_labels = [f"{s} B" for s in sizes]
    row_labels_narzut = [crc_label(c) for c in crc_types]
    table_narzut = [
        [
            f"{next(r['crc_overhead_frame'] for r in small_results if r['crc_type'] == c and r['data_size'] == s and r['error_probability'] == target_ber):.2f}%"
            for s in sizes
        ]
        for c in crc_types
    ]
    dodaj_tabele(
        ax_tab_narzut,
        col_labels,
        row_labels_narzut,
        table_narzut,
        font_size=8.5,
        scale_y=1.45
    )

    # Tabela prawa: odsetek uszkodzonych ramek dla wybranego BER
    row_labels_uszk = [f"{crc_label(c)} (BER={target_ber})" for c in crc_types]
    table_uszk = [
        [
            f"{next(r['damaged_rate'] for r in small_results if r['crc_type'] == c and r['data_size'] == s and r['error_probability'] == target_ber):.2f}%"
            for s in sizes
        ]
        for c in crc_types
    ]
    dodaj_tabele(
        ax_tab_uszkodzone,
        col_labels,
        row_labels_uszk,
        table_uszk,
        font_size=8.5,
        scale_y=1.45
    )

    fig.suptitle(
        "Analiza niepełnej ramki końcowej (małe ładunki: 1 B, 32 B, 100 B)",
        fontsize=15
    )
    fig.subplots_adjust(top=0.90, bottom=0.06)
    fig.savefig(
        CHARTS_DIR / "ostatnia_ramka_crc.png",
        dpi=150,
        bbox_inches="tight"
    )
    plt.close(fig)

if __name__ == "__main__":
    random.seed(RANDOM_SEED)

    # Uruchamiamy wszystkie kombinacje testów CRC
    results = run_all_tests()

    # Uruchamiamy eksperyment z rosnącą liczbą prób
    convergence_results = run_convergence_tests()

    # Generujemy wykresy i tabele z tych samych wyników
    generuj_wykresy(results, convergence_results)

    #small_results = run_small_payload_tests()
    #generuj_wykres_male_ladunki(small_results)