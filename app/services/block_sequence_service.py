class SequenceError(ValueError):
    pass

MAX_SEQUENCE_LENGTH = 200

def create_serial_number_sequence(lot_prefix: str, delimiter: str, start_sn: str, end_sn: str, suffix: str = "") -> list[str]:
    start_sn, end_sn = start_sn.strip(), end_sn.strip()
    if not (start_sn.isdecimal() and end_sn.isdecimal()):
        raise SequenceError("Serial numbers must contain only digits.")
    start, end = int(start_sn), int(end_sn)
    if start >= end:
        raise SequenceError("The ending serial number must be greater than the starting serial number.")
    if end - start + 1 > MAX_SEQUENCE_LENGTH:
        raise SequenceError(f"That's {end - start + 1} blocks; the limit is {MAX_SEQUENCE_LENGTH}.")

    padded = len(start_sn) > 1 and start_sn.startswith("0")
    if padded and len(end_sn) != len(start_sn):
        raise SequenceError(f"The starting SN is zero-padded, so the ending SN must also be {len(start_sn)} digits.")
    if not padded and len(end_sn) > 1 and end_sn.startswith("0"):
        raise SequenceError("The ending SN has leading zeroes but the starting SN doesn't.")

    width = len(start_sn) if padded else 0
    return [f"{lot_prefix}{delimiter}{str(n).zfill(width)}{suffix}" for n in range(start, end + 1)]


# def main():
#     test_1 = create_serial_number_sequence("1", "-", "5", "15")
#     test_2 = create_serial_number_sequence("2", "-", "07", "10")
#     test_3 = create_serial_number_sequence("3", "-", "001", "101")
#     # fail_1 = create_serial_number_sequence("4", "-", "07", "010")
#     # fail_2 = create_serial_number_sequence("5", "-", "08", "07")

#     print(test_1)
#     print(test_2)
#     print(test_3)


# if __name__ == "__main__":
#     main()