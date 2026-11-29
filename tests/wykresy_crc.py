import matplotlib.pyplot as plt


def generuj_wykresy(results):
    # Pobieramy unikalne typy CRC i wartości BER automatycznie z wyników
    crc_types = list(dict.fromkeys(r["crc_type"] for r in results))
    error_probs = sorted(set(r["error_probability"] for r in results))

    for crc_type in crc_types:

        # 1. Wykres skuteczności CRC
        plt.figure()

        for error_probability in error_probs:
            sizes = []
            effectiveness = []

            for result in results:
                if result["crc_type"] == crc_type and result["error_probability"] == error_probability:
                    sizes.append(result["data_size"])
                    effectiveness.append(result["detection_rate"])

            plt.plot(
                sizes,
                effectiveness,
                marker="o",
                label=f"BER = {error_probability}"
            )

        plt.title(f"Skuteczność {crc_type.upper()} - kanał BSC")
        plt.xlabel("Długość danych [bajty]")
        plt.ylabel("Skuteczność wykrywania błędów [%]")
        plt.ylim(98, 100.2)  # przybliżenie górnego zakresu, żeby było widać różnice dla CRC-8
        plt.xscale("log")
        plt.xticks(sizes, sizes)
        plt.legend()
        plt.grid(True, which="both", linestyle="--", alpha=0.6)
        plt.tight_layout()
        plt.savefig(f"skutecznosc_{crc_type}.png", dpi=150)
        plt.close()

        # 2. Wykres liczby uszkodzonych ramek
        plt.figure()

        for error_probability in error_probs:
            sizes = []
            corrupted_frames = []

            for result in results:
                if result["crc_type"] == crc_type and result["error_probability"] == error_probability:
                    sizes.append(result["data_size"])
                    corrupted_frames.append(result["corrupted"])

            plt.plot(
                sizes,
                corrupted_frames,
                marker="o",
                label=f"BER = {error_probability}"
            )

        plt.title(f"Uszkodzone ramki - {crc_type.upper()} - kanał BSC")
        plt.xlabel("Długość danych [bajty]")
        plt.ylabel("Liczba uszkodzonych ramek")
        plt.xscale("log")
        plt.xticks(sizes, sizes)
        plt.legend()
        plt.grid(True, which="both", linestyle="--", alpha=0.6)
        plt.tight_layout()
        plt.savefig(f"uszkodzone_{crc_type}.png", dpi=150)
        plt.close()

    print("\nWykresy zostały zapisane do plików PNG.")