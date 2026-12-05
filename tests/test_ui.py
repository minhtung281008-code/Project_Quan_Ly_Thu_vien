import unittest
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import patch

from ui import ask_int, ask_text, confirm, print_table


def run_with_input(input_text, callback):
    output = StringIO()
    with patch("sys.stdin", StringIO(input_text)), redirect_stdout(output):
        result = callback()
    return result, output.getvalue()


class UiTests(unittest.TestCase):
    def test_ask_text_trims_input_and_reprompts_on_blank(self):
        result, _ = run_with_input("\n   \n  An  ", lambda: ask_text("Tên: "))

        self.assertEqual(result, "An")

    def test_ask_text_allows_empty_when_requested(self):
        result, _ = run_with_input("\n", lambda: ask_text("Ghi chú: ", allow_empty=True))

        self.assertEqual(result, "")

    def test_ask_int_retries_invalid_and_out_of_range_values(self):
        result, _ = run_with_input("abc\n0\n11\n7\n", lambda: ask_int("Số lượng: ", 1, 10))

        self.assertEqual(result, 7)

    def test_ask_int_accepts_inclusive_lower_and_upper_bounds(self):
        result, _ = run_with_input("1\n10\n", lambda: (ask_int("Số: ", 1, 10), ask_int("Số: ", 1, 10)))

        self.assertEqual(result, (1, 10))

    def test_confirm_retries_until_a_vietnamese_yes_or_no_answer(self):
        yes, _ = run_with_input("không rõ\nCÓ\n", lambda: confirm("Tiếp tục? "))
        no, _ = run_with_input("k\n", lambda: confirm("Tiếp tục? "))

        self.assertTrue(yes)
        self.assertFalse(no)

    def test_print_table_renders_empty_and_aligned_rows_without_mutating_input(self):
        headers = ["ID", "Tên"]
        rows = [["B1", "An"], ["B22", "Minh"]]
        original_rows = [row[:] for row in rows]
        table_output = StringIO()
        with redirect_stdout(table_output):
            print_table(headers, rows)

        self.assertEqual(table_output.getvalue(), "ID  | Tên \n---+----\nB1  | An  \nB22 | Minh\n")
        self.assertEqual(rows, original_rows)

        empty_output = StringIO()
        with redirect_stdout(empty_output):
            print_table(headers, [])
        self.assertEqual(empty_output.getvalue(), "ID | Tên\n--+---\n(Không có dữ liệu)\n")


if __name__ == "__main__":
    unittest.main()
