"""Two-operand arithmetic, no eval or arbitrary code execution."""
from decimal import Decimal, localcontext

SYMBOLS = {'add': '+', 'subtract': '-', 'multiply': 'x', 'divide': '/'}

def calculate(operation, a, b):
    a, b = Decimal(a), Decimal(b)
    if not a.is_finite() or not b.is_finite():
        raise ValueError('Use finite numbers.')
    with localcontext() as ctx:
        ctx.prec = 32
        if operation == 'add': result = a + b
        elif operation == 'subtract': result = a - b
        elif operation == 'multiply': result = a * b
        elif operation == 'divide':
            if b == 0: raise ValueError('Cannot divide by zero.')
            result = a / b
        else: raise ValueError('Unsupported operation.')
    return result

def format_number(value):
    s = format(value, 'f')
    return s.rstrip('0').rstrip('.') if '.' in s else s

def equation(operation, a, b, result):
    return f'{format_number(Decimal(a))} {SYMBOLS[operation]} {format_number(Decimal(b))} = {format_number(result)}'
