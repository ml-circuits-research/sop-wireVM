"""The answer formulas and conditions of a teaching spec: small arithmetic over named number slots.

    answer="x % y"            require="x % y != 0 and x > y"            answer="max(x * y, z)"

A formula is parsed with Python's own parser and evaluated by the walk below, which allows only numbers, slot
names, + - * / // % **, comparisons, and/or/not, and the functions in FUNCTIONS. It never calls a TWire: the
label of a problem comes from the spec, the trace from the search, and a bug in the TWire's code shows up as a
trace that does not reach the label instead of as a wrong label.
"""
import ast
import math
import operator

BINARY = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
          ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod, ast.Pow: operator.pow}
COMPARE = {ast.Eq: operator.eq, ast.NotEq: operator.ne, ast.Lt: operator.lt, ast.LtE: operator.le,
           ast.Gt: operator.gt, ast.GtE: operator.ge}
FUNCTIONS = {'max': max, 'min': min, 'abs': abs, 'floor': math.floor, 'ceil': math.ceil}


class FormulaError(ValueError):
    pass


def evaluate(text, values):
    """The value of a formula for {slot: number}."""
    try:
        tree = ast.parse(text, mode='eval')
    except SyntaxError as e:
        raise FormulaError(f'cannot read the formula "{text}": {e.msg}')
    return _walk(tree.body, values, text)


def names(text):
    """The slot names a formula uses."""
    return {n.id for n in ast.walk(ast.parse(text, mode='eval')) if isinstance(n, ast.Name) and n.id not in FUNCTIONS}


def _walk(node, values, text):
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return node.value
    if isinstance(node, ast.Name):
        if node.id not in values:
            raise FormulaError(f'"{text}": no number slot named {node.id}')
        return values[node.id]
    if isinstance(node, ast.BinOp) and type(node.op) in BINARY:
        a, b = _walk(node.left, values, text), _walk(node.right, values, text)
        if isinstance(node.op, (ast.Div, ast.FloorDiv, ast.Mod)) and b == 0:
            raise FormulaError(f'"{text}": division by zero for {values}')
        return BINARY[type(node.op)](a, b)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -_walk(node.operand, values, text)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
        return not _walk(node.operand, values, text)
    if isinstance(node, ast.BoolOp):
        parts = [_walk(v, values, text) for v in node.values]
        return all(parts) if isinstance(node.op, ast.And) else any(parts)
    if isinstance(node, ast.Compare) and all(type(op) in COMPARE for op in node.ops):
        left = _walk(node.left, values, text)
        for op, right_node in zip(node.ops, node.comparators):
            right = _walk(right_node, values, text)
            if not COMPARE[type(op)](left, right):
                return False
            left = right
        return True
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in FUNCTIONS and not node.keywords:
        return FUNCTIONS[node.func.id](*[_walk(a, values, text) for a in node.args])
    raise FormulaError(f'"{text}": not allowed in a formula: {ast.dump(node)[:60]}')
