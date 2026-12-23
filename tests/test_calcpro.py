import math
import unittest

from CalcPro import cbrt, factorial, format_result, safe_eval, safe_pow
import CalcPro as calc


class SafeEvalTests(unittest.TestCase):
    def setUp(self):
        self.names = {
            "sqrt": math.sqrt,
            "abs": abs,
            "pi": math.pi,
            "pow": pow,
        }

    def test_basic_expression(self):
        self.assertEqual(safe_eval("2 + 3 * 4", self.names), 14)

    def test_allowed_function(self):
        self.assertEqual(safe_eval("sqrt(16)", self.names), 4)

    def test_unknown_name_is_rejected(self):
        with self.assertRaises(NameError):
            safe_eval("unknown(1)", self.names)

    def test_unsupported_syntax_is_rejected(self):
        for expr in (
            "[1, 2, 3]",
            "(1, 2)",
            "1 if True else 2",
            "1 << 10",
            "~1",
            "abs(*[1])",
            "sqrt.__class__",
            "(lambda x: x)(1)",
            "1j",
            "'123'",
            "True",
        ):
            with self.subTest(expr=expr):
                if expr == "(lambda x: x)(1)":
                    with self.assertRaises(NameError):
                        safe_eval(expr, self.names)
                else:
                    with self.assertRaises(ValueError):
                        safe_eval(expr, self.names)

    def test_non_finite_constant_is_rejected(self):
        with self.assertRaises(ValueError):
            safe_eval("1e309", self.names)
        with self.assertRaises(ValueError):
            safe_eval("-1e309", self.names)

    def test_call_argument_limits(self):
        with self.assertRaises(ValueError):
            safe_eval("pow(2, 3, 5)", self.names)
        with self.assertRaises(ValueError):
            safe_eval("abs(1, x=2)", self.names)
        with self.assertRaises(ValueError):
            safe_eval("abs(**{})", self.names)
        with self.assertRaises(TypeError):
            safe_eval("pi()", self.names)

    def test_very_long_expression_is_rejected(self):
        with self.assertRaises(ValueError):
            safe_eval("1+" * 300, self.names)

    def test_deep_nesting_is_rejected(self):
        with self.assertRaises(ValueError):
            safe_eval("-" * 60 + "1", self.names)


class NumericGuardTests(unittest.TestCase):
    def test_safe_pow_guards(self):
        self.assertEqual(safe_pow(2, 3), 8)
        self.assertEqual(safe_pow(2, 3, None), 8)
        self.assertEqual(safe_pow(10**1000, 0), 1)
        with self.assertRaises(ZeroDivisionError):
            safe_pow(0, -1)
        with self.assertRaises(OverflowError):
            safe_pow(10, 1000)
        with self.assertRaises(OverflowError):
            safe_pow(10.0, 400)
        for args in (
            (True, 2),
            (2, False),
            (float("nan"), 2),
            (2, float("nan")),
            (float("inf"), 0),
            (float("-inf"), -1),
            (2, float("inf")),
            (complex(float("nan"), 0), 2),
            (complex(float("inf"), 0), -1),
            (2, 3, 5),
            (2, 3, 0),
            (2, 3, False),
        ):
            with self.subTest(args=args):
                with self.assertRaises(ValueError):
                    safe_pow(*args)

    def test_factorial_guards(self):
        self.assertEqual(factorial(0), 1)
        self.assertEqual(factorial(5.0), 120)
        self.assertEqual(factorial(calc.MAX_FACTORIAL), math.factorial(calc.MAX_FACTORIAL))
        for bad in (True, False, float("nan"), float("inf"), float("-inf"), -1, 1.5, calc.MAX_FACTORIAL + 1):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    factorial(bad)

    def test_cbrt_guards(self):
        self.assertEqual(cbrt(-8), -2.0)
        with self.assertRaises(ValueError):
            cbrt(True)
        with self.assertRaises(ValueError):
            cbrt("8")

    def test_format_result_non_finite_and_large_ints(self):
        for bad in (
            True,
            "123",
            float("nan"),
            float("inf"),
            float("-inf"),
            complex(float("nan"), 1),
            complex(1, float("inf")),
        ):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    format_result(bad)

        big = math.factorial(1000) * math.factorial(1000)
        self.assertEqual(format_result(big), "1.619155e+5135")
        self.assertEqual(format_result(-big), "-1.619155e+5135")
        self.assertEqual(format_result(10**4300), "1.000000e+4300")

        old_sci = calc.sci_mode
        try:
            calc.sci_mode = True
            self.assertEqual(format_result(10**400), "1.000000e+400")
            self.assertEqual(format_result(big), "1.619155e+5135")
        finally:
            calc.sci_mode = old_sci


if __name__ == "__main__":
    unittest.main()
