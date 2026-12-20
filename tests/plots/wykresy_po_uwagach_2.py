
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
CHARTS = ROOT / "tests" / "charts"

NAMES = ["Stop-and-Wait", "Go-Back-N", "Selective Repeat"]


def save(fig, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=180, bbox_inches="tight")
    plt.close(fig)
    print("Zapisano:", path)


def draw_bars(ax, without, with_hamming, title, ylabel, limit):
    x = np.arange(3)
    width = 0.35

    ax.bar(
        x - width / 2,
        without,
        width,
        color="tab:blue",
        label="Bez Hamminga",
    )
    ax.bar(
        x + width / 2,
        with_hamming,
        width,
        color="tab:orange",
        label="Z Hammingiem",
    )

    ax.set_xticks(x, NAMES)
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.set_ylim(0, limit)
    ax.grid(axis="y", alpha=0.3, linestyle="--")
    ax.set_axisbelow(True)


def add_table(ax, without, with_hamming, unit):
    ax.axis("off")

    if unit == "ms":
        fmt = lambda x: f"{x:.3f} ms"
    else:
        fmt = lambda x: f"{x:.4f} Mb/s"

    table = ax.table(
        cellText=[
            [fmt(x) for x in without],
            [fmt(x) for x in with_hamming],
        ],
        colLabels=NAMES,
        rowLabels=["Bez Hamminga", "Z Hammingiem"],
        loc="center",
        cellLoc="center",
    )
    table.auto_set_font_size(False)
    table.set_fontsize(9)
    table.scale(1, 1.25)


def legend(fig):
    fig.legend(
        ["Bez Hamminga", "Z Hammingiem"],
        loc="upper center",
        ncol=2,
        frameon=False,
        bbox_to_anchor=(0.5, 1.015),
    )


# 1. BSC - przepustowosc uzyteczna

BSC = {
    0.0: (
        [0.0920, 0.2849, 0.2849],
        [0.0834, 0.2184, 0.2184],
    ),
    0.0001: (
        [0.0788, 0.2129, 0.2246],
        [0.0834, 0.2184, 0.2184],
    ),
    0.001: (
        [0.0257, 0.0398, 0.0615],
        [0.0824, 0.2134, 0.2143],
    ),
}

fig = plt.figure(figsize=(13, 13.3))
grid = fig.add_gridspec(
    6, 1,
    height_ratios=[3, 0.8, 3, 0.8, 3, 0.8],
    hspace=0.45,
)

for i, (ber, (without, with_hamming)) in enumerate(BSC.items()):
    ax = fig.add_subplot(grid[2 * i])
    table_ax = fig.add_subplot(grid[2 * i + 1])

    draw_bars(
        ax,
        without,
        with_hamming,
        f"BSC - BER = {ber:g}",
        "Goodput [Mb/s]",
        0.33,
    )
    add_table(table_ax, without, with_hamming, "Mb/s")

fig.suptitle(
    "BSC - przepustowosc uzyteczna",
    fontsize=15,
    fontweight="bold",
    y=1.05,
)
legend(fig)
fig.subplots_adjust(top=0.914, bottom=0.054)

save(
    fig,
    CHARTS / "arq" / "wydajnosc" / "bsc_przepustowosc.png",
)


# 2. Gilbert-Elliott - czas i przepustowosc

GE = {
    "czas_transmisji": (
        "Sredni czas transmisji",
        "Czas transmisji [ms]",
        "ms",
        [1220.506, 575.026, 458.103],
        [1112.334, 510.745, 426.862],
        1400,
    ),
    "przepustowosc": (
        "Przepustowosc uzyteczna",
        "Goodput [Mb/s]",
        "Mb/s",
        [0.0537, 0.1140, 0.1431],
        [0.0589, 0.1283, 0.1535],
        0.18,
    ),
}

for filename, (title, ylabel, unit, without, with_hamming, limit) in GE.items():
    fig = plt.figure(figsize=(12.5, 6.6))
    grid = fig.add_gridspec(
        2, 1,
        height_ratios=[3.5, 1],
        hspace=0.36,
    )

    ax = fig.add_subplot(grid[0])
    table_ax = fig.add_subplot(grid[1])

    draw_bars(
        ax,
        without,
        with_hamming,
        "Gilbert-Elliott - sredni BER ok. 0.000991",
        ylabel,
        limit,
    )
    add_table(table_ax, without, with_hamming, unit)

    fig.suptitle(
        f"Gilbert-Elliott - {title}",
        fontsize=15,
        fontweight="bold",
        y=1.06,
    )
    legend(fig)
    fig.subplots_adjust(top=0.85, bottom=0.08)

    save(
        fig,
        CHARTS / "arq" / "wydajnosc"
        / f"gilbert_elliott_{filename}.png",
    )


# 3. Hamming - procent ramek wymagajacych retransmisji

WITHOUT = [
    [12.81, 65.78],
    [25.16, 95.16],
    [12.03, 68.75],
]

WITH = [
    [0.00, 1.09],
    [0.00, 2.81],
    [0.00, 1.09],
]

fig = plt.figure(figsize=(16, 6.5))
grid = fig.add_gridspec(
    2, 3,
    height_ratios=[3.5, 1.2],
    hspace=0.34,
    wspace=0.31,
)

for i, name in enumerate(NAMES):
    ax = fig.add_subplot(grid[0, i])
    table_ax = fig.add_subplot(grid[1, i])
    table_ax.axis("off")

    x = np.arange(2)
    width = 0.33

    ax.bar(x - width / 2, WITHOUT[i], width, color="tab:blue")
    ax.bar(x + width / 2, WITH[i], width, color="tab:orange")

    ax.set_title(name)
    ax.set_xticks(x, ["0.0001", "0.001"])
    ax.set_xlabel("BER")
    ax.set_ylabel("Ramki z retransmisja [%]")
    ax.set_ylim(0, 110)
    ax.grid(axis="y", alpha=0.3, linestyle="--")
    ax.set_axisbelow(True)

    table = table_ax.table(
        cellText=[
            [f"{x:.2f}%" for x in WITHOUT[i]],
            [f"{x:.2f}%" for x in WITH[i]],
        ],
        rowLabels=["Bez Hamminga", "Z Hammingiem"],
        colLabels=["BER 0.0001", "BER 0.001"],
        loc="center",
        cellLoc="center",
    )
    table.auto_set_font_size(False)
    table.set_fontsize(9)
    table.scale(1, 1.35)

fig.suptitle(
    "Wplyw kodowania Hamminga SECDED (8,4) na retransmisje",
    fontsize=15,
    fontweight="bold",
    y=1.038,
)
legend(fig)
fig.subplots_adjust(top=0.83, bottom=0.10)

save(
    fig,
    CHARTS / "arq" / "hamming" / "wplyw_hamminga.png",
)

print("Gotowe: wygenerowano 4 pozostale wykresy.")
