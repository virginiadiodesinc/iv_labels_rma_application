from app.services import block_sequence_service as bss

def validate_block_identification(canonical: dict) -> list[str]:
    errors = []
    if not canonical.get("block_engraving"):
        errors.append("Block engraving is required.")
    if not canonical.get("block_serial_number"):
        errors.append("Block serial number is required.")
    return errors


def validate_inspection_info(canonical: dict) -> list[str]:
    errors = []
    if not canonical.get("inspection_date"):
        errors.append("Inspection date is required.")
    if not canonical.get("inspection_initials"):
        errors.append("Inspection initials are required.")
    return errors


def validate_pb1_info(canonical: dict) -> list[str]:
    errors = []
    if not canonical.get("pb1_build_name"):
        errors.append("PB1 build name is required.")
    if not canonical.get("pb1_date"):
        errors.append("PB1 date is required.")
    if not canonical.get("pb1_initials"):
        errors.append("PB1 initials are required.")
    return errors


def validate_pb2_info(canonical: dict) -> list[str]:
    errors = []
    if not canonical.get("pb2_build_name"):
        errors.append("PB2 build name is required.")
    if not canonical.get("pb2_date"):
        errors.append("PB2 date is required.")
    if not canonical.get("pb2_initials"):
        errors.append("PB2 initials are required.")
    if not canonical.get("pb2_inspection_initials"):
        errors.append("PB2 inspection initials are required.")
    return errors


def validate_full_build_info(canonical: dict) -> list[str]:
    errors = []
    if not canonical.get("full_build_name"):
        errors.append("Full build name is required.")
    if not canonical.get("full_build_initials"):
        errors.append("Full build initials are required.")
    if not canonical.get("full_build_date"):
        errors.append("Full build date is required.")
    return errors


def validate_all_lots_chosen(parts_list: list[dict]) -> list[str]:
    errors = []
    for part in parts_list:
        if part['part_lot'] == "Choose":
            errors.append(f"{part['part_name']} has no selected lot. Please select something (including NA or Unknown) for the lot value.")
    return errors


def validate_no_blank_parts(parts_list: list[dict]) -> list[str]:
    for part in parts_list:
        if part['part_name'].strip() == "":
            return(["There is at least 1 empty part field. Please delete the part row or add a part name and lot to it."])
    return []


def validate_no_blank_notes(notes_list: list[dict]) -> list[str]:
    for note in notes_list:
        if note['note'].strip() == "":
            return(["There is at least 1 empty note field. Please delete the note or add text to it."])
    return []


def validate_iv_lots_chosen(iv_parts_dict: dict) -> list[str]:
    errors = []
    if iv_parts_dict["iv_diode_lot"] == "Choose":
        errors.append(f"{iv_parts_dict['iv_diode_name']} has no selected lot. Please select something (including NA or Unknown) for the lot value.")
    if iv_parts_dict["iv_circuit_name"] and iv_parts_dict["iv_circuit_lot"] and iv_parts_dict["iv_circuit_lot"] == "Choose":
        errors.append(f"{iv_parts_dict['iv_circuit_name']} has no selected lot. Please select something (including NA or Unknown) for the lot value.")
    return errors


def validate_iv_identification(canonical: dict) -> list[str]:
    errors = []
    if not canonical.get("iv_block_engraving"):
        errors.append("IV block engraving is required.")
    if not canonical.get("iv_block_serial_number"):
        errors.append("IV block serial number is required.")
    if not canonical.get("iv_build_name"):
            errors.append("IV build name is required.")
    if not canonical.get("iv_diode_name"):
        errors.append("Diode part name is required.")
    return errors


# AN ATTEMPT AT A DYNAMIC VALIDATION WRAPPER
def validate_info(canonical: dict, validate_callable_list: list[callable]):
    all_errors = []
    for validate_callable in validate_callable_list:
        new_errors = validate_callable(canonical)
        all_errors.extend(new_errors)
    return all_errors


def validate_sn_sequence(lot_prefix: str, delimiter: str, start_sn: str, end_sn: str, suffix: str = "") -> list[str]:
    """Red flags for the sequence inputs themselves. Reuses the builder so the
    rules live in one place; the route builds the list again after this passes."""
    errors = []
    if not lot_prefix:
        errors.append("Enter a lot prefix.")
    if not start_sn:
        errors.append("Enter a starting serial number.")
    if not end_sn:
        errors.append("Enter an ending serial number.")
    if errors:
        return errors

    try:
        bss.create_serial_number_sequence(lot_prefix, delimiter, start_sn, end_sn, suffix=suffix)
    except bss.SequenceError as e:
        errors.append(str(e))
    return errors


def collapse_sequence_errors(errors_by_sn: dict[str, list[str]]) -> list[str]:
    """Per-SN red flags, deduplicated. An error every SN hits (e.g. a blank
    inspection field) is shown once; an error only some SNs hit is shown with
    those SNs. errors_by_sn must contain EVERY SN (empty list if clean)."""
    sns_by_error: dict[str, list[str]] = {}
    for sn, errs in errors_by_sn.items():
        for err in errs:
            sns_by_error.setdefault(err, []).append(sn)

    total = len(errors_by_sn)
    collapsed = []
    for err, sns in sns_by_error.items():
        if total > 1 and len(sns) == total:
            collapsed.append(err)
        else:
            collapsed.append(f"{', '.join(sns)}: {err}")
    return collapsed