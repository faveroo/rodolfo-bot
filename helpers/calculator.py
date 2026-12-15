"""Small arithmetic evaluator; Discord input never executes Python code."""
import ast
import math
import operator

OPS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod, ast.Pow: operator.pow,
}


def calculate(expression: str) -> int | float:
    expression = expression.strip()
    if not 1 <= len(expression) <= 120:
        raise ValueError("Expressão vazia ou longa demais.")
    try:
        tree = ast.parse(expression, mode="eval")
        if sum(1 for _ in ast.walk(tree)) > 64:
            raise ValueError("Expressão complexa demais.")
        return _visit(tree.body)
    except (SyntaxError, ArithmeticError, RecursionError) as exc:
        raise ValueError("Expressão matemática inválida.") from exc


def _visit(node: ast.AST) -> int | float:
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        value = node.value
    elif isinstance(node, ast.UnaryOp) and type(node.op) in (ast.UAdd, ast.USub):
        operand = _visit(node.operand)
        value = operand if isinstance(node.op, ast.UAdd) else -operand
    elif isinstance(node, ast.BinOp) and type(node.op) in OPS:
        left, right = _visit(node.left), _visit(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 16:
            raise ValueError("Expoente deve estar entre -16 e 16.")
        value = OPS[type(node.op)](left, right)
    else:
        raise ValueError("Use apenas números, operadores e parênteses.")
    if type(value) not in (int, float) or not math.isfinite(value) or abs(value) > 10**18:
        raise ValueError("Resultado fora da faixa permitida.")
    return value
