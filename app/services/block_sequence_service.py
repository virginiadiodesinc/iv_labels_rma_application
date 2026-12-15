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
