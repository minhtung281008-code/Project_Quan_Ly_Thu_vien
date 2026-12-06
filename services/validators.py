def validate_text_field(value: str, label: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(f"{label} không được để trống.")
    if "|" in cleaned or "\n" in cleaned or "\r" in cleaned:
        raise ValueError(f"{label} không được chứa dấu '|' hoặc ký tự xuống dòng.")
    return cleaned
