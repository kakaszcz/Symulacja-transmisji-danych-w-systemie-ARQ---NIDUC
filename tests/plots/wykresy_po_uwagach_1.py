
from pathlib import Path
import sys
import csv
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
CHARTS = ROOT / "tests" / "charts"

for folder in [
    "crc",
    "arq/protokoly",
    "arq/wydajnosc",
]:
    (CHARTS / folder).mkdir(parents=True, exist_ok=True)

BER_VALUES = [0.0001, 0.001, 0.01, 0.05]
SIZES = [128, 512, 1024]
CRC_NAMES = ["CRC-8", "CRC-16", "CRC-32"]
PROTOCOLS = ["Stop-and-Wait", "Go-Back-N", "Selective Repeat"]

# Wyniki z tabel poprzedniego sprawozdania.
# CRC: skutecznosc zaokraglona do 0,001 punktu procentowego.
# To nie jest ponowne wykonanie testu.
CRC_SUCCESS = {
    0.0001: [
        [99.927, 99.872, 99.759],
        [100, 100, 100],
        [100, 100, 100],
    ],
    0.001: [
        [99.786, 99.578, 99.614],
        [100, 99.996, 100],
        [100, 100, 100],
    ],
    0.01: [
        [99.576, 99.565, 99.644],
        [99.999, 99.999, 99.999],
        [100, 100, 100],
    ],
    0.05: [
        [99.625, 99.589, 99.625],
        [99.997, 100, 99.997],
        [100, 100, 100],
    ],
}

CRC_COUNTS = {
    "CRC-8": [
        [6, 35, 108],
        [113, 332, 309],
        [339, 348, 285],
        [300, 329, 300],
    ],
    "CRC-16": [
        [0, 0, 0],
        [0, 3, 0],
        [1, 1, 1],
        [2, 0, 2],
    ],
    "CRC-32": [
        [0, 0, 0],
        [0, 0, 0],
        [0, 0, 0],
        [0, 0, 0],
    ],
}


def save(fig, path):
    fig.savefig(path, dpi=180, bbox_inches="tight")
    plt.close(fig)
    print("Zapisano:", path)


# 1. CRC: 100% - skutecznosc wykrywania

fig = plt.figure(figsize=(14, 11))
grid = fig.add_gridspec(
    4, 2,
    height_ratios=[3, 1.15, 3, 1.15],
    hspace=0.53,
    wspace=0.31,
)

colors = ["tab:blue", "tab:orange", "tab:green"]

for i, ber in enumerate(BER_VALUES):
    ax = fig.add_subplot(grid[(i // 2) * 2, i % 2])
    table_ax = fig.add_subplot(grid[(i // 2) * 2 + 1, i % 2])
    table_ax.axis("off")

    rows = []

    for j, name in enumerate(CRC_NAMES):
        values = np.maximum(
            0,
            np.array([100 - x for x in CRC_SUCCESS[ber][j]]),
        )

        ax.plot(
            SIZES,
            values,
            linestyle="None",
            marker=["o", "s", "^"][j],
            markersize=9,
            markeredgewidth=1.8,
            color=colors[j],
            markerfacecolor="none" if j == 1 else colors[j],
            label=name,
        )

        rows.append([f"{x:.3f}%" for x in values])

    ax.set_title(f"BER = {ber:g}")
    ax.set_xticks(SIZES)
    ax.set_xlabel("Dlugosc ladunku [B]")
    ax.set_ylabel("Niewykryte przez CRC [%]")

    # Symlog pokazuje takze zera i bardzo male wartosci.
    
# Skala nieliniowa, ale etykiety czytelne i procentowe
    ax.set_yscale("symlog", linthresh=0.0005)
    ax.set_ylim(-0.0001, 0.65)

# Zamiast 10^-3 itd. pokazujemy zwykle procenty
    ax.set_yticks([0, 0.001, 0.01, 0.1, 0.5])
    ax.set_yticklabels([
        "0%",
        "0,001%",
        "0,01%",
        "0,1%",
        "0,5%",
    ])

# Usuwamy drobne oznaczenia logarytmiczne
    ax.minorticks_off()

# Widoczna linia zera
    ax.axhline(0, color="gray", linewidth=1)

    ax.grid(axis="y", alpha=0.3, linestyle="--")
    ax.set_axisbelow(True)


    tab = table_ax.table(
        cellText=rows,
        rowLabels=CRC_NAMES,
        colLabels=[f"{x} B" for x in SIZES],
        loc="center",
        cellLoc="center",
    )
    tab.auto_set_font_size(False)
    tab.set_fontsize(9)
    tab.scale(1, 1.3)

fig.suptitle(
    "Odsetek uszkodzen niewykrytych przez CRC: 100% - skutecznosc",
    fontsize=15,
    fontweight="bold",
    y=0.995,
)

fig.legend(
    CRC_NAMES,
    loc="upper center",
    bbox_to_anchor=(0.5, 0.96),
    ncol=3,
    frameon=False,
)

fig.text(
    0.5, 0.015,
    "Os Y: skala symetryczno-logarytmiczna. "
    "Zero oznacza brak zaobserwowanych niewykryc.",
    ha="center",
    fontsize=9,
)
fig.subplots_adjust(top=0.91, bottom=0.07)

save(fig, CHARTS / "crc" / "odsetek_niewykrytych_crc.png")


# 2. CRC: liczba niewykrytych uszkodzen

fig = plt.figure(figsize=(17, 6.6))
grid = fig.add_gridspec(
    2, 3,
    height_ratios=[3.5, 1.4],
    wspace=0.36,
    hspace=0.38,
)

for i, name in enumerate(CRC_NAMES):
    ax = fig.add_subplot(grid[0, i])
    table_ax = fig.add_subplot(grid[1, i])
    table_ax.axis("off")

    values = np.array(CRC_COUNTS[name])
    x = np.arange(3)
    width = 0.2

    for j, ber in enumerate(BER_VALUES):
        ax.bar(
            x + (j - 1.5) * width,
            values[j],
            width,
            label=f"BER = {ber:g}",
        )

    ax.set_xticks(x, [str(s) for s in SIZES])
    ax.set_xlabel("Dlugosc ladunku [B]")
    ax.set_ylabel("Liczba niewykryc")
    ax.set_title(name)
    ax.grid(axis="y", alpha=0.3, linestyle="--")
    ax.set_axisbelow(True)

    if i == 0:
        ax.set_ylim(0, 380)
    elif i == 1:
        ax.set_ylim(0, 3.8)
    else:
        ax.set_ylim(0, 1)
        ax.text(
            0.5, 0.62,
            "0 przypadkow\nwe wszystkich testach",
            transform=ax.transAxes,
            ha="center",
        )

    tab = table_ax.table(
        cellText=values,
        rowLabels=[f"BER {b:g}" for b in BER_VALUES],
        colLabels=[f"{s} B" for s in SIZES],
        loc="center",
        cellLoc="center",
    )
    tab.auto_set_font_size(False)
    tab.set_fontsize(8)
    tab.scale(1, 1.25)

fig.suptitle(
    "Uszkodzenia niewykryte przez samo CRC - 80 000 prob",
    fontsize=15,
    fontweight="bold",
    y=0.99,
)

fig.legend(
    [f"BER = {b:g}" for b in BER_VALUES],
    loc="upper center",
    bbox_to_anchor=(0.5, 0.945),
    ncol=4,
    frameon=False,
)

fig.text(
    0.5, 0.01,
    "Uwaga: panele maja rozne skale osi Y: "
    "CRC-8: 0-380; CRC-16: 0-3,8; CRC-32: 0-1.",
    ha="center",
    fontsize=9,
)

fig.subplots_adjust(top=0.85, bottom=0.085)
save(fig, CHARTS / "crc" / "niewykryte_bledy_crc.png")


# 3. Srednia liczba retransmisji

# Kolejnosc: Stop-and-Wait, Go-Back-N, Selective Repeat
# Srednia z 10 transmisji calego pliku.
RETRIES = {
    0.0001: {
        "bez": [8.9, 22.7, 8.8],
        "z": [0.0, 0.0, 0.0],
    },
    0.001: {
        "bez": [137.8, 422.1, 140.0],
        "z": [0.7, 1.8, 0.7],
    },
}

fig = plt.figure(figsize=(14.5, 6.8))
grid = fig.add_gridspec(
    2, 2,
    height_ratios=[3.5, 1.6],
    hspace=0.35,
    wspace=0.34,
)

for i, key in enumerate(["bez", "z"]):
    ax = fig.add_subplot(grid[0, i])
    table_ax = fig.add_subplot(grid[1, i])
    table_ax.axis("off")

    rows = []
    x = np.arange(2)

    for j, name in enumerate(PROTOCOLS):
        vals = [RETRIES[b][key][j] for b in [0.0001, 0.001]]

        ax.bar(
            x + (j - 1) * 0.25,
            vals,
            width=0.25,
            color=colors[j],
            label=name,
        )
        rows.append([f"{v:.2f}" for v in vals])

    ax.set_title("Bez Hamminga" if key == "bez" else "Z Hammingiem")
    ax.set_ylim(0, 460 if key == "bez" else 2.4)
    ax.set_xticks(x, ["0.0001", "0.001"])
    ax.set_xlabel("BER")
    ax.set_ylabel("Srednie retransmisje na plik")
    ax.grid(axis="y", alpha=0.3, linestyle="--")
    ax.set_axisbelow(True)

    tab = table_ax.table(
        cellText=rows,
        rowLabels=PROTOCOLS,
        colLabels=["BER 0.0001", "BER 0.001"],
        loc="center",
        cellLoc="center",
    )
    tab.auto_set_font_size(False)
    tab.set_fontsize(9)
    tab.scale(1, 1.5)

fig.suptitle(
    "Srednia liczba retransmisji - 10 transmisji po 64 ramki",
    fontsize=15,
    fontweight="bold",
    y=0.985,
)

fig.legend(
    PROTOCOLS,
    loc="upper center",
    bbox_to_anchor=(0.5, 0.925),
    ncol=3,
    frameon=False,
)

fig.text(
    0.5, 0.01,
    "Uwaga: rozne skale osi Y: bez Hamminga 0-460, "
    "z Hammingiem 0-2,4 retransmisji na plik.",
    ha="center",
    fontsize=9,
)
fig.subplots_adjust(top=0.83, bottom=0.09)

save(
    fig,
    CHARTS / "arq" / "protokoly" / "porownanie_protokolow.png",
)


# 4. BSC: sredni czas transmisji

TIMES = {
    0.0: (
        [712.704, 230.016, 230.016],
        [785.408, 300.032, 300.032],
    ),
    0.0001: (
        [831.636, 307.798, 291.741],
        [785.408, 300.032, 300.032],
    ),
    0.001: (
        [2554.153, 1645.254, 1065.216],
        [795.716, 307.169, 305.804],
    ),
}

fig = plt.figure(figsize=(13, 13.3))
grid = fig.add_gridspec(
    6, 1,
    height_ratios=[3, 0.8, 3, 0.8, 3, 0.8],
    hspace=0.45,
)

for i, (ber, (without, with_hamming)) in enumerate(TIMES.items()):
    ax = fig.add_subplot(grid[2 * i])
    table_ax = fig.add_subplot(grid[2 * i + 1])
    table_ax.axis("off")

    x = np.arange(3)
    width = 0.35

    ax.bar(
        x - width / 2,
        without,
        width,
        label="Bez Hamminga",
        color="tab:blue",
    )
    ax.bar(
        x + width / 2,
        with_hamming,
        width,
        label="Z Hammingiem",
        color="tab:orange",
    )

    ax.set_title(f"BSC - BER = {ber:g}")
    ax.set_ylabel("Czas transmisji [ms]")
    ax.set_xticks(x, PROTOCOLS)
    ax.set_ylim(0, 2800 if ber == 0.001 else 930)
    ax.grid(axis="y", alpha=0.25, linestyle="--")
    ax.set_axisbelow(True)

    tab = table_ax.table(
        cellText=[
            [f"{v:.3f} ms" for v in without],
            [f"{v:.3f} ms" for v in with_hamming],
        ],
        rowLabels=["Bez Hamminga", "Z Hammingiem"],
        colLabels=PROTOCOLS,
        loc="center",
        cellLoc="center",
    )
    tab.auto_set_font_size(False)
    tab.set_fontsize(9)
    tab.scale(1, 1.22)

fig.suptitle(
    "BSC - sredni czas transmisji pliku 8192 B",
    fontsize=15,
    fontweight="bold",
    y=1.055,
)
fig.legend(
    ["Bez Hamminga", "Z Hammingiem"],
    loc="upper center",
    bbox_to_anchor=(0.5, 1.018),
    ncol=2,
    frameon=False,
)
fig.text(
    0.5, 0.008,
    "Uwaga: rozne skale osi Y: 0-930, 0-930 i 0-2800 ms.",
    ha="center",
    fontsize=9,
)
fig.subplots_adjust(top=0.915, bottom=0.052)

save(
    fig,
    CHARTS / "arq" / "wydajnosc" / "bsc_czas_transmisji.png",
)


# 5. Timeout: osobno skutecznosc i goodput

TIMEOUT_CSV = CHARTS / "wplyw_timeout_wyniki.csv"

with TIMEOUT_CSV.open(newline="", encoding="utf-8") as file:
    rows = list(csv.DictReader(file))

RATIOS = [0.5, 0.8, 1.05, 1.2, 2.0, 5.0]
VALID = [1.05, 1.2, 2.0, 5.0]

protocol_keys = [
    "stop_and_wait",
    "go_back_n",
    "selective_repeat",
]

fig, axes = plt.subplots(1, 2, figsize=(14, 5.2))

for i, (key, name) in enumerate(zip(protocol_keys, PROTOCOLS)):
    values = {
        float(row["timeout_rtt_ratio"]): row
        for row in rows
        if row["protocol"] == key
    }

    axes[0].plot(
        range(len(RATIOS)),
        [float(values[r]["success_rate_percent"]) for r in RATIOS],
        marker=["^", "o", "s"][i],
        label=name,
    )
    axes[1].plot(
        range(len(VALID)),
        [float(values[r]["throughput_mbps"]) for r in VALID],
        marker=["^", "o", "s"][i],
        label=name,
    )

axes[0].set_xticks(
    range(len(RATIOS)),
    [f"{r:g} x RTT" for r in RATIOS],
    rotation=25,
)
axes[0].set_title("Skutecznosc transmisji")
axes[0].set_ylabel("Udane transmisje [%]")
axes[0].set_ylim(-5, 108)
axes[0].axvspan(-0.5, 1.5, color="grey", alpha=0.08)

axes[1].set_xticks(
    range(len(VALID)),
    [f"{r:g} x RTT" for r in VALID],
    rotation=25,
)
axes[1].set_title("Goodput dla timeout >= RTT")
axes[1].set_ylabel("Goodput [Mb/s]")
axes[1].set_ylim(bottom=0)

for ax in axes:
    ax.grid(axis="y", alpha=0.3, linestyle="--")

fig.suptitle(
    "Wplyw timeout wzgledem RTT - BSC, BER = 0.001",
    fontsize=14,
    fontweight="bold",
)
fig.legend(
    PROTOCOLS,
    loc="upper center",
    bbox_to_anchor=(0.5, 0.94),
    ncol=3,
    frameon=False,
)
fig.subplots_adjust(
    top=0.80,
    bottom=0.22,
    left=0.08,
    right=0.98,
    wspace=0.29,
)

save(fig, CHARTS / "wplyw_timeout_rtt.png")

print("Gotowe: wygenerowano 5 poprawionych wykresow.")
