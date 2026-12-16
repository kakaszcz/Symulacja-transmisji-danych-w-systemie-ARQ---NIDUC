
"""Jednorazowa poprawka gotowych wykresow. Nie uruchamia symulacji.
Uruchom w katalogu ARQ: python3 tests/plots/popraw_wykresy.py
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# Bazujemy na wynikach odczytanych z tabel w ARQ(5).zip.
# Kazda konfiguracja ARQ: 10 transmisji * 64 ramki = 640 ramek.
BER_VALUES = (0.0001, 0.001)
N_FRAMES = 640
N_RUNS = 10

PROTOCOLS = (
    ("Stop-and-Wait", "tab:blue"),
    ("Go-Back-N", "tab:orange"),
    ("Selective Repeat", "tab:green"),
)

# Histogramy BEZ Hamminga:
# klucz = liczba retransmisji jednej ramki,
# wartosc = liczba ramek z taka liczba retransmisji.
HISTOGRAMS = {
    0.0001: [
        {0: 558, 1: 76, 2: 5, 3: 1},
        {0: 479, 1: 115, 2: 28, 3: 16, 4: 2},
        {0: 563, 1: 68, 2: 7, 3: 2},
    ],
    0.001: [
        {
            0: 219, 1: 124, 2: 110, 3: 57,
            4: 39, 5: 16, 6: 20, 7: 23,
            8: 7, 9: 7, 10: 4, 11: 2,
            12: 3, 13: 4, 14: 2, 15: 2,
            19: 1
        },
        {
            0: 31, 1: 44, 2: 40, 3: 59,
            4: 58, 5: 51, 6: 51, 7: 61,
            8: 63, 9: 33, 10: 44, 11: 26,
            12: 19, 13: 14, 14: 14, 15: 9,
            16: 7, 17: 7, 19: 1, 21: 1,
            22: 3, 23: 2, 24: 1, 25: 1
        },
        {
            0: 200, 1: 130, 2: 105, 3: 64,
            4: 44, 5: 39, 6: 14, 7: 10,
            8: 9, 9: 7, 10: 7, 11: 4,
            12: 2, 13: 2, 14: 2, 16: 1
        },
    ],
}

# Z Hammingiem:
# liczba retransmisji w 10 transmisjach pliku.
WITH_HAMMING_RETRIES = {
    0.0001: [0, 0, 0],
    0.001: [7, 18, 7],
}

# Liczba roznych ramek wymagajacych retransmisji.
WITH_HAMMING_FRAMES = {
    0.0001: [0, 0, 0],
    0.001: [7, 18, 7],
}

# CRC-16: procent ramek uszkodzonych przez BSC.
# Dlugosci payloadu: 128, 512 i 1024 B.
# Dane odczytane z oryginalnego wykresu.
CRC_DAMAGED = {
    0.0001: [10.24, 34.12, 56.50],
    0.001: [65.92, 98.41, 99.98],
    0.01: [100.00, 100.00, 100.00],
    0.05: [100.00, 100.00, 100.00],
}

ROOT = Path(__file__).resolve().parent.parent / "charts"
ARQ_DIR = ROOT / "arq"


def format_ber(ber):
    return f"{ber:g}"


def total_retries(hist):
    return sum(
        retries * count
        for retries, count in hist.items()
    )


def percent_frames(hist):
    return (
        (N_FRAMES - hist.get(0, 0))
        * 100 / N_FRAMES
    )


def table(ax, headers, rows, values,
          font_size=9, height=1.5):

    ax.axis("off")

    t = ax.table(
        cellText=values,
        colLabels=headers,
        rowLabels=rows,
        loc="center",
        cellLoc="center",
        rowLoc="center"
    )

    t.auto_set_font_size(False)
    t.set_fontsize(font_size)
    t.scale(1, height)

    for (r, c), cell in t.get_celld().items():
        cell.set_edgecolor("#C9D1D9")
        cell.set_linewidth(0.6)

        if r == 0:
            cell.set_facecolor("#DCE7F3")
            cell.set_text_props(weight="bold")
        elif r % 2 == 0:
            cell.set_facecolor("#F2F5F9")

        if c == -1:
            cell.set_text_props(weight="bold")


def save(fig, path):
    path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    fig.savefig(
        path,
        dpi=150,
        bbox_inches="tight"
    )

    plt.close(fig)
    print("Zapisano:", path)


# ============================================
# 1. POROWNANIE PROTOKOLOW ARQ
# Bez BER = 0
# ============================================

def plot_protocols():
    fig = plt.figure(figsize=(16, 8))

    grid = fig.add_gridspec(
        2, 2,
        height_ratios=[3.5, 1.3],
        hspace=0.42,
        wspace=0.30
    )

    for column, hamming in enumerate((False, True)):
        ax = fig.add_subplot(grid[0, column])
        tab = fig.add_subplot(grid[1, column])

        rows = []
        xs = range(len(BER_VALUES))
        width = 0.25

        for i, (name, color) in enumerate(PROTOCOLS):
            numbers = [
                (
                    WITH_HAMMING_RETRIES[ber][i]
                    if hamming
                    else total_retries(HISTOGRAMS[ber][i])
                ) / N_RUNS
                for ber in BER_VALUES
            ]

            ax.bar(
                [x + (i - 1) * width for x in xs],
                numbers,
                width=width,
                label=name,
                color=color
            )

            rows.append([
                f"{v:.2f}" for v in numbers
            ])

        ax.set_title(
            "Z Hammingiem"
            if hamming else "Bez Hamminga"
        )

        ax.set_xlabel("BER")
        ax.set_ylabel(
            "Średnia liczba retransmisji na plik"
        )

        ax.set_xticks(
            list(xs),
            [format_ber(b) for b in BER_VALUES]
        )

        ax.set_ylim(bottom=0)
        ax.grid(
            axis="y",
            alpha=0.3,
            linestyle="--"
        )
        ax.set_axisbelow(True)
        ax.legend(fontsize=9)

        table(
            tab,
            [
                f"BER {format_ber(b)}"
                for b in BER_VALUES
            ],
            [name for name, _ in PROTOCOLS],
            rows
        )

    fig.suptitle(
        "Porównanie średniej liczby retransmisji – protokoły ARQ",
        fontsize=15
    )

    fig.subplots_adjust(
        top=0.88,
        bottom=0.07
    )

    save(
        fig,
        ARQ_DIR
        / "protokoly"
        / "porownanie_protokolow.png"
    )


# ============================================
# 2. WPLYW HAMMINGA
# Bez BER = 0
# ============================================

def plot_hamming():
    fig = plt.figure(figsize=(19, 8))

    grid = fig.add_gridspec(
        2, 3,
        height_ratios=[3.5, 1.3],
        hspace=0.42,
        wspace=0.38
    )

    for i, (name, _) in enumerate(PROTOCOLS):
        ax = fig.add_subplot(grid[0, i])
        tab = fig.add_subplot(grid[1, i])

        without = [
            percent_frames(HISTOGRAMS[b][i])
            for b in BER_VALUES
        ]

        with_h = [
            WITH_HAMMING_FRAMES[b][i]
            * 100 / N_FRAMES
            for b in BER_VALUES
        ]

        xs = range(len(BER_VALUES))

        ax.bar(
            [x - 0.175 for x in xs],
            without,
            0.35,
            label="Bez Hamminga",
            color="tab:red"
        )

        ax.bar(
            [x + 0.175 for x in xs],
            with_h,
            0.35,
            label="Z Hammingiem",
            color="tab:green"
        )

        ax.set_title(name)
        ax.set_xlabel("BER")
        ax.set_ylabel("Ramki retransmitowane [%]")

        ax.set_xticks(
            list(xs),
            [format_ber(b) for b in BER_VALUES]
        )

        ax.set_ylim(0, 105)

        ax.grid(
            axis="y",
            alpha=0.3,
            linestyle="--"
        )

        ax.set_axisbelow(True)
        ax.legend(fontsize=9)

        table(
            tab,
            [
                f"BER {format_ber(b)}"
                for b in BER_VALUES
            ],
            ["Bez Hamminga", "Z Hammingiem"],
            [
                [f"{v:.2f}%" for v in without],
                [f"{v:.2f}%" for v in with_h]
            ],
            font_size=8.5
        )

    fig.suptitle(
        "Wpływ kodowania Hamminga na retransmisje ARQ",
        fontsize=15
    )

    fig.subplots_adjust(
        top=0.88,
        bottom=0.07
    )

    save(
        fig,
        ARQ_DIR
        / "hamming"
        / "wplyw_hamminga.png"
    )


# ============================================
# 3. ROZKLAD RETRANSMISJI
# Bez BER = 0
# Dodana LACZNA liczba retransmisji
# Tabele zostaja bez usuwania danych
# ============================================

def plot_histograms():
    directory = ARQ_DIR / "retransmisje"

    old = (
        directory
        / "rozklad_retransmisji_ber_0_0000.png"
    )

    if old.exists():
        old.unlink()
        print("Usunięto zbędny wykres:", old)

    for ber in BER_VALUES:
        hists = HISTOGRAMS[ber]

        max_x = max(
            5,
            max(max(h) for h in hists)
        )

        categories = list(range(max_x + 1))

        max_y = (
            max(max(h.values()) for h in hists)
            * 1.10
        )

        fig_width = min(
            28,
            max(
                17,
                6 + len(categories) * 0.55
            )
        )

        fig = plt.figure(
            figsize=(fig_width, 16)
        )

        grid = fig.add_gridspec(
            6, 1,
            height_ratios=[
                3.2, 0.85,
                3.2, 0.85,
                3.2, 0.85
            ],
            hspace=0.72
        )

        for i, (name, color) in enumerate(PROTOCOLS):
            ax = fig.add_subplot(grid[i * 2])
            tab = fig.add_subplot(grid[i * 2 + 1])

            hist = hists[i]

            counts = [
                hist.get(k, 0)
                for k in categories
            ]

            assert sum(counts) == N_FRAMES

            total = total_retries(hist)

            ax.bar(
                categories,
                counts,
                width=0.75,
                color=color
            )

            ax.set_title(
                f"{name} | Łącznie retransmisji: {total} "
                f"(w {N_RUNS} transmisjach pliku)",
                fontsize=12
            )

            ax.set_xlabel(
                "Liczba retransmisji jednej ramki"
            )

            ax.set_ylabel("Liczba ramek")

            ax.set_xticks(categories)
            ax.set_ylim(0, max_y)

            ax.grid(
                axis="y",
                linestyle="--",
                alpha=0.3
            )

            ax.set_axisbelow(True)

            if len(categories) <= 15:
                font = 9
            elif len(categories) <= 25:
                font = 8
            else:
                font = 7

            table(
                tab,
                [str(k) for k in categories],
                ["Ramki"],
                [[str(c) for c in counts]],
                font_size=font
            )

        fig.suptitle(
            "Rozkład retransmisji – BSC, "
            f"BER = {format_ber(ber)}, "
            "bez Hamminga\n"
            f"{N_RUNS} transmisji pliku na protokół",
            fontsize=15,
            y=0.985
        )

        fig.subplots_adjust(
            top=0.91,
            bottom=0.05,
            left=0.07,
            right=0.985
        )

        filename = (
            f"rozklad_retransmisji_ber_{ber:.4f}"
            .replace(".", "_")
            + ".png"
        )

        save(
            fig,
            directory / filename
        )


# ============================================
# 4. USZKODZONE RAMKI BSC
# Tylko CRC-16 zamiast CRC-8/16/32
# ============================================

def plot_crc_damaged():
    fig = plt.figure(figsize=(11, 8))

    grid = fig.add_gridspec(
        2, 1,
        height_ratios=[3.8, 1.6],
        hspace=0.36
    )

    ax = fig.add_subplot(grid[0])
    tab = fig.add_subplot(grid[1])

    payloads = [128, 512, 1024]
    xs = list(range(len(payloads)))
    bers = list(CRC_DAMAGED)
    width = 0.18

    for i, ber in enumerate(bers):
        shift = (
            i - (len(bers) - 1) / 2
        ) * width

        ax.bar(
            [x + shift for x in xs],
            CRC_DAMAGED[ber],
            width,
            label=f"BER = {format_ber(ber)}"
        )

    ax.set_xticks(
        xs,
        [str(s) for s in payloads]
    )

    ax.set_xlabel(
        "Długość payloadu [bajty]"
    )

    ax.set_ylabel(
        "Uszkodzone ramki [%]"
    )

    ax.set_ylim(0, 105)

    ax.set_title(
        "CRC-16 (wariant używany w testach ARQ)"
    )

    ax.grid(
        axis="y",
        linestyle="--",
        alpha=0.3
    )

    ax.set_axisbelow(True)
    ax.legend(fontsize=9)

    table(
        tab,
        [f"{s} B" for s in payloads],
        [
            f"BER {format_ber(b)}"
            for b in bers
        ],
        [
            [
                f"{v:.2f}%"
                for v in CRC_DAMAGED[b]
            ]
            for b in bers
        ]
    )

    fig.suptitle(
        "Odsetek ramek uszkodzonych przez kanał BSC\n"
        "Wpływ BER i długości ramki (CRC-16)",
        fontsize=15
    )

    fig.subplots_adjust(
        top=0.87,
        bottom=0.07
    )

    save(
        fig,
        ROOT
        / "crc"
        / "uszkodzone_ramki_crc.png"
    )


# ============================================
# URUCHOMIENIE WSZYSTKICH POPRAWEK
# ============================================

def main():
    for ber, hists in HISTOGRAMS.items():
        for hist in hists:
            assert sum(hist.values()) == N_FRAMES

    plot_protocols()
    plot_hamming()
    plot_histograms()
    plot_crc_damaged()

    print(
        "\nGOTOWE. Poprawiono 5 PNG "
        "bez wykonywania symulacji."
    )

    print(
        "BER = 0 pozostawiono na wykresach "
        "czasu i przepustowości."
    )


if __name__ == "__main__":
    main()
