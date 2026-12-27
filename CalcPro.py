import ast
import math
import operator
import os
import re
import subprocess
import sys

# Global configuration
angle_mode = 'radians'
sci_mode = False
calc_history = []
MAX_FACTORIAL = 1000
MAX_EXPONENT = 1000
MAX_POWER_DIGITS = 1000

# Color constants
GREEN = "\033[92m"
RED = "\033[91m"
BLUE = "\033[94m"
YELLOW = "\033[93m"
CYAN = "\033[96m"
MAGENTA = "\033[95m"
RESET = "\033[0m"

# Function suggestions and help
suggestions = {
    "sin": "sin(angle) — sine of angle",
    "cos": "cos(angle) — cosine of angle",
    "tan": "tan(angle) — tangent of angle",
    "asin": "asin(x) — arc sine of x",
    "acos": "acos(x) — arc cosine of x",
    "atan": "atan(x) — arc tangent of x",
    "sinh": "sinh(x) — hyperbolic sine",
    "cosh": "cosh(x) — hyperbolic cosine",
    "tanh": "tanh(x) — hyperbolic tangent",
    "sqrt": "sqrt(x) — square root of x",
    "cbrt": "cbrt(x) — cube root of x",
    "log": "log(x) — natural logarithm",
    "log10": "log10(x) — base-10 logarithm",
    "log2": "log2(x) — base-2 logarithm",
    "exp": "exp(x) — e raised to power x",
    "pi": "pi — constant π (3.14159...)",
    "e": "e — Euler's constant (2.71828...)",
    "pow": "pow(x,y) — x raised to power y",
    "abs": "abs(x) — absolute value of x",
    "ceil": "ceil(x) — ceiling function",
    "floor": "floor(x) — floor function",
    "round": "round(x) — round to nearest integer",
    "^": "a ^ b — exponentiation (same as a**b)",
    "factorial": "factorial(n) — factorial of n"
}

def print_banner():
    """Display the main calculator banner with options."""
    trig_example = "sin(90)" if angle_mode == 'degrees' else "sin(pi/2)"
    print(f"""
{YELLOW}█▀██████▀█▄▀▀█▀▀▀▀█▀▀▀▄▀█▀▀▄▀█▄▀▀▄▀█▀▀▄▀▀▄▀██▀██▀███████{RESET}
{YELLOW}█▀███████████████▀▀██████████▄▀▀▄▀████████▄▄████████████{RESET}
{CYAN}
░█████╗░░█████╗░██╗░░░░░░█████╗░██████╗░██████╗░░█████╗░
██╔══██╗██╔══██╗██║░░░░░██╔══██╗██╔══██╗██╔══██╗██╔══██╗
██║░░╚═╝███████║██║░░░░░██║░░╚═╝██████╔╝██████╔╝██║░░██║
██║░░██╗██╔══██║██║░░░░░██║░░██╗██╔═══╝░██╔══██╗██║░░██║
╚█████╔╝██║░░██║███████╗╚█████╔╝██║░░░░░██║░░██║╚█████╔╝
░╚════╝░╚═╝░░╚═╝╚══════╝░╚════╝░╚═╝░░░░░╚═╝░░╚═╝░╚════╝░
{RESET}
{YELLOW}█▀███████████████▀▀█▀▄█▀███▀▀▀█▀▄█▀█▀█▄▀▄▀█▄▀▀█▀▀▀▀█▀▄▄▀{RESET}
{YELLOW}█▀█████████████▀▀█▀▄▀▄▀█▀▀▀▀███████████▀▀▀█▀▄█▀▄████████{RESET}
{BLUE}# OPERATION MODES:{RESET}
{CYAN}[1] Addition [2] Subtraction [3] Multiplication [4] Division [5] Exponentiation
[6] Basic Mode [7] Expression Mode [8] Scientific Mode{RESET}
{BLUE}# ADVANCED OPTIONS:{RESET}
{CYAN}[h] History [c] Clear History [?] Help/Functions [m] Toggle Deg/Rad [s] Sci-Notation
[cl] Clear Screen [demo] Demo Mode [x] Exit{RESET}
{GREEN}# Expression Examples:{RESET} 3+5*2, 2^3, sqrt(16), {trig_example}, log(100), pi*2
{GREEN}Enter expressions directly or use numbered options above^^{RESET}
""")

def clear_screen():
    """Clear the terminal screen without invoking an unnecessary shell."""
    if not sys.stdout.isatty():
        return
    if os.name == 'nt':
        try:
            subprocess.run(['cmd', '/c', 'cls'], check=False)
        except OSError:
            pass
    else:
        print("\033[2J\033[H", end="", flush=True)

def _read_number(prompt):
    text = input(prompt)
    try:
        return int(text, 10)
    except ValueError:
        value = float(text)
        if not math.isfinite(value):
            raise ValueError("Expected a finite number")
        return value

def _divide(a, b):
    # Keep an exact integral quotient even beyond floating-point precision.
    if isinstance(a, int) and isinstance(b, int):
        quotient, remainder = divmod(a, b)
        if remainder == 0:
            return quotient
    return a / b

def get_input():
    """Get two numbers from user with error handling."""
    try:
        a = _read_number(f"{YELLOW}# Enter First Number: {RESET}")
        b = _read_number(f"{YELLOW}# Enter Second Number: {RESET}")
        return a, b
    except ValueError:
        print(f"{RED}# Invalid input. Please enter numeric values!{RESET}")
        return None, None
    except (KeyboardInterrupt, EOFError):
        print()
        return None, None

def _is_tangent_pole(x, degrees):
    if degrees:
        return x % 180 == 90
    # Remainders can drift for expressions such as 11*pi/2. Rebuild the
    # nearest quarter turn and compare exactly to keep adjacent floats valid.
    # Beyond this range consecutive floats can be a whole radian apart.
    if not isinstance(x, float) or abs(x) >= 2**52 or not math.isfinite(x):
        return False
    quarter_turn = math.pi / 2
    turns = round(x / quarter_turn)
    return turns % 2 == 1 and x == turns * quarter_turn

def wrap_trig(fn):
    """Wrap trigonometric functions to handle degree/radian mode."""
    def evaluate(x):
        degrees = angle_mode == 'degrees'
        if degrees:
            # Reduce before converting to radians. Converting a large integer
            # to float first can discard the entire angle after full turns.
            if isinstance(x, int):
                x = (x + 180) % 360 - 180
            else:
                x = math.remainder(x, 360.0)
        if fn is math.tan and _is_tangent_pole(x, degrees):
            raise ValueError("Tangent is undefined at this angle.")
        return fn(math.radians(x) if degrees else x)

    return evaluate

def wrap_inv_trig(fn):
    """Wrap inverse trigonometric functions to return degrees or radians."""
    return lambda x: math.degrees(fn(x)) if angle_mode == 'degrees' else fn(x)

def _format_large_int_sci(value):
    """Format arbitrarily large integers in scientific notation without float/str limits."""
    sign = "-" if value < 0 else ""
    magnitude = abs(value)
    log10_val = math.log10(magnitude)
    exp = math.floor(log10_val)
    mantissa = round(10 ** (log10_val - exp), 6)
    if mantissa >= 10.0:
        mantissa /= 10.0
        exp += 1
    elif mantissa < 1.0:
        mantissa *= 10.0
        exp -= 1
    return f"{sign}{mantissa:.6f}e+{exp:02d}"

def format_result(value):
    """Format result based on scientific notation setting."""
    if isinstance(value, bool) or not isinstance(value, (int, float, complex)):
        raise ValueError(f"Expression did not evaluate to a number (got {type(value).__name__}).")
    if isinstance(value, complex):
        if not (math.isfinite(value.real) and math.isfinite(value.imag)):
            raise ValueError("Result must be a finite number.")
        return str(value)
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("Result must be a finite number.")
        if sci_mode:
            return f"{value:.6e}"
        if value.is_integer():
            return str(int(value))
        return str(value)
    if sci_mode:
        try:
            return f"{value:.6e}"
        except OverflowError:
            return _format_large_int_sci(value)
    try:
        return str(value)
    except ValueError:
        return _format_large_int_sci(value)

def is_parentheses_balanced(expr):
    """Check if parentheses are balanced in expression."""
    stack = []
    for char in expr:
        if char == '(': stack.append(char)
        elif char == ')':
            if not stack:
                return False
            stack.pop()
    return not stack

def factorial(n):
    """Calculate factorial of n with safety bounds."""
    if isinstance(n, bool) or not isinstance(n, (int, float)):
        raise ValueError("# Factorial requires a numeric argument!")
    if isinstance(n, float) and not math.isfinite(n):
        raise ValueError("# Factorial requires a finite numeric argument!")
    if n < 0 or (isinstance(n, float) and not n.is_integer()):
        raise ValueError("# Factorial is only defined for non-negative integers!")
    n_int = int(n)
    if n_int > MAX_FACTORIAL:
        raise ValueError(f"# Factorial input too large (max {MAX_FACTORIAL})!")
    return math.factorial(n_int)

def cbrt(x):
    """Calculate cube root of x."""
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        raise ValueError("cbrt requires a numeric argument!")
    if hasattr(math, "cbrt"):
        return math.cbrt(x)
    return x ** (1/3) if x >= 0 else -((-x) ** (1/3))

def safe_pow(base, exp, mod=None):
    """Safely compute base ** exp with exponent and magnitude guards."""
    if mod is not None:
        raise ValueError("Three-argument pow() is not supported!")
    if type(base) not in (int, float, complex) or type(exp) not in (int, float):
        raise ValueError("Power requires numeric operands!")
    if isinstance(base, complex):
        if not (math.isfinite(base.real) and math.isfinite(base.imag)):
            raise ValueError("Power base must be finite!")
    elif isinstance(base, float) and not math.isfinite(base):
        raise ValueError("Power base must be finite!")
    if isinstance(exp, float) and not math.isfinite(exp):
        raise ValueError("Power exponent must be finite!")
    if not -MAX_EXPONENT <= exp <= MAX_EXPONENT:
        raise ValueError(f"Exponent magnitude too large (max {MAX_EXPONENT})!")
    if abs(base) > 1 and exp > 0 and exp * math.log10(abs(base)) >= MAX_POWER_DIGITS:
        raise OverflowError("Exponentiation result is too large!")
    return base ** exp

def normalize_multiplication(expr):
    """Replace standalone multiplication 'x' without breaking identifiers or hex literals."""
    def _replace(match):
        if match["literal"] is not None:
            return match["literal"] + ("*" if match["multiply"] else "")
        return "*"

    # Match whole operands before looking for a following multiplication
    # sign. The zero in 1e0x2 ends an exponent, but 2x0x10 starts a hex operand.
    pattern = (
        r'(?<![0-9.])(?P<literal>'
        r'0[xX](?:[0-9a-fA-F]+|(?=\s*[+\-]))'
        r'|(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)[eE][+\-]?[0-9]+)'
        r'(?P<multiply>\s*[xX]\s*(?=[0-9a-zA-Z.(+\-]))?'
        r'|(?<=[0-9)])\s*[xX]\s*(?=[0-9a-zA-Z.(+\-])'
        r'|(?<=[0-9a-zA-Z_)])\s+[xX]\s+(?=[a-zA-Z0-9.(+\-])'
    )
    return re.sub(pattern, _replace, expr)

def safe_eval(expr, allowed_names, max_depth=50, max_nodes=200):
    """Safely evaluate basic mathematical expressions with custom function support."""
    if len(expr) > 500:
        raise ValueError("Expression is too long.")
    tree = ast.parse(expr.strip(), mode="eval")
    if sum(1 for _ in ast.walk(tree)) > max_nodes:
        raise ValueError("Expression is too complex.")

    bin_ops = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: _divide,
        ast.FloorDiv: operator.floordiv,
        ast.Mod: operator.mod,
        ast.Pow: safe_pow,
    }
    unary_ops = {
        ast.UAdd: operator.pos,
        ast.USub: operator.neg,
    }

    def _eval(node, depth=0):
        if depth >= max_depth:
            raise ValueError("Expression is too deeply nested.")
        if isinstance(node, ast.Expression):
            return _eval(node.body, depth + 1)
        if isinstance(node, ast.Constant):
            if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
                raise ValueError(f"Unsupported constant type: {type(node.value).__name__}")
            if isinstance(node.value, float) and not math.isfinite(node.value):
                raise ValueError("Non-finite numeric constants are not allowed.")
            return node.value
        if isinstance(node, ast.Name):
            if node.id not in allowed_names:
                raise NameError(f"Unknown function or constant: {node.id}")
            return allowed_names[node.id]
        if isinstance(node, ast.UnaryOp):
            op_fn = unary_ops.get(type(node.op))
            if op_fn is None:
                raise ValueError(f"Unsafe operator: {type(node.op).__name__}")
            return op_fn(_eval(node.operand, depth + 1))
        if isinstance(node, ast.BinOp):
            op_fn = bin_ops.get(type(node.op))
            if op_fn is None:
                raise ValueError(f"Unsafe operator: {type(node.op).__name__}")
            left = _eval(node.left, depth + 1)
            right = _eval(node.right, depth + 1)
            return op_fn(left, right)
        if isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name) or node.func.id not in allowed_names:
                raise NameError(f"Unknown function: {getattr(node.func, 'id', None)}")
            if node.keywords or len(node.args) > 2:
                raise ValueError("Use at most two positional arguments.")
            func = allowed_names[node.func.id]
            if func is pow:
                func = safe_pow
            if not callable(func):
                raise TypeError(f"'{node.func.id}' is not callable")
            args = [_eval(arg, depth + 1) for arg in node.args]
            return func(*args)
        raise ValueError(f"Unsafe node: {type(node).__name__}")

    return _eval(tree)

def evaluate_expression(expr):
    """Evaluate mathematical expression safely with extended functions."""
    if expr and len(expr) > 500:
        print(f"{RED}# Error: Expression is too long.{RESET}")
        return
    if not expr or not expr.strip():
        print(f"{RED}# Error: Empty expression!{RESET}")
        return

    # Tightened regex - only allow safe mathematical characters (including ',' and '%')
    if not re.fullmatch(r'[0-9a-zA-Z+\-*/.^(),% ]+', expr):
        print(f"{RED}# Error: Invalid characters in expression!{RESET}")
        return

    original_expr = expr.strip()

    # Pre-process standalone multiplication 'x' to '*' without corrupting identifiers or hex literals
    validation_expr = normalize_multiplication(original_expr)

    if not is_parentheses_balanced(original_expr):
        print(f"{RED}# Error: Unmatched parentheses in expression!{RESET}")
        return

    try:
        # Replace common operators
        parsed_expr = validation_expr.replace('^', '**')

        # Extended allowed functions
        allowed_names = {
            # Basic math
            "sqrt": math.sqrt, "pow": safe_pow, "abs": abs,
            "ceil": math.ceil, "floor": math.floor, "round": round,
            "factorial": factorial, "cbrt": cbrt,
            # Trigonometric functions
            "sin": wrap_trig(math.sin), "cos": wrap_trig(math.cos), "tan": wrap_trig(math.tan),
            "asin": wrap_inv_trig(math.asin), "acos": wrap_inv_trig(math.acos), "atan": wrap_inv_trig(math.atan),
            "sinh": math.sinh, "cosh": math.cosh, "tanh": math.tanh,
            # Logarithmic and exponential
            "log": math.log, "log10": math.log10, "log2": math.log2, "exp": math.exp,
            # Constants
            "pi": math.pi, "e": math.e
        }

        result = safe_eval(parsed_expr, allowed_names)
        display = format_result(result)
        print(f"{GREEN}# Result: {display}{RESET}")
        calc_history.append(f"{original_expr} = {display}")
        return result

    except ZeroDivisionError:
        print(f"{RED}# Error: Cannot divide by zero!{RESET}")
    except ValueError as e:
        print(f"{RED}# Error: {e}{RESET}")
    except NameError as e:
        print(f"{RED}# Error: Unknown function or variable! {e}{RESET}")
    except SyntaxError:
        print(f"{RED}# Error: Invalid syntax in expression!{RESET}")
    except RecursionError:
        print(f"{RED}# Error: Expression too complex (recursion depth exceeded)!{RESET}")
    except Exception as e:
        print(f"{RED}# Error: {e}{RESET}")
    return None

def basic_operation(op_name, a, b, operation):
    """Perform basic operation with formatting."""
    try:
        result = operation()
        display = format_result(result)
        print(f"{GREEN}# Result: {a} {op_name} {b} = {display}{RESET}")
        calc_history.append(f"{a} {op_name} {b} = {display}")
    except ZeroDivisionError:
        print(f"{RED}# Error: Cannot divide by zero!{RESET}")
    except Exception as e:
        print(f"{RED}# Error: {e}{RESET}")
def demo_mode():
    """Run demonstration of calculator features."""
    print(f"{CYAN}=== CALCULATOR DEMO MODE ==={RESET}")
    demo_expressions = [
        "2 + 3 * 4",
        "sqrt(16) + 2^3",
        "sin(90) + cos(0)" if angle_mode == 'degrees' else "sin(pi/2) + cos(0)",
        "log10(100) + log(e)",
        "factorial(5) / 10",
        "pi * 2"
    ]
    for expr in demo_expressions:
        print(f"{YELLOW}# Demo: {expr}{RESET}")
        evaluate_expression(expr)
        print()
def handle_command(cmd):
    """Handle user commands and operations."""
    global angle_mode, sci_mode
    cmd_stripped = cmd.strip()
    cmd_lower = cmd_stripped.lower()
    if cmd_lower == '1': # Addition
        a, b = get_input()
        if a is not None:
            basic_operation('+', a, b, lambda: a + b)
    elif cmd_lower == '2': # Subtraction
        a, b = get_input()
        if a is not None:
            basic_operation('-', a, b, lambda: a - b)
    elif cmd_lower == '3': # Multiplication
        a, b = get_input()
        if a is not None:
            basic_operation('*', a, b, lambda: a * b)
    elif cmd_lower == '4': # Division
        a, b = get_input()
        if a is not None:
            basic_operation('/', a, b, lambda: _divide(a, b))
    elif cmd_lower == '5': # Exponentiation
        a, b = get_input()
        if a is not None:
            basic_operation('^', a, b, lambda: safe_pow(a, b))
    elif cmd_lower == '6': # Basic Mode
        print(f"{CYAN}=== BASIC CALCULATOR MODE ==={RESET}")
        print("# Select operation: [1]+ [2]- [3]* [4]/ [5]^ [back] Return :")
        while True:
            try:
                sub_cmd = input(f"{YELLOW}# Basic: {RESET}").strip()
            except (KeyboardInterrupt, EOFError):
                print()
                break
            if sub_cmd.lower() == 'back':
                break
            elif sub_cmd in ['1', '2', '3', '4', '5']:
                handle_command(sub_cmd)
            else:
                print(f"{RED}# Invalid option. Use 1-5 or 'back'{RESET}")
    elif cmd_lower == '7': # Expression Mode
        print(f"{CYAN}=== EXPRESSION CALCULATOR MODE ==={RESET}")
        print("# Enter mathematical expressions (type 'back' to return):")
        while True:
            try:
                expr = input(f"{YELLOW}Expression>> {RESET}").strip()
            except (KeyboardInterrupt, EOFError):
                print()
                break
            if expr.lower() == 'back':
                break
            evaluate_expression(expr)
    elif cmd_lower == '8': # Scientific Mode
        print(f"{CYAN}=== SCIENTIFIC CALCULATOR MODE ==={RESET}")
        print("# Advanced functions available. Type '?' for help or 'back' to return:")
        while True:
            try:
                expr = input(f"{YELLOW}Scientific>>> {RESET}").strip()
            except (KeyboardInterrupt, EOFError):
                print()
                break
            if expr.lower() == 'back':
                break
            elif expr == '?':
                print(f"{GREEN}# Scientific Functions:{RESET}")
                for k, v in suggestions.items():
                    print(f"{CYAN}- {v}{RESET}")
            else:
                evaluate_expression(expr)
    elif cmd_lower == 'h': # History
        if not calc_history:
            print(f"{YELLOW}# No calculation history yet.{RESET}")
        else:
            print(f"{GREEN}=== CALCULATION HISTORY ==={RESET}")
            for i, h in enumerate(calc_history, 1):
                print(f"{CYAN}{i:2d}. {h}{RESET}")
    elif cmd_lower == 'c': # Clear History
        calc_history.clear()
        print(f"{GREEN}# History cleared.{RESET}")
    elif cmd_lower == 'cl': # Clear Screen
        clear_screen()
        print_banner()
    elif cmd_lower == '?': # Help
        print(f"{GREEN}=== AVAILABLE FUNCTIONS ==={RESET}")
        for k, v in suggestions.items():
            print(f"{CYAN}- {v}{RESET}")
    elif cmd_lower == 'm': # Toggle Angle Mode
        angle_mode = 'degrees' if angle_mode == 'radians' else 'radians'
        print(f"{GREEN}# Angle mode set to: {YELLOW}{angle_mode}{RESET}")
    elif cmd_lower == 's': # Toggle Scientific Notation
        sci_mode = not sci_mode
        print(f"{GREEN}# Scientific notation: {YELLOW}{'ON' if sci_mode else 'OFF'}{RESET}")
    elif cmd_lower == 'demo': # Demo Mode
        demo_mode()
    elif cmd_lower == 'x': # Exit
        print(f"{CYAN}# Exiting Calculator. See you next time. Goodbye! :){RESET}")
        return False
    else: # Treat as expression
        evaluate_expression(cmd_stripped)
    return True
def main():
    """Main calculator function."""
    clear_screen()
    print_banner()
    print(f"{GREEN}# Calculator started successfully! All features available.{RESET}")
    print(f"{YELLOW}# Current settings: Angle mode = {angle_mode}, Scientific notation = {'ON' if sci_mode else 'OFF'}{RESET}\n")
    while True:
        try:
            cmd = input(f"{BLUE}Calculator> {RESET}").strip()
            if not cmd:
                continue
            if not handle_command(cmd):
                break
        except (KeyboardInterrupt, EOFError):
            print(f"\n{CYAN}# Exiting Calculator. Goodbye! :){RESET}")
            break
        except Exception as e:
            print(f"{RED}# Unexpected error: {e}{RESET}")
if __name__ == '__main__':
    main()
