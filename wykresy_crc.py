
import matplotlib.pyplot as plt


def generuj_wykresy(results):

    for crc_type in ["crc8", "crc16"]:

        # Wykres skuteczności CRC
        plt.figure()

        for error_probability in [0.001, 0.01, 0.05]:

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
                label=f"Prawdopodobieństwo błędu: {error_probability}"
            )

        plt.title(f"Skuteczność {crc_type.upper()} - kanał BSC")
        plt.xlabel("Długość danych [bajty]")
        plt.ylabel("Skuteczność wykrywania błędów [%]")
        plt.ylim(0, 100)
        plt.xscale("log")
        plt.legend()
        plt.grid(True)
        plt.tight_layout()
        plt.savefig(f"skutecznosc_{crc_type}.png")
        plt.close()

        # Wykres liczby uszkodzonych ramek
        plt.figure()

        for error_probability in [0.001, 0.01, 0.05]:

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
                label=f"Prawdopodobieństwo błędu: {error_probability}"
            )

        plt.title(f"Uszkodzone ramki - {crc_type.upper()} - BSC")
        plt.xlabel("Długość danych [bajty]")
        plt.ylabel("Liczba uszkodzonych ramek")
        plt.xscale("log")
        plt.legend()
        plt.grid(True)
        plt.tight_layout()
        plt.savefig(f"uszkodzone_{crc_type}.png")
        plt.close()

    print("\nWykresy zostały zapisane do plików PNG.")
