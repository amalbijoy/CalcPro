import io
import math
import unittest
from contextlib import ExitStack, redirect_stdout
from unittest.mock import patch

import CalcPro as calc


class ExpressionTests(unittest.TestCase):
    def setUp(self):
        resources = ExitStack()
        self.addCleanup(resources.close)
        resources.enter_context(redirect_stdout(io.StringIO()))
        resources.enter_context(patch.object(calc, "calc_history", []))

    def test_multiplication_and_functions(self):
        for expr, expected in [
            ("2x3x4", 24), ("2 x exp(1)", 2 * math.e), ("exp(0)", 1),
            ("pi x 2", 2 * math.pi), ("(1+2)X(3+4)", 21), ("2xpi", 2 * math.pi),
            ("pow(2, 4) % 3", 1), ("round(1.235, 2)", 1.24), ("cbrt(-8)", -2),
        ]:
            with self.subTest(expr=expr):
                self.assertAlmostEqual(calc.evaluate_expression(expr), expected)

    def test_inverse_angles(self):
        with patch.object(calc, "angle_mode", "degrees"):
            self.assertAlmostEqual(calc.evaluate_expression("asin(0.5)"), 30)
            self.assertAlmostEqual(calc.evaluate_expression("acos(0)"), 90)
            self.assertAlmostEqual(calc.evaluate_expression("atan(1)"), 45)
        with patch.object(calc, "angle_mode", "radians"):
            self.assertAlmostEqual(calc.evaluate_expression("asin(1)"), math.pi / 2)

    def test_rejected_expressions_leave_no_history(self):
        for expr in ("", "True", "sin", "factorial(-1)", "factorial(1.5)",
                     "factorial(1001)", "2^1001", "pow(2, -1001)", "100^800",
                     "pow(2, 3, 5)", "round(2, ndigits=3)"):
            with self.subTest(expr=expr):
                self.assertIsNone(calc.evaluate_expression(expr))
        self.assertEqual(calc.calc_history, [])
        self.assertEqual(calc.evaluate_expression("factorial(5.0)"), 120)

    def test_preserves_complexity_limits(self):
        for option in ({"max_depth": 2}, {"max_nodes": 3}):
            with self.assertRaises(ValueError):
                calc.safe_eval("2+3", {}, **option)
        with self.assertRaises(ValueError):
            calc.safe_eval("pow(2, 1001)", {"pow": pow})

    def test_end_of_input_returns_from_each_mode(self):
        for mode in ("1", "6", "7", "8"):
            with patch("builtins.input", side_effect=EOFError):
                self.assertTrue(calc.handle_command(mode))
