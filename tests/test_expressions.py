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
            ("1e5", 1e5), ("2e-3", 2e-3), ("1e5 x 2e-3", 200.0),
            ("0x10", 16), ("0XFF", 255), ("0x10 x 2", 32), ("2 x 0x10", 32),
            ("0x10x2", 32), ("0 x 10", 0), ("0.0x2", 0.0),
            ("2x-3", -6), ("2 x -3", -6), ("(2+3) x -4", -20),
            ("pi x .5", 0.5 * math.pi), ("pi x -2", -2 * math.pi),
            ("0 x -1", 0),
        ]:
            with self.subTest(expr=expr):
                self.assertAlmostEqual(calc.evaluate_expression(expr), expected)

    def test_normalize_multiplication_preserves_literals_and_names(self):
        for raw, expected in [
            ("0x10", "0x10"),
            ("0XFF", "0XFF"),
            ("0x+1", "0x+1"),
            ("0x + 1", "0x + 1"),
            ("1e5", "1e5"),
            ("2e-3", "2e-3"),
            ("exp(2)", "exp(2)"),
            ("2x3", "2*3"),
            ("(2+3)x4", "(2+3)*4"),
            ("pi x 2", "pi*2"),
            ("pi x .5", "pi*.5"),
            ("0x10x2", "0x10*2"),
            ("0 x 10", "0*10"),
        ]:
            with self.subTest(raw=raw):
                self.assertEqual(calc.normalize_multiplication(raw), expected)

    def test_multiply_after_scientific_notation(self):
        for expression, expected in [
            ("1.5e0x2", 3), ("1e-0x2", 2), (".5E+0X4", 2), ("3.e0x-2", -6),
            ("2x1e0x0x10", 32), ("1e0xexp(0)", 1), ("5e-2x2e+1", 1),
            ("0x1e0x2", 960), ("1.5e0 x 2", 3),
        ]:
            with self.subTest(expression=expression):
                self.assertAlmostEqual(calc.evaluate_expression(expression), expected)

    def test_compact_hex_multiplication(self):
        for expr, expected in [
            ("2x0x10", 32), ("2X0Xff", 510), ("0xFFx2", 510),
            ("0x2x0x3", 6), ("2x0x10x2", 64), ("0xFF x -2", -510),
            ("10x2", 20), ("2x0.0x2", 0), ("2 x exp(0)", 2),
        ]:
            with self.subTest(expr=expr):
                self.assertEqual(calc.evaluate_expression(expr), expected)

    def test_large_integer_arithmetic_in_basic_and_expression_modes(self):
        large = 2**53 + 1
        for command, op, a, b, expected in [
            ("1", "+", large, 2, large + 2),
            ("2", "-", large, large - 1, 1),
            ("3", "*", -large, 2, -2 * large),
            ("4", "/", large * 3, 3, large),
            ("4", "/", 5, 2, 2.5),
            ("5", "^", large, 1, large),
        ]:
            with self.subTest(command=command), patch("builtins.input", side_effect=[str(a), str(b)]):
                calc.handle_command(command)
                self.assertEqual(calc.calc_history[-1], f"{a} {op} {b} = {expected}")
                self.assertEqual(calc.evaluate_expression(f"({a}){op}{b}"), expected)
        with patch("builtins.input", side_effect=["2.5", "1e-2"]):
            self.assertEqual(calc.get_input(), (2.5, 0.01))

    def test_tangent_poles_report_an_error_without_adding_history(self):
        for mode, inputs in [
            ("degrees", ["90", "-90", "270", "450", "45+45"]),
            ("radians", ["pi/2", "-pi/2", "3*pi/2", "11*pi/2", "-13*pi/2", "99*pi/2"]),
        ]:
            for angle in inputs:
                with self.subTest(mode=mode, angle=angle), patch.object(calc, "angle_mode", mode):
                    with redirect_stdout(io.StringIO()) as output:
                        self.assertIsNone(calc.evaluate_expression(f"tan({angle})"))
                    self.assertIn("undefined", output.getvalue().lower())
                    self.assertEqual(calc.calc_history, [])

    def test_degree_angles_reduce_full_turns_before_float_conversion(self):
        with patch.object(calc, "angle_mode", "degrees"):
            for expression, expected in [
                ("cos(360*10^18)", 1), ("tan(360*10^18+45)", 1),
                ("sin(-360*10^18-30)", -0.5), ("sin(360*10^400+90)", 1),
                ("cos(3.6e20)", 1), ("sin(1e-20)", math.radians(1e-20)),
            ]:
                with self.subTest(expression=expression):
                    self.assertTrue(math.isclose(calc.evaluate_expression(expression), expected))
            self.assertIsNone(calc.evaluate_expression("tan(360*10^18+90)"))

    def test_tangent_preserves_valid_angles_near_poles(self):
        with patch.object(calc, "angle_mode", "degrees"):
            self.assertGreater(calc.evaluate_expression("tan(89.999999)"), 0)
            self.assertLess(calc.evaluate_expression("tan(90.000001)"), 0)
            self.assertAlmostEqual(calc.evaluate_expression("tan(45)"), 1)
            self.assertAlmostEqual(calc.evaluate_expression("sin(90)"), 1)
        with patch.object(calc, "angle_mode", "radians"):
            self.assertAlmostEqual(calc.evaluate_expression("tan(90)"), math.tan(90))

    def test_radian_tangent_keeps_close_and_large_values(self):
        with patch.object(calc, "angle_mode", "radians"):
            for x in (11 * math.pi / 2 - 1e-12, 11 * math.pi / 2 + 1e-12, 1e20):
                with self.subTest(x=x):
                    self.assertEqual(calc.evaluate_expression(f"tan({x!r})"), math.tan(x))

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
                     "pow(2, 3, 5)", "round(2, ndigits=3)", "0^-1",
                     "1e309", "1e300 * 1e300", "(1e300 * 1e300) * 0",
                     "2 + 3\n", "0x+1", "0x + 1"):
            with self.subTest(expr=expr):
                self.assertIsNone(calc.evaluate_expression(expr))
        self.assertEqual(calc.calc_history, [])
        self.assertEqual(calc.evaluate_expression("factorial(5.0)"), 120)

    def test_history_and_large_integer_evaluation(self):
        self.assertEqual(calc.evaluate_expression("  2^3  "), 8)
        self.assertEqual(calc.evaluate_expression("2 x 3"), 6)
        big = calc.evaluate_expression("factorial(1000) * factorial(1000)")
        self.assertEqual(big, math.factorial(1000) * math.factorial(1000))
        self.assertEqual(calc.calc_history, [
            "2^3 = 8",
            "2 x 3 = 6",
            "factorial(1000) * factorial(1000) = 1.619155e+5135",
        ])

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

    def test_case_insensitive_commands_and_safe_clear(self):
        with patch.object(calc, "angle_mode", "radians"), patch.object(calc, "sci_mode", False):
            self.assertTrue(calc.handle_command("M"))
            self.assertEqual(calc.angle_mode, "degrees")
            self.assertTrue(calc.handle_command("S"))
            self.assertTrue(calc.sci_mode)
            calc.calc_history.append("1 + 1 = 2")
            self.assertTrue(calc.handle_command("H"))
            self.assertTrue(calc.handle_command("C"))
            self.assertEqual(calc.calc_history, [])
            with patch("builtins.input", return_value="BACK"):
                self.assertTrue(calc.handle_command("6"))
            with patch.object(calc, "clear_screen") as mock_clear:
                self.assertTrue(calc.handle_command("CL"))
                mock_clear.assert_called_once()
            self.assertFalse(calc.handle_command("X"))

    def test_banner_matches_angle_mode(self):
        with patch.object(calc, "angle_mode", "radians"):
            buf = io.StringIO()
            with redirect_stdout(buf):
                calc.print_banner()
            self.assertIn("sin(pi/2)", buf.getvalue())
            self.assertNotIn("sin(90)", buf.getvalue())
        with patch.object(calc, "angle_mode", "degrees"):
            buf = io.StringIO()
            with redirect_stdout(buf):
                calc.print_banner()
            self.assertIn("sin(90)", buf.getvalue())

    def test_get_input_and_basic_operation_guards(self):
        for raw in ("nan", "inf", "-inf"):
            with patch("builtins.input", side_effect=[raw, "1"]):
                self.assertEqual(calc.get_input(), (None, None))
            with patch("builtins.input", side_effect=["1", raw]):
                self.assertEqual(calc.get_input(), (None, None))

        calc.basic_operation("*", 1e300, 1e300, lambda: 1e300 * 1e300)
        self.assertEqual(calc.calc_history, [])

        with patch.object(calc, "format_result", wraps=calc.format_result) as mock_fmt:
            calc.basic_operation("+", 2.0, 3.0, lambda: 5.0)
            mock_fmt.assert_called_once_with(5.0)
        self.assertEqual(calc.calc_history, ["2.0 + 3.0 = 5"])

    def test_clear_screen_avoids_os_system_when_non_tty(self):
        with patch("sys.stdout.isatty", return_value=False), patch("os.system") as mock_sys:
            calc.clear_screen()
            mock_sys.assert_not_called()

        buf = io.StringIO()
        with patch("os.name", "posix"), patch.object(buf, "isatty", return_value=True), redirect_stdout(buf):
            calc.clear_screen()
        self.assertEqual(buf.getvalue(), "\033[2J\033[H")

        with patch("os.name", "nt"), patch("sys.stdout.isatty", return_value=True), patch("subprocess.run") as mock_run:
            calc.clear_screen()
            mock_run.assert_called_once_with(["cmd", "/c", "cls"], check=False)

    def test_safe_eval_strips_leading_whitespace(self):
        self.assertEqual(calc.safe_eval("  2 + 3  ", {}), 5)
