from coding.frame import create_frame, read_frame, _calc_crc, CRC_CONFIGS
from channels.bsc import bsc

# Parametry testów
CRC_TYPES = ["crc8", "crc16"]
DATA_SIZES = [10, 100, 1000]
ERROR_PROBABILITIES = [0.001, 0.01, 0.05]
NUMBER_OF_TESTS = 1000


def test_crc(crc_type, data_size, error_probability):
    correct_frames = 0
    detected_crc = 0
    detected_other = 0
    undetected_errors = 0

    data = b"A" * data_size
    frame = create_frame(0, data, is_last=True, crc_type=crc_type)
    crc_size = CRC_CONFIGS[crc_type][0] // 8

    for _ in range(NUMBER_OF_TESTS):
        received = bsc(frame, error_probability)

        if received == frame:
            correct_frames += 1
            continue

        content = received[:-crc_size]
        received_crc = received[-crc_size:]

        if received_crc != _calc_crc(content, crc_type):
            detected_crc += 1
        else:
            try:
                read_frame(received, crc_type)
                undetected_errors += 1
            except ValueError:
                detected_other += 1

    return correct_frames, detected_crc, detected_other, undetected_errors