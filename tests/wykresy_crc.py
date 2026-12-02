
import matplotlib.pyplot as plt

from tests.test_crc import run_all_tests


def generuj_wykresy(results):
    # Pobieramy unikalne typy CRC, rozmiary danych i wartości BER
    crc_types = list(dict.fromkeys(r["crc_type"] for r in results))
    data_sizes = sorted(set(r["data_size"] for r in results))
    error_probs = sorted(set(r["error_probability"] for r in results))

    # 1. Wykres porównawczy skuteczności CRC-8 i CRC-16
    fig, axes = plt.subplots(2, 2, figsize=(12, 8), sharex=True, sharey=True)

    for ax, error_probability in zip(axes.flat, error_probs):
        for crc_type in crc_types:
            selected = sorted(
                (
                    r for r in results
                    if r["crc_type"] == crc_type
                    and r["error_probability"] == error_probability
                ),
                key=lambda r: r["data_size"]
            )

            sizes = [r["data_size"] for r in selected]

            # Brak uszkodzonych ramek oznacza brak podstaw
            # do obliczenia skuteczności wykrywania błędów
            effectiveness = [
                r["detection_rate"] if r["damaged_frames"] > 0 else float("nan")
                for r in selected
            ]

            ax.plot(
                sizes,
                effectiveness,
                marker="o",
                label=crc_type.upper()
            )

        ax.set_title(f"BER = {error_probability}")
        ax.set_xticks(data_sizes)
        ax.set_ylim(0, 101)
        ax.grid(True, linestyle="--", alpha=0.5)
        ax.legend()

    fig.suptitle("Porównanie skuteczności CRC-8 i CRC-16 - kanał BSC")
    fig.supxlabel("Długość payloadu [bajty]")
    fig.supylabel("Wykryte błędy wśród uszkodzonych ramek [%]")
    fig.tight_layout()
    fig.savefig("skutecznosc_crc.png", dpi=150)
    plt.close(fig)

    # 2. Wykres liczby błędów niewykrytych
    fig, axes = plt.subplots(1, 2, figsize=(12, 5), sharey=True)

    for ax, crc_type in zip(axes, crc_types):
        for error_probability in error_probs:
            selected = sorted(
                (
                    r for r in results
                    if r["crc_type"] == crc_type
                    and r["error_probability"] == error_probability
                ),
                key=lambda r: r["data_size"]
            )

            sizes = [r["data_size"] for r in selected]
            undetected = [r["undetected_errors"] for r in selected]

            ax.plot(
                sizes,
                undetected,
                marker="o",
                label=f"BER = {error_probability}"
            )

        ax.set_title(crc_type.upper())
        ax.set_xlabel("Długość payloadu [bajty]")
        ax.set_xticks(data_sizes)
        ax.set_ylim(bottom=0)
        ax.grid(True, linestyle="--", alpha=0.5)
        ax.legend()

    fig.suptitle("Liczba niewykrytych błędów - kanał BSC")
    fig.supylabel("Niewykryte uszkodzone ramki [na 1000 prób]")
    fig.tight_layout()
    fig.savefig("niewykryte_bledy_crc.png", dpi=150)
    plt.close(fig)

    # 3. Wykres liczby ramek uszkodzonych przez kanał BSC
    fig, axes = plt.subplots(1, 2, figsize=(12, 5), sharey=True)

    for ax, crc_type in zip(axes, crc_types):
        for error_probability in error_probs:
            selected = sorted(
                (
                    r for r in results
                    if r["crc_type"] == crc_type
                    and r["error_probability"] == error_probability
                ),
                key=lambda r: r["data_size"]
            )

            sizes = [r["data_size"] for r in selected]
            damaged = [r["damaged_frames"] for r in selected]

            ax.plot(
                sizes,
                damaged,
                marker="o",
                label=f"BER = {error_probability}"
            )

        ax.set_title(crc_type.upper())
        ax.set_xlabel("Długość payloadu [bajty]")
        ax.set_xticks(data_sizes)
        ax.set_ylim(0, 1050)
        ax.grid(True, linestyle="--", alpha=0.5)
        ax.legend()

    fig.suptitle("Liczba ramek uszkodzonych przez BSC")
    fig.supylabel("Uszkodzone ramki [na 1000 prób]")
    fig.tight_layout()
    fig.savefig("uszkodzone_ramki_crc.png", dpi=150)
    plt.close(fig)

    print("\nZapisano 3 wykresy:")
    print("- skutecznosc_crc.png")
    print("- niewykryte_bledy_crc.png")
    print("- uszkodzone_ramki_crc.png")


if __name__ == "__main__":
    # Uruchamiamy wszystkie kombinacje testów CRC
    results = run_all_tests()

    # Automatycznie generujemy wykresy z otrzymanych wyników
    generuj_wykresy(results)
