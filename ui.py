def ask_text(prompt: str, allow_empty: bool = False) -> str:
    while True:
        value = input(prompt).strip()
        if value or allow_empty:
            return value
        print("Không được để trống.")


def ask_int(prompt: str, min_value: int, max_value: int) -> int:
    if min_value > max_value:
        raise ValueError("Giá trị nhỏ nhất không được lớn hơn giá trị lớn nhất.")

    while True:
        value = input(prompt).strip()
        try:
            number = int(value)
        except ValueError:
            print("Vui lòng nhập số nguyên hợp lệ.")
            continue

        if min_value <= number <= max_value:
            return number
        print(f"Giá trị phải nằm trong khoảng {min_value} đến {max_value}.")


def confirm(prompt: str) -> bool:
    yes_values = {"y", "yes", "c", "có"}
    no_values = {"n", "no", "k", "không"}

    while True:
        answer = input(prompt).strip().casefold()
        if answer in yes_values:
            return True
        if answer in no_values:
            return False
        print("Vui lòng trả lời có hoặc không.")


def print_table(headers: list[str], rows: list[list[str]]) -> None:
    if not headers:
        print("(Không có dữ liệu)")
        return

    widths = [len(header) for header in headers]
    for row in rows:
        for index, value in enumerate(row):
            widths[index] = max(widths[index], len(value))
    print(" | ".join(header.ljust(widths[index]) for index, header in enumerate(headers)))
    print("+".join("-" * width for width in widths))

    if not rows:
        print("(Không có dữ liệu)")
        return

    for row in rows:
        print(" | ".join(value.ljust(widths[index]) for index, value in enumerate(row)))
