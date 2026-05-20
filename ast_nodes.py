"""AST 节点定义"""

from dataclasses import dataclass, field
from typing import Any


# --- 表达式节点 ---

@dataclass
class NumberLit:
    value: int | float

@dataclass
class StringLit:
    value: str

@dataclass
class BoolLit:
    value: bool

@dataclass
class NoneLit:
    pass

@dataclass
class Identifier:
    name: str

@dataclass
class UnaryOp:
    op: str          # '-', '非', '!'
    operand: Any     # Expr

@dataclass
class BinaryOp:
    op: str          # '+', '-', '*', '/', '%', '**', '==', '!=', '<', '>', '<=', '>=', '并且', '或者'
    left: Any        # Expr
    right: Any       # Expr

@dataclass
class CallExpr:
    callee: Any      # Expr (通常是 Identifier)
    args: list       # list[Expr]

@dataclass
class IndexExpr:
    obj: Any         # Expr
    index: Any       # Expr

@dataclass
class ListLit:
    elements: list   # list[Expr]

@dataclass
class DictLit:
    pairs: list      # list[tuple[Expr, Expr]]

@dataclass
class FuncExpr:
    params: list[str]
    body: list       # list[Stmt]


# --- 语句节点 ---

@dataclass
class ExprStmt:
    expr: Any        # Expr

@dataclass
class AssignStmt:
    name: str
    value: Any       # Expr

@dataclass
class AugAssignStmt:
    name: str
    op: str          # '+=', '-=', '*=', '/='
    value: Any       # Expr

@dataclass
class PrintStmt:
    args: list       # list[Expr]

@dataclass
class ReturnStmt:
    value: Any | None  # Expr | None

@dataclass
class IfStmt:
    condition: Any     # Expr
    then_body: list    # list[Stmt]
    elif_clauses: list  # list[tuple[Expr, list[Stmt]]]
    else_body: list    # list[Stmt]

@dataclass
class WhileStmt:
    condition: Any     # Expr
    body: list         # list[Stmt]

@dataclass
class ForStmt:
    var: str           # 循环变量名
    iterable: Any      # Expr
    body: list         # list[Stmt]

@dataclass
class FuncDef:
    name: str
    params: list[str]
    body: list         # list[Stmt]

@dataclass
class ClassDef:
    name: str
    body: list         # list[Stmt]

@dataclass
class ImportStmt:
    module: str
    alias: str | None  # 导入 ... 作为 ...

@dataclass
class FromImportStmt:
    module: str
    names: list[str]

@dataclass
class BreakStmt:
    pass

@dataclass
class ContinueStmt:
    pass

@dataclass
class Program:
    statements: list   # list[Stmt]
