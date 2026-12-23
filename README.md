# CalcPro

> A command-line scientific calculator with basic, expression, and scientific modes, plus guarded mathematical-expression evaluation.

## Features

- Basic arithmetic: addition, subtraction, multiplication, division, exponentiation
- Expression mode for direct mathematical input
- Scientific functions including trigonometry, logarithms, roots, hyperbolic functions, rounding, and factorial
- Degree/radian toggle for trigonometric functions
- Scientific-notation display toggle
- Calculation history
- Built-in help and demo mode
- Colorized terminal interface

## Expression syntax

Examples:

```text
3 + 5 * 2
sqrt(16) + 2^3
sin(pi/2)
log10(1000)
pi * 2
2 x exp(1)
pow(2, 3) % 5
(sqrt(16) + 2^3) / factorial(3)
```

`^` is converted to Python exponentiation for expression evaluation, and `x` is accepted as a multiplication symbol (hex literals like `0x10` are preserved). Trigonometric functions default to radians; use `m` to toggle degrees for inputs like `sin(90)`.

## Safety and validation

CalcPro evaluates a restricted set of mathematical operations directly from the Python syntax tree.

The evaluator enforces these limits.

- Maximum expression length: `500` characters
- Maximum AST node count: `200`
- Maximum AST nesting depth: `50`
- Finite numeric constants only (booleans, complex literals, `nan`, and `inf` are rejected)
- Named functions/constants must come from the allowlist
- Function calls are limited to positional arguments and at most two arguments
- Factorials accept whole numbers from 0 to 1,000
- Both `^` and `pow` check the exponent magnitude and estimated result size before exponentiation

These controls reduce the risk of pathological or unintended expressions, but the application should still be treated as a local calculator rather than a security sandbox.

## Installation

Python 3.8+ is recommended.

Run directly:

```bash
python CalcPro.py
```

## Main commands

Commands (and `back` inside sub-modes) are case-insensitive.

| Command | Action |
|---|---|
| `1`–`5` | Basic arithmetic |
| `6` | Basic mode |
| `7` | Expression mode |
| `8` | Scientific mode |
| `h` | Show history |
| `c` | Clear history |
| `cl` | Clear screen |
| `?` | Help |
| `m` | Toggle degree/radian mode |
| `s` | Toggle scientific notation |
| `demo` | Run demo |
| `x` | Exit |

## Development

The repository includes focused unit tests for the expression evaluator's safety behavior:

```bash
python -m unittest discover -s tests
```

GitHub Actions also runs the test suite.

## License

See [LICENSE](LICENSE).
