"""语法分析器测试"""

import pytest
from zhlang.parser import Parser, ParseError
from zhlang import ast_nodes as ast


def _parse(source: str) -> ast.Program:
    return Parser.from_source(source).parse()


def _first_stmt(source: str):
    prog = _parse(source)
    assert len(prog.statements) >= 1
    return prog.statements[0]


# --- 表达式 ---

class TestExpressions:
    def test_number(self):
        stmt = _first_stmt('42')
        assert isinstance(stmt, ast.ExprStmt)
        assert isinstance(stmt.expr, ast.NumberLit)
        assert stmt.expr.value == 42

    def test_string(self):
        stmt = _first_stmt('"你好"')
        assert isinstance(stmt, ast.ExprStmt)
        assert isinstance(stmt.expr, ast.StringLit)
        assert stmt.expr.value == '你好'

    def test_boolean(self):
        stmt = _first_stmt('真')
        assert isinstance(stmt.expr, ast.BoolLit)
        assert stmt.expr.value is True

    def test_identifier(self):
        stmt = _first_stmt('变量')
        assert isinstance(stmt.expr, ast.Identifier)
        assert stmt.expr.name == '变量'

    def test_binary_add(self):
        stmt = _first_stmt('1 + 2')
        assert isinstance(stmt.expr, ast.BinaryOp)
        assert stmt.expr.op == '+'
        assert stmt.expr.left.value == 1
        assert stmt.expr.right.value == 2

    def test_precedence_mul_add(self):
        stmt = _first_stmt('1 + 2 * 3')
        expr = stmt.expr
        assert expr.op == '+'
        assert isinstance(expr.right, ast.BinaryOp)
        assert expr.right.op == '*'

    def test_precedence_power(self):
        stmt = _first_stmt('2 ** 3 ** 2')
        expr = stmt.expr
        assert expr.op == '**'

    def test_unary_minus(self):
        stmt = _first_stmt('-5')
        assert isinstance(stmt.expr, ast.UnaryOp)
        assert stmt.expr.op == '-'

    def test_grouped(self):
        stmt = _first_stmt('(1 + 2) * 3')
        expr = stmt.expr
        assert expr.op == '*'
        assert isinstance(expr.left, ast.BinaryOp)
        assert expr.left.op == '+'

    def test_comparison(self):
        stmt = _first_stmt('a == b')
        assert isinstance(stmt.expr, ast.BinaryOp)
        assert stmt.expr.op == '=='

    def test_logic(self):
        stmt = _first_stmt('真 并且 假 或者 真')
        expr = stmt.expr
        assert expr.op == '或者'

    def test_not(self):
        stmt = _first_stmt('非 真')
        assert isinstance(stmt.expr, ast.UnaryOp)
        assert stmt.expr.op == '非'

    def test_call(self):
        # 打印 是关键字，走 PrintStmt；用英文函数名测试 CallExpr
        stmt = _first_stmt('myFunc(1, 2)')
        assert isinstance(stmt.expr, ast.CallExpr)
        assert len(stmt.expr.args) == 2

    def test_index(self):
        stmt = _first_stmt('列表[0]')
        assert isinstance(stmt.expr, ast.IndexExpr)

    def test_list_literal(self):
        stmt = _first_stmt('[1, 2, 3]')
        assert isinstance(stmt.expr, ast.ListLit)
        assert len(stmt.expr.elements) == 3

    def test_dict_literal(self):
        stmt = _first_stmt('{"a": 1}')
        assert isinstance(stmt.expr, ast.DictLit)
        assert len(stmt.expr.pairs) == 1


# --- 语句 ---

class TestStatements:
    def test_assignment(self):
        stmt = _first_stmt('x = 10')
        assert isinstance(stmt, ast.AssignStmt)
        assert stmt.name == 'x'
        assert isinstance(stmt.value, ast.NumberLit)

    def test_print(self):
        stmt = _first_stmt('打印(42)')
        assert isinstance(stmt, ast.PrintStmt)
        assert len(stmt.args) == 1

    def test_return(self):
        stmt = _first_stmt('返回 1')
        assert isinstance(stmt, ast.ReturnStmt)
        assert isinstance(stmt.value, ast.NumberLit)

    def test_return_none(self):
        stmt = _first_stmt('返回')
        assert isinstance(stmt, ast.ReturnStmt)
        assert stmt.value is None

    def test_break_continue(self):
        prog = _parse('跳出\n继续')
        assert isinstance(prog.statements[0], ast.BreakStmt)
        assert isinstance(prog.statements[1], ast.ContinueStmt)

    def test_import(self):
        stmt = _first_stmt('导入 math')
        assert isinstance(stmt, ast.ImportStmt)
        assert stmt.module == 'math'

    def test_import_as(self):
        stmt = _first_stmt('导入 math 作为 m')
        assert isinstance(stmt, ast.ImportStmt)
        assert stmt.module == 'math'
        assert stmt.alias == 'm'

    def test_from_import(self):
        stmt = _first_stmt('从 math 导入 sin, cos')
        assert isinstance(stmt, ast.FromImportStmt)
        assert stmt.module == 'math'
        assert stmt.names == ['sin', 'cos']


# --- 控制流 ---

class TestControlFlow:
    def test_if(self):
        source = '如果 真:\n    打印(1)'
        stmt = _first_stmt(source)
        assert isinstance(stmt, ast.IfStmt)
        assert isinstance(stmt.condition, ast.BoolLit)
        assert len(stmt.then_body) == 1

    def test_if_else(self):
        source = '如果 真:\n    打印(1)\n否则:\n    打印(2)'
        stmt = _first_stmt(source)
        assert isinstance(stmt, ast.IfStmt)
        assert len(stmt.else_body) == 1

    def test_if_elif_else(self):
        source = '如果 真:\n    打印(1)\n否则如果 假:\n    打印(2)\n否则:\n    打印(3)'
        stmt = _first_stmt(source)
        assert len(stmt.elif_clauses) == 1
        assert len(stmt.else_body) == 1

    def test_while(self):
        source = '当 真:\n    打印(1)'
        stmt = _first_stmt(source)
        assert isinstance(stmt, ast.WhileStmt)
        assert len(stmt.body) == 1

    def test_for(self):
        source = '对于 x 在 [1, 2, 3]:\n    打印(x)'
        stmt = _first_stmt(source)
        assert isinstance(stmt, ast.ForStmt)
        assert stmt.var == 'x'
        assert len(stmt.body) == 1


# --- 函数 ---

class TestFunctions:
    def test_func_def(self):
        source = '定义 加(a, b):\n    返回 a + b'
        stmt = _first_stmt(source)
        assert isinstance(stmt, ast.FuncDef)
        assert stmt.name == '加'
        assert stmt.params == ['a', 'b']
        assert len(stmt.body) == 1

    def test_func_no_params(self):
        source = '定义 问候():\n    打印("你好")'
        stmt = _first_stmt(source)
        assert stmt.params == []

    def test_func_call(self):
        source = '加(1, 2)'
        stmt = _first_stmt(source)
        assert isinstance(stmt.expr, ast.CallExpr)
        assert isinstance(stmt.expr.callee, ast.Identifier)
        assert stmt.expr.callee.name == '加'


# --- 完整程序 ---

class TestFullProgram:
    def test_factorial(self):
        source = """定义 阶乘(数字):
    如果 数字 等于 0:
        返回 1
    否则:
        返回 数字 * 阶乘(数字 - 1)

打印(阶乘(5))"""
        prog = _parse(source)
        assert len(prog.statements) == 2
        assert isinstance(prog.statements[0], ast.FuncDef)
        assert isinstance(prog.statements[1], ast.PrintStmt)

    def test_for_loop(self):
        source = """对于 名字 在 「张三,李四,王五」:
    打印(名字)"""
        prog = _parse(source)
        assert len(prog.statements) == 1
        assert isinstance(prog.statements[0], ast.ForStmt)

    def test_while_loop(self):
        source = """计数 = 0
当 计数 小于 5:
    打印(计数)
    计数 = 计数 + 1"""
        prog = _parse(source)
        assert len(prog.statements) == 2
        assert isinstance(prog.statements[0], ast.AssignStmt)
        assert isinstance(prog.statements[1], ast.WhileStmt)
