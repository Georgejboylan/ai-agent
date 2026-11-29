"""Tests for the safe calculator tool."""

import unittest

from bolt.tools.calculator import CalculatorError, calculate, format_result


class TestCalculator(unittest.TestCase):
    def test_addition(self):
        self.assertEqual(calculate("2 + 3"), 5)

    def test_order_of_operations(self):
        self.assertEqual(calculate("2 + 3 * 4"), 14)

    def test_parentheses(self):
        self.assertEqual(calculate("(2 + 3) * 4"), 20)

    def test_division_and_subtraction(self):
        self.assertAlmostEqual(calculate("10 / 4"), 2.5)
        self.assertEqual(calculate("10 - 4"), 6)

    def test_powers_and_modulo(self):
        self.assertEqual(calculate("2 ** 3"), 8)
        self.assertEqual(calculate("10 % 3"), 1)

    def test_division_by_zero(self):
        with self.assertRaises(ZeroDivisionError):
            calculate("1 / 0")

    def test_empty_expression(self):
        with self.assertRaises(CalculatorError):
            calculate("   ")

    def test_bad_syntax(self):
        with self.assertRaises(CalculatorError):
            calculate("2 +")

    def test_code_injection_is_blocked(self):
        # __import__ / attribute access must never run.
        with self.assertRaises(CalculatorError):
            calculate("__import__('os').system('echo hacked')")
        with self.assertRaises(CalculatorError):
            calculate("[1, 2, 3]")

    def test_format_result_drops_trailing_zero(self):
        self.assertEqual(format_result("2 + 2", 4.0), "2 + 2 = 4")
        self.assertEqual(format_result("10 / 4", 2.5), "10 / 4 = 2.5")


if __name__ == "__main__":
    unittest.main()
