"""zhlang 解释器 - 树遍历执行"""

from __future__ import annotations
import sys
from typing import Any, Callable
from . import ast_nodes as ast
from .parser import Parser


# --- 安全配置 ---

# 允许导入的模块白名单（禁止 os、subprocess、sys 等危险模块）
SAFE_MODULES = frozenset({
    'math', 'random', 'datetime', 'time', 'collections',
    'itertools', 'functools', 'string', 're', 'json',
    'csv', 'hashlib', 'base64', 'copy', 'pprint',
})

# 安全模块中允许访问的属性白名单
SAFE_MODULE_ATTRS = frozenset({
    'math.sin', 'math.cos', 'math.tan', 'math.sqrt', 'math.log',
    'math.log10', 'math.log2', 'math.exp', 'math.pow', 'math.floor',
    'math.ceil', 'math.pi', 'math.e', 'math.inf', 'math.nan',
    'math.factorial', 'math.gcd', 'math.fabs', 'math.degrees',
    'math.radians', 'math.hypot',
    'random.random', 'random.randint', 'random.choice', 'random.shuffle',
    'random.sample', 'random.uniform', 'random.seed',
    'datetime.datetime', 'datetime.date', 'datetime.time', 'datetime.timedelta',
    'time.time', 'time.sleep', 'time.strftime', 'time.localtime',
    'json.loads', 'json.dumps', 'json.load', 'json.dump',
    'collections.Counter', 'collections.defaultdict', 'collections.OrderedDict',
    're.match', 're.search', 're.findall', 're.sub', 're.split',
    'string.ascii_letters', 'string.digits', 'string.punctuation',
})

# 循环迭代上限（防止 DoS）
MAX_LOOP_ITERATIONS = 100_000

# 递归深度上限（防止栈溢出）
MAX_RECURSION_DEPTH = 500

# 提高 Python 递归限制以支持 zhlang 的递归深度检查
sys.setrecursionlimit(MAX_RECURSION_DEPTH * 4 + 100)


class ReturnSignal(Exception):
    def __init__(self, value: Any):
        self.value = value


class BreakSignal(Exception):
    pass


class ContinueSignal(Exception):
    pass


class ZhlRuntimeError(Exception):
    pass


# --- 环境（作用域链） ---

class Environment:
    def __init__(self, parent: 'Environment | None' = None):
        self.vars: dict[str, Any] = {}
        self.parent = parent

    def get(self, name: str) -> Any:
        if name in self.vars:
            return self.vars[name]
        if self.parent:
            return self.parent.get(name)
        raise ZhlRuntimeError(f"未定义的变量: '{name}'")

    def set(self, name: str, value: Any):
        self.vars[name] = value

    def assign(self, name: str, value: Any):
        if name in self.vars:
            self.vars[name] = value
            return
        if self.parent:
            self.parent.assign(name, value)
            return
        raise ZhlRuntimeError(f"未定义的变量: '{name}'")

    def assign_or_create(self, name: str, value: Any):
        """赋值：如果变量已在某层作用域中存在则更新，否则在当前层创建"""
        env = self
        while env is not None:
            if name in env.vars:
                env.vars[name] = value
                return
            env = env.parent
        self.vars[name] = value


# --- 函数对象 ---

class ZhlFunction:
    def __init__(self, name: str, params: list[str], body: list, closure: Environment):
        self.name = name
        self.params = params
        self.body = body
        self.closure = closure

    def __repr__(self):
        return f"<函数 {self.name}>"


class ZhlLambda:
    def __init__(self, params: list[str], body: list, closure: Environment):
        self.params = params
        self.body = body
        self.closure = closure

    def __repr__(self):
        return f"<匿名函数>"


# --- 内建函数 ---

def _builtin_print(*args):
    print(*args)


def _builtin_len(obj):
    if isinstance(obj, (str, list)):
        return len(obj)
    if isinstance(obj, dict):
        return len(obj)
    raise ZhlRuntimeError(f"len() 不支持类型: {type(obj).__name__}")


def _builtin_str(obj):
    if isinstance(obj, bool):
        return '真' if obj else '假'
    if obj is None:
        return '空'
    return str(obj)


def _builtin_int(obj):
    return int(obj)


def _builtin_float(obj):
    return float(obj)


def _builtin_type(obj):
    # bool 必须在 int 之前检查（Python 中 bool 是 int 的子类）
    if isinstance(obj, bool):
        return '布尔'
    if isinstance(obj, int):
        return '整数'
    if isinstance(obj, float):
        return '浮点数'
    if isinstance(obj, str):
        return '字符串'
    if isinstance(obj, list):
        return '列表'
    if isinstance(obj, dict):
        return '字典'
    if isinstance(obj, ZhlFunction):
        return '函数'
    if obj is None:
        return '空'
    return type(obj).__name__


def _builtin_range(*args):
    return list(range(*args))


def _builtin_input(prompt=''):
    return input(prompt)


def _builtin_abs(x):
    return abs(x)


def _builtin_max(*args):
    if len(args) == 1 and isinstance(args[0], list):
        return max(args[0])
    return max(args)


def _builtin_min(*args):
    if len(args) == 1 and isinstance(args[0], list):
        return min(args[0])
    return min(args)


def _builtin_sum(obj):
    return sum(obj)


def _builtin_sorted(obj):
    return sorted(obj)


def _builtin_reversed(obj):
    return list(reversed(obj))


def _builtin_map(func, iterable):
    interpreter = Interpreter()
    return [interpreter._call_function(func, [item]) for item in iterable]


def _builtin_filter(func, iterable):
    interpreter = Interpreter()
    return [item for item in iterable if interpreter._call_function(func, [item])]


BUILTINS: dict[str, Any] = {
    '打印': _builtin_print,
    '长度': _builtin_len,
    '字符串': _builtin_str,
    '整数': _builtin_int,
    '浮点数': _builtin_float,
    '类型': _builtin_type,
    '范围': _builtin_range,
    '输入': _builtin_input,
    '绝对值': _builtin_abs,
    '最大值': _builtin_max,
    '最小值': _builtin_min,
    '求和': _builtin_sum,
    '排序': _builtin_sorted,
    '反转': _builtin_reversed,
    '映射': _builtin_map,
    '过滤': _builtin_filter,
    '真': True,
    '假': False,
    '空': None,
}


# --- 解释器 ---

class Interpreter:
    def __init__(self):
        self.global_env = Environment()
        self._call_depth = 0
        for name, value in BUILTINS.items():
            self.global_env.set(name, value)

    def run(self, source: str) -> Any:
        prog = Parser.from_source(source).parse()
        return self.exec_program(prog)

    def exec_program(self, prog: ast.Program) -> Any:
        result = None
        for stmt in prog.statements:
            result = self._exec_stmt(stmt, self.global_env)
        return result

    # --- 语句执行 ---

    def _exec_stmt(self, stmt, env: Environment) -> Any:
        if isinstance(stmt, ast.ExprStmt):
            return self._eval(stmt.expr, env)

        if isinstance(stmt, ast.AssignStmt):
            value = self._eval(stmt.value, env)
            env.assign_or_create(stmt.name, value)
            return value

        if isinstance(stmt, ast.AugAssignStmt):
            current = env.get(stmt.name)
            value = self._eval(stmt.value, env)
            op_map = {'+': lambda a, b: a + b, '-': lambda a, b: a - b,
                      '*': lambda a, b: a * b, '/': lambda a, b: a / b}
            result = op_map[stmt.op[0]](current, value)
            env.assign(stmt.name, result)
            return result

        if isinstance(stmt, ast.PrintStmt):
            args = [self._eval(a, env) for a in stmt.args]
            _builtin_print(*args)
            return None

        if isinstance(stmt, ast.ReturnStmt):
            value = self._eval(stmt.value, env) if stmt.value else None
            raise ReturnSignal(value)

        if isinstance(stmt, ast.BreakStmt):
            raise BreakSignal()

        if isinstance(stmt, ast.ContinueStmt):
            raise ContinueSignal()

        if isinstance(stmt, ast.IfStmt):
            return self._exec_if(stmt, env)

        if isinstance(stmt, ast.WhileStmt):
            return self._exec_while(stmt, env)

        if isinstance(stmt, ast.ForStmt):
            return self._exec_for(stmt, env)

        if isinstance(stmt, ast.FuncDef):
            func = ZhlFunction(stmt.name, stmt.params, stmt.body, env)
            env.set(stmt.name, func)
            return func

        if isinstance(stmt, ast.ClassDef):
            class_env = Environment(env)
            for s in stmt.body:
                self._exec_stmt(s, class_env)
            env.set(stmt.name, class_env.vars)
            return class_env.vars

        if isinstance(stmt, ast.ImportStmt):
            if stmt.module not in SAFE_MODULES:
                raise ZhlRuntimeError(
                    f"安全限制: 禁止导入模块 '{stmt.module}'，仅允许: {', '.join(sorted(SAFE_MODULES))}"
                )
            module = __import__(stmt.module)
            name = stmt.alias or stmt.module
            env.set(name, module)
            return module

        if isinstance(stmt, ast.FromImportStmt):
            if stmt.module not in SAFE_MODULES:
                raise ZhlRuntimeError(
                    f"安全限制: 禁止导入模块 '{stmt.module}'，仅允许: {', '.join(sorted(SAFE_MODULES))}"
                )
            module = __import__(stmt.module)
            for name in stmt.names:
                attr_key = f"{stmt.module}.{name}"
                if attr_key not in SAFE_MODULE_ATTRS:
                    raise ZhlRuntimeError(
                        f"安全限制: 禁止访问 '{attr_key}'"
                    )
                env.set(name, getattr(module, name))
            return module

        raise ZhlRuntimeError(f"未知语句类型: {type(stmt).__name__}")

    def _exec_if(self, stmt: ast.IfStmt, env: Environment):
        if self._eval(stmt.condition, env):
            result = None
            for s in stmt.then_body:
                result = self._exec_stmt(s, env)
            return result

        for elif_cond, elif_body in stmt.elif_clauses:
            if self._eval(elif_cond, env):
                result = None
                for s in elif_body:
                    result = self._exec_stmt(s, env)
                return result

        if stmt.else_body:
            result = None
            for s in stmt.else_body:
                result = self._exec_stmt(s, env)
            return result
        return None

    def _exec_while(self, stmt: ast.WhileStmt, env: Environment):
        result = None
        iterations = 0
        while self._eval(stmt.condition, env):
            iterations += 1
            if iterations > MAX_LOOP_ITERATIONS:
                raise ZhlRuntimeError(
                    f"安全限制: 循环超过 {MAX_LOOP_ITERATIONS} 次迭代上限"
                )
            try:
                for s in stmt.body:
                    result = self._exec_stmt(s, env)
            except BreakSignal:
                break
            except ContinueSignal:
                continue
        return result

    def _exec_for(self, stmt: ast.ForStmt, env: Environment):
        iterable = self._eval(stmt.iterable, env)
        if not hasattr(iterable, '__iter__'):
            raise ZhlRuntimeError(f"'{type(iterable).__name__}' 不可迭代")
        result = None
        for i, item in enumerate(iterable):
            if i >= MAX_LOOP_ITERATIONS:
                raise ZhlRuntimeError(
                    f"安全限制: 循环超过 {MAX_LOOP_ITERATIONS} 次迭代上限"
                )
            env.set(stmt.var, item)
            try:
                for s in stmt.body:
                    result = self._exec_stmt(s, env)
            except BreakSignal:
                break
            except ContinueSignal:
                continue
        return result

    # --- 表达式求值 ---

    def _eval(self, expr, env: Environment) -> Any:
        if isinstance(expr, ast.NumberLit):
            return expr.value

        if isinstance(expr, ast.StringLit):
            return expr.value

        if isinstance(expr, ast.BoolLit):
            return expr.value

        if isinstance(expr, ast.NoneLit):
            return None

        if isinstance(expr, ast.Identifier):
            return env.get(expr.name)

        if isinstance(expr, ast.UnaryOp):
            return self._eval_unary(expr, env)

        if isinstance(expr, ast.BinaryOp):
            return self._eval_binary(expr, env)

        if isinstance(expr, ast.CallExpr):
            return self._eval_call(expr, env)

        if isinstance(expr, ast.IndexExpr):
            return self._eval_index(expr, env)

        if isinstance(expr, ast.ListLit):
            return [self._eval(e, env) for e in expr.elements]

        if isinstance(expr, ast.DictLit):
            return {self._eval(k, env): self._eval(v, env) for k, v in expr.pairs}

        if isinstance(expr, ast.FuncExpr):
            return ZhlLambda(expr.params, expr.body, env)

        raise ZhlRuntimeError(f"未知表达式类型: {type(expr).__name__}")

    def _eval_unary(self, expr: ast.UnaryOp, env: Environment) -> Any:
        operand = self._eval(expr.operand, env)
        if expr.op == '-':
            return -operand
        if expr.op == '非':
            return not operand
        raise ZhlRuntimeError(f"未知运算符: {expr.op}")

    def _eval_binary(self, expr: ast.BinaryOp, env: Environment) -> Any:
        # 短路求值
        if expr.op == '并且':
            left = self._eval(expr.left, env)
            if not left:
                return left
            return self._eval(expr.right, env)
        if expr.op == '或者':
            left = self._eval(expr.left, env)
            if left:
                return left
            return self._eval(expr.right, env)

        left = self._eval(expr.left, env)
        right = self._eval(expr.right, env)

        ops = {
            '+': lambda: left + right,
            '-': lambda: left - right,
            '*': lambda: left * right,
            '/': lambda: left / right,
            '%': lambda: left % right,
            '**': lambda: left ** right,
            '==': lambda: left == right,
            '!=': lambda: left != right,
            '<': lambda: left < right,
            '>': lambda: left > right,
            '<=': lambda: left <= right,
            '>=': lambda: left >= right,
        }
        if expr.op in ops:
            try:
                return ops[expr.op]()
            except Exception as e:
                raise ZhlRuntimeError(f"运算 '{expr.op}' 错误: {e}")
        raise ZhlRuntimeError(f"未知运算符: {expr.op}")

    def _eval_call(self, expr: ast.CallExpr, env: Environment) -> Any:
        callee = self._eval(expr.callee, env)
        args = [self._eval(a, env) for a in expr.args]
        return self._call_function(callee, args)

    def _call_function(self, callee: Any, args: list) -> Any:
        # 只允许调用 zhl 函数/lambda 或白名单中的内建函数
        if isinstance(callee, (ZhlFunction, ZhlLambda)):
            self._call_depth += 1
            if self._call_depth > MAX_RECURSION_DEPTH:
                self._call_depth -= 1
                raise ZhlRuntimeError(
                    f"安全限制: 递归深度超过 {MAX_RECURSION_DEPTH} 层上限"
                )
            if len(args) != len(callee.params):
                self._call_depth -= 1
                raise ZhlRuntimeError(
                    f"参数数量不匹配: 期望 {len(callee.params)}, 实际 {len(args)}"
                )
            func_env = Environment(callee.closure)
            for param, arg in zip(callee.params, args):
                func_env.set(param, arg)
            try:
                for stmt in callee.body:
                    self._exec_stmt(stmt, func_env)
                self._call_depth -= 1
                return None
            except ReturnSignal as ret:
                self._call_depth -= 1
                return ret.value

        # 内建函数（已在 BUILTINS 中注册的）
        if callable(callee) and callee in BUILTINS.values():
            return callee(*args)

        raise ZhlRuntimeError(f"安全限制: 禁止调用未授权的函数 '{type(callee).__name__}'")

    def _eval_index(self, expr: ast.IndexExpr, env: Environment) -> Any:
        obj = self._eval(expr.obj, env)
        index = self._eval(expr.index, env)
        try:
            return obj[index]
        except (KeyError, IndexError, TypeError) as e:
            raise ZhlRuntimeError(f"索引错误: {e}")
