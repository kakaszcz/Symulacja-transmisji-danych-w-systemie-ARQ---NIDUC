
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# ==========================================
# RYSUNEK 4 - 100% - SKUTECZNOSC CRC
#
# Zmiany:
# - procenty zamiast 10^-3 itd.
# - wyraznie oznaczone 0%
# - rozsuniete znaczniki CRC
# - czytelna legenda i tabele
#
# NIE URUCHAMIA TESTOW!
# NIE ZMIENIA INNYCH WYKRESOW!
# ==========================================

ROOT = Path(__file__).resolve().parents[2]
CHARTS = ROOT / "tests" / "charts"
OUTPUT = CHARTS / "crc" / "odsetek_niewykrytych_crc.png"

OUTPUT.parent.mkdir(parents=True, exist_ok=True)

BER_VALUES = [0.0001, 0.001, 0.01, 0.05]
SIZES = [128, 512, 1024]

CRC_NAMES = ["CRC-8", "CRC-16", "CRC-32"]

# Dotychczasowe wyniki ze sprawozdania.
# Skutecznosc podana w procentach,
# zaokraglona do 3 miejsc po przecinku.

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

COLORS = ["tab:blue", "tab:orange", "tab:green"]
MARKERS = ["o", "s", "^"]

# Rozsuniecie punktow, aby zera sie nie nakladaly.
OFFSETS = [-18, 0, 18]

fig = plt.figure(figsize=(14, 11.5))

grid = fig.add_gridspec(
    4, 2,
    height_ratios=[3, 1.15, 3, 1.15],
    hspace=0.70,
    wspace=0.38,
)

for i, ber in enumerate(BER_VALUES):

    row = (i // 2) * 2
    col = i % 2

    ax = fig.add_subplot(grid[row, col])
    table_ax = fig.add_subplot(grid[row + 1, col])

    table_ax.axis("off")

    table_rows = []

    for j, name in enumerate(CRC_NAMES):

        # 100% - skutecznosc CRC
        values = np.maximum(
            0,
            100 - np.array(CRC_SUCCESS[ber][j])
        )

        # Przesuwamy znaczniki odrobine w poziomie,
        # aby wyniki 0% nie nachodzily na siebie.
        x_values = [
            size + OFFSETS[j]
            for size in SIZES
        ]

        ax.plot(
            x_values,
            values,
            linestyle="None",
            marker=MARKERS[j],
            markersize=9,
            markeredgewidth=1.8,
            color=COLORS[j],
            markerfacecolor=(
                "none" if j == 1 else COLORS[j]
            ),
            label=name,
        )

        table_rows.append([
            f"{value:.3f}%".replace(".", ",")
            for value in values
        ])

    # ======================================
    # OPIS WYKRESU
    # ======================================

    ax.set_title(
        f"BER = {ber:g}",
        fontsize=12,
        fontweight="bold"
    )

    ax.set_xticks(SIZES)

    ax.set_xlabel(
        "Dlugosc ladunku [B]",
        fontsize=10
    )

    ax.set_ylabel(
        "Niewykryte uszkodzenia [%]",
        fontsize=10
    )

    # ======================================
    # CZYTELNA SKALA OSI Y
    # ======================================

    # Zachowujemy skale nieliniowa,
    # bo CRC-8 i CRC-16 mocno sie roznia.

    ax.set_yscale(
        "symlog",
        linthresh=0.0005
    )

    # Niewielki margines pod zerem,
    # zeby punkty 0% byly dobrze widoczne.
    ax.set_ylim(-0.0002, 0.65)

    # ZWYKLE PROCENTY ZAMIAST POTE G
    ax.set_yticks([
        0,
        0.001,
        0.01,
        0.1,
        0.5
    ])

    ax.set_yticklabels([
        "0%",
        "0,001%",
        "0,01%",
        "0,1%",
        "0,5%"
    ])

    # Bez dodatkowych oznaczen logarytmicznych
    ax.minorticks_off()

    # Linia oznaczajaca zero
    ax.axhline(
        0,
        color="gray",
        linewidth=1.1,
        zorder=1
    )

    ax.grid(
        axis="y",
        alpha=0.3,
        linestyle="--"
    )

    ax.set_axisbelow(True)

    # ======================================
    # TABELA POD WYKRESEM
    # ======================================

    table = table_ax.table(
        cellText=table_rows,
        rowLabels=CRC_NAMES,
        colLabels=[
            f"{size} B" for size in SIZES
        ],
        loc="center",
        cellLoc="center",
    )

    table.auto_set_font_size(False)
    table.set_fontsize(9)
    table.scale(1, 1.35)


# ==========================================
# TYTUL I LEGENDA
# ==========================================

fig.suptitle(
    "Odsetek uszkodzen niewykrytych przez CRC"
    " (100% - skutecznosc)",
    fontsize=15,
    fontweight="bold",
    y=0.985
)

fig.legend(
    CRC_NAMES,
    loc="upper center",
    bbox_to_anchor=(0.5, 0.950),
    ncol=3,
    frameon=False,
    fontsize=10
)

# ==========================================
# DODATKOWE OBJASNIENIE
# ==========================================

fig.text(
    0.5,
    0.025,
    "Os Y: skala nieliniowa z oznaczeniami "
    "procentowymi. "
    "0% = brak zaobserwowanych niewykryc.",
    ha="center",
    fontsize=9
)

fig.text(
    0.5,
    0.010,
    "Znaczniki CRC rozsunieto poziomo "
    "dla czytelnosci. "
    "Wartosci pochodza z zaokraglonych wynikow.",
    ha="center",
    fontsize=8,
    color="dimgray"
)

fig.subplots_adjust(
    top=0.88,
    bottom=0.10
)

# ==========================================
# ZAPIS TYLKO JEDNEGO WYKRESU
# ==========================================

fig.savefig(
    OUTPUT,
    dpi=200,
    bbox_inches="tight"
)

plt.close(fig)

print("Gotowe!")
print("Poprawiono tylko Rysunek 4.")
print("Zapisano:", OUTPUT)
print("Nie uruchomiono zadnych testow.")
