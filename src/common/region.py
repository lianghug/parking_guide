import re


def extract_region(slot_id: str) -> str:
    slot_id = str(slot_id).strip()
    if not slot_id:
        return "未分区"
    match = re.match(r"^[A-Za-z]+", slot_id)
    if match:
        return match.group(0).upper() + "区"
    for sep in ["_", "-"]:
        if sep in slot_id:
            return slot_id.split(sep)[0].upper() + "区"
    return "未分区"
