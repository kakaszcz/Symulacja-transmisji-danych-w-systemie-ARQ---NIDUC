
from pathlib import Path

import matplotlib.pyplot as plt

from tests.test.test_arq import run_arq_tests


# Foldery na wykresy ARQ
BASE_DIR = Path(__file__).parent
CHARTS_DIR = BASE_DIR / "charts" / "arq"

PROTOCOLS_DIR = CHARTS_DIR / "protokoly"
HAMMING_DIR = CHARTS_DIR / "hamming"
RETRANSMISSIONS_DIR = CHARTS_DIR / "retransmisje"

for directory in [
    PROTOCOLS_DIR,
    HAMMING_DIR,
    RETRANSMISSIONS_DIR
]:
    directory.mkdir(parents=True, exist_ok=True)


# Nazwy protokołów na wykresach
PROTOCOL_NAMES = {
    "stop_and_wait": "Stop-and-Wait",
    "go_back_n": "Go-Back-N",
    "selective_repeat": "Selective Repeat"
}

# Kolory przypisane protokołom
PROTOCOL_COLORS = {
    "stop_and_wait": "tab:blue",
    "go_back_n": "tab:orange",
    "selective_repeat": "tab:green"
}

# Maksymalna liczba osobnych kategorii retransmisji
# Jeśli wystąpi więcej niż 40, dodajemy kategorię 41+
MAX_RETRANSMISSION_CATEGORY = 40


def ber_label(ber):
    return f"{ber:g}"


def dodaj_tabele(ax, columns, rows, values, font_size=9):
    # Umieszczamy tabelę bezpośrednio pod wykresem
    ax.axis("off")

    table = ax.table(
        cellText=values,
        colLabels=columns,
        rowLabels=rows,
        cellLoc="center",
        rowLoc="center",
        loc="center"
    )

    table.auto_set_font_size(False)
    table.set_fontsize(font_size)
    table.scale(1, 1.6)

    # Kolorujemy nagłówki i wiersze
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


def przygotuj_wyniki(results):
    # Tworzymy słownik ułatwiający pobieranie wyników
    # Klucz: (protokół, BER, Hamming)
    return {
        (r["protocol"], r["ber"], r["hamming"]): r
        for r in results
    }


def przygotuj_kategorie_retransmisji(data, protocols, ber):
    # Sprawdzamy największą liczbę retransmisji
    # zaobserwowaną dla danego BER we wszystkich protokołach.
    # Bierzemy wyniki bez Hamminga.

    maximum = 0

    for protocol in protocols:
        histogram = data[(protocol, ber, False)]["histogram"]

        if histogram:
            maximum = max(maximum, max(histogram.keys()))

    # Pokazujemy co najmniej kategorie 0-5,
    # nawet jeśli wszystkie ramki zostały wysłane tylko raz.
    # Dzięki temu wykres nie jest pusty.

    upper_limit = min(
        max(5, maximum),
        MAX_RETRANSMISSION_CATEGORY
    )

    categories = [str(i) for i in range(upper_limit + 1)]

    # Jeśli wystąpiły retransmisje powyżej limitu,
    # tworzymy dodatkową kategorię.
    if maximum > MAX_RETRANSMISSION_CATEGORY:
        categories.append(
            f"{MAX_RETRANSMISSION_CATEGORY + 1}+"
        )

    return categories, upper_limit, maximum


def generuj_wykresy(results):
    data = przygotuj_wyniki(results)

    protocols = list(PROTOCOL_NAMES.keys())
    ber_values = sorted(set(r["ber"] for r in results))

    # ============================================================
    # 1. PORÓWNANIE PROTOKOŁÓW ARQ
    # Średnia liczba retransmisji na jeden plik
    # ============================================================

    fig = plt.figure(figsize=(16, 9))

    gs = fig.add_gridspec(
        2, 2,
        height_ratios=[3.5, 1.5],
        hspace=0.45,
        wspace=0.35
    )

    for col, use_hamming in enumerate([False, True]):
        ax = fig.add_subplot(gs[0, col])
        table_ax = fig.add_subplot(gs[1, col])

        positions = list(range(len(ber_values)))
        bar_width = 0.25

        table_data = []
        row_labels = []

        for index, protocol in enumerate(protocols):
            values = [
                data[
                    (protocol, ber, use_hamming)
                ]["average_retransmissions"]
                for ber in ber_values
            ]

            shifted_positions = [
                x + (index - 1) * bar_width
                for x in positions
            ]

            ax.bar(
                shifted_positions,
                values,
                width=bar_width,
                color=PROTOCOL_COLORS[protocol],
                label=PROTOCOL_NAMES[protocol]
            )

            table_data.append([
                f"{value:.2f}" for value in values
            ])
            row_labels.append(PROTOCOL_NAMES[protocol])

        ax.set_title(
            "Z Hammingiem"
            if use_hamming
            else "Bez Hamminga"
        )

        ax.set_xlabel("BER")
        ax.set_ylabel("Średnia liczba retransmisji na plik")
        ax.set_xticks(positions)
        ax.set_xticklabels([
            ber_label(ber) for ber in ber_values
        ])
        ax.set_ylim(bottom=0)
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        ax.set_axisbelow(True)
        ax.legend(fontsize=9)

        dodaj_tabele(
            table_ax,
            [f"BER {ber_label(ber)}" for ber in ber_values],
            row_labels,
            table_data,
            font_size=9
        )

    fig.suptitle(
        "Porównanie średniej liczby retransmisji - protokoły ARQ",
        fontsize=15
    )

    fig.subplots_adjust(top=0.91, bottom=0.07)

    fig.savefig(
        PROTOCOLS_DIR / "porownanie_protokolow.png",
        dpi=150,
        bbox_inches="tight"
    )

    plt.close(fig)

    # ============================================================
    # 2. WPŁYW HAMMINGA
    # Procent ramek wymagających retransmisji
    # ============================================================

    fig = plt.figure(figsize=(19, 9))

    gs = fig.add_gridspec(
        2, 3,
        height_ratios=[3.5, 1.5],
        hspace=0.45,
        wspace=0.38
    )

    for col, protocol in enumerate(protocols):
        ax = fig.add_subplot(gs[0, col])
        table_ax = fig.add_subplot(gs[1, col])

        positions = list(range(len(ber_values)))
        bar_width = 0.35

        table_data = []
        row_labels = []

        for index, use_hamming in enumerate([False, True]):
            values = [
                data[
                    (protocol, ber, use_hamming)
                ]["retransmitted_percent"]
                for ber in ber_values
            ]

            shifted_positions = [
                x + (index - 0.5) * bar_width
                for x in positions
            ]

            ax.bar(
                shifted_positions,
                values,
                width=bar_width,
                label=(
                    "Z Hammingiem"
                    if use_hamming
                    else "Bez Hamminga"
                ),
                color=(
                    "tab:green"
                    if use_hamming
                    else "tab:red"
                )
            )

            table_data.append([
                f"{value:.2f}%"
                for value in values
            ])

            row_labels.append(
                "Z Hammingiem"
                if use_hamming
                else "Bez Hamminga"
            )

        ax.set_title(PROTOCOL_NAMES[protocol])
        ax.set_xlabel("BER")
        ax.set_ylabel("Ramki retransmitowane [%]")
        ax.set_xticks(positions)
        ax.set_xticklabels([
            ber_label(ber) for ber in ber_values
        ])
        ax.set_ylim(0, 105)
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        ax.set_axisbelow(True)
        ax.legend(fontsize=9)

        dodaj_tabele(
            table_ax,
            [f"BER {ber_label(ber)}" for ber in ber_values],
            row_labels,
            table_data,
            font_size=8.5
        )

    fig.suptitle(
        "Wpływ kodowania Hamminga na retransmisje ARQ",
        fontsize=15
    )

    fig.subplots_adjust(top=0.91, bottom=0.07)

    fig.savefig(
        HAMMING_DIR / "wplyw_hamminga.png",
        dpi=150,
        bbox_inches="tight"
    )

    plt.close(fig)

    # ============================================================
    # 3. ROZKŁAD RETRANSMISJI
    #
    # Automatycznie dopasowujemy zakres osi X do wyników.
    # Maksymalnie pokazujemy 0-40, a w razie potrzeby 41+.
    #
    # Każdy protokół ma wykres słupkowy i tabelę.
    # Dla danego BER wszystkie protokoły mają te same
    # kategorie, aby porównanie było uczciwe.
    # ============================================================

    for ber in ber_values:
                # Wspólna skala osi Y dla wszystkich trzech protokołów.
        # Szukamy największej liczby ramek w jednej kategorii
        # retransmisji przy danym BER.

        max_count = max(
            (
                count
                for protocol in protocols
                for count in data[
                    (protocol, ber, False)
                ]["histogram"].values()
            ),
            default=0
        )

        # Dodajemy 10% wolnego miejsca nad najwyższym słupkiem.
        # Gdy nie ma wyników, ustawiamy minimalny zakres.
        common_y_max = max(1, max_count * 1.10)

        # Ustalamy wspólny zakres kategorii dla wszystkich
        # trzech protokołów przy tej samej wartości BER.
        categories, upper_limit, maximum = (
            przygotuj_kategorie_retransmisji(
                data,
                protocols,
                ber
            )
        )

        # Dopasowujemy szerokość obrazu do liczby kategorii
        figure_width = min(
            28,
            max(17, 6 + len(categories) * 0.55)
        )

        fig = plt.figure(figsize=(figure_width, 16))

        # Trzy wykresy jeden pod drugim,
        # każdy z własną tabelą wyników
        gs = fig.add_gridspec(
            6, 1,
            height_ratios=[3.2, 0.85, 3.2, 0.85, 3.2, 0.85],
            hspace=0.72
        )

        for index, protocol in enumerate(protocols):
            ax = fig.add_subplot(gs[index * 2, 0])
            table_ax = fig.add_subplot(gs[index * 2 + 1, 0])

            result = data[(protocol, ber, False)]
            histogram = result["histogram"]

            # Pobieramy dokładną liczbę ramek
            # dla kolejnych kategorii retransmisji
            counts = [
                histogram.get(i, 0)
                for i in range(upper_limit + 1)
            ]

            # Jeśli zakres został ograniczony do 40,
            # uwzględniamy wszystkie pozostałe ramki w 41+
            if maximum > MAX_RETRANSMISSION_CATEGORY:
                more_than_limit = sum(
                    count
                    for retries, count in histogram.items()
                    if retries > MAX_RETRANSMISSION_CATEGORY
                )

                counts.append(more_than_limit)

            # Sprawdzamy, czy żadna ramka nie zniknęła
            # podczas tworzenia kategorii histogramu
            assert sum(counts) == sum(histogram.values())

            # Tworzymy wykres słupkowy
            ax.bar(
                categories,
                counts,
                color=PROTOCOL_COLORS[protocol],
                width=0.75
            )

            ax.set_title(
                PROTOCOL_NAMES[protocol],
                fontsize=12,
                pad=12
            )

            ax.set_xlabel("Liczba retransmisji jednej ramki")
            ax.set_ylabel("Liczba ramek")
            # Identyczna skala Y dla wszystkich protokołów
            # porównywanych przy danym BER.
            ax.set_ylim(0, common_y_max)

            ax.grid(
                axis="y",
                linestyle="--",
                alpha=0.4
            )

            ax.set_axisbelow(True)
            ax.tick_params(axis="x", labelsize=8)

            # Przy większej liczbie kategorii zmniejszamy
            # wielkość tekstu w tabeli
            if len(categories) <= 15:
                table_font_size = 9
            elif len(categories) <= 25:
                table_font_size = 8
            else:
                table_font_size = 7

            # Tabela z dokładnymi wynikami
            dodaj_tabele(
                table_ax,
                categories,
                ["Ramki"],
                [[str(count) for count in counts]],
                font_size=table_font_size
            )

        # Liczbę transmisji pobieramy z rzeczywistych
        # wyników, zamiast wpisywać ją na stałe
        number_of_runs = data[
            (protocols[0], ber, False)
        ]["runs"]

        fig.suptitle(
            f"Rozkład retransmisji - BSC, BER = {ber_label(ber)}, "
            f"bez Hamminga\n"
            f"{number_of_runs} transmisji pliku na protokół",
            fontsize=15,
            y=0.985
        )

        # Większy odstęp pod tytułem,
        # żeby nie nachodził na nazwę Stop-and-Wait
        fig.subplots_adjust(
            top=0.91,
            bottom=0.05,
            left=0.07,
            right=0.985
        )

        filename = (
            "rozklad_retransmisji_ber_"
            + f"{ber:.4f}".replace(".", "_")
            + ".png"
        )

        fig.savefig(
            RETRANSMISSIONS_DIR / filename,
            dpi=150,
            bbox_inches="tight"
        )

        plt.close(fig)

        print(
            f"BER = {ber_label(ber)} | "
            f"Największa liczba retransmisji: {maximum} | "
            f"Zakres wykresu: 0-{upper_limit}"
            + (
                " oraz 41+"
                if maximum > MAX_RETRANSMISSION_CATEGORY
                else ""
            )
        )

    print("\n========================================")
    print("ZAPISANO WYKRESY ARQ")
    print("========================================")

    print("Porównanie protokołów:")
    print(PROTOCOLS_DIR / "porownanie_protokolow.png")

    print("\nWpływ Hamminga:")
    print(HAMMING_DIR / "wplyw_hamminga.png")

    print("\nRozkład retransmisji:")
    print("Osobny plik PNG dla każdej wartości BER.")
    print("Folder:", RETRANSMISSIONS_DIR)


if __name__ == "__main__":
    # Uruchamiamy testy ARQ jeden raz
    results = run_arq_tests()

    # Z tych samych wyników generujemy wszystkie wykresy
    generuj_wykresy(results)
