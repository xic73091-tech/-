"""解释器测试"""

import pytest
from io import StringIO
import sys
from zhlang.interpreter import Interpreter, ZhlRuntimeError


def _run(source: str) -> any:
    return Interpreter().run(source)


def _capture(source: str) -> str:
    """捕获打印输出"""
    old = sys.stdout
    sys.stdout = StringIO()
    try:
        Interpreter().run(source)
        return sys.stdout.getvalue().strip()
    finally:
        sys.stdout = old


# --- 基本表达式 ---

class TestExpressions:
    def test_number(self):
        assert _run('42') == 42

    def test_string(self):
        assert _run('"你好"') == '你好'

    def test_boolean(self):
        assert _run('真') is True
        assert _run('假') is False

    def test_none(self):
        assert _run('空') is None

    def test_arithmetic(self):
        assert _run('1 + 2') == 3
        assert _run('10 - 3') == 7
        assert _run('4 * 5') == 20
        assert _run('10 / 4') == 2.5
        assert _run('10 % 3') == 1
        assert _run('2 ** 3') == 8

    def test_comparison(self):
        assert _run('1 == 1') is True
        assert _run('1 != 2') is True
        assert _run('3 > 2') is True
        assert _run('2 < 3') is True
        assert _run('3 >= 3') is True
        assert _run('2 <= 3') is True

    def test_chinese_comparison(self):
        assert _run('1 等于 1') is True
        assert _run('1 不等于 2') is True
        assert _run('3 大于 2') is True
        assert _run('2 小于 3') is True

    def test_logic(self):
        assert _run('真 并且 真') is True
        assert _run('真 并且 假') is False
        assert _run('假 或者 真') is True
        assert _run('假 或者 假') is False
        assert _run('非 假') is True

    def test_precedence(self):
        assert _run('2 + 3 * 4') == 14
        assert _run('(2 + 3) * 4') == 20
        assert _run('2 ** 3 ** 2') == 512

    def test_string_concat(self):
        assert _run('"你好" + "世界"') == '你好世界'

    def test_list(self):
        assert _run('[1, 2, 3]') == [1, 2, 3]

    def test_dict(self):
        assert _run('{"a": 1, "b": 2}') == {'a': 1, 'b': 2}

    def test_index(self):
        assert _run('[10, 20, 30][1]') == 20
        assert _run('{"x": 42}["x"]') == 42


# --- 变量 ---

class TestVariables:
    def test_assign(self):
        assert _run('x = 10\nx') == 10

    def test_reassign(self):
        assert _run('x = 1\nx = 2\nx') == 2

    def test_aug_assign(self):
        assert _run('x = 5\nx += 3\nx') == 8

    def test_multiple_vars(self):
        assert _run('a = 1\nb = 2\na + b') == 3


# --- 控制流 ---

class TestControlFlow:
    def test_if(self):
        assert _run('如果 真:\n    1') == 1

    def test_if_else(self):
        assert _run('如果 假:\n    1\n否则:\n    2') == 2

    def test_if_elif(self):
        assert _run('x = 2\n如果 x 等于 1:\n    1\n否则如果 x 等于 2:\n    2\n否则:\n    3') == 2

    def test_while(self):
        source = """计数 = 0
总和 = 0
当 计数 小于 5:
    总和 = 总和 + 计数
    计数 = 计数 + 1
总和"""
        assert _run(source) == 10

    def test_while_break(self):
        source = """x = 0
当 真:
    x = x + 1
    如果 x 等于 5:
        跳出
x"""
        assert _run(source) == 5

    def test_while_continue(self):
        source = """x = 0
总和 = 0
当 x 小于 10:
    x = x + 1
    如果 x % 2 等于 0:
        继续
    总和 = 总和 + x
总和"""
        assert _run(source) == 25  # 1+3+5+7+9

    def test_for(self):
        source = """总和 = 0
对于 x 在 [1, 2, 3, 4, 5]:
    总和 = 总和 + x
总和"""
        assert _run(source) == 15

    def test_for_string(self):
        source = """结果 = ""
对于 ch 在 "你好":
    结果 = 结果 + ch
结果"""
        assert _run(source) == '你好'

    def test_for_range(self):
        source = """总和 = 0
对于 i 在 范围(5):
    总和 = 总和 + i
总和"""
        assert _run(source) == 10

    def test_nested_for(self):
        source = """总和 = 0
对于 i 在 [1, 2]:
    对于 j 在 [10, 20]:
        总和 = 总和 + i * j
总和"""
        assert _run(source) == 90  # 1*10+1*20+2*10+2*20 = 90


# --- 函数 ---

class TestFunctions:
    def test_simple_func(self):
        source = """定义 加(a, b):
    返回 a + b

加(3, 4)"""
        assert _run(source) == 7

    def test_recursion(self):
        source = """定义 阶乘(n):
    如果 n 等于 0:
        返回 1
    否则:
        返回 n * 阶乘(n - 1)

阶乘(5)"""
        assert _run(source) == 120

    def test_closure(self):
        source = """定义 计数器():
    n = 0
    定义 递增():
        n = n + 1
        返回 n
    返回 递增

c = 计数器()
c()
c()"""
        assert _run(source) == 2

    def test_higher_order(self):
        source = """定义 应用(f, x):
    返回 f(x)

定义 加一(x):
    返回 x + 1

应用(加一, 5)"""
        assert _run(source) == 6

    def test_no_return(self):
        source = """定义 问候():
    打印("你好")

结果 = 问候()"""
        assert _run('结果 = 空') is None


# --- 内建函数 ---

class TestBuiltins:
    def test_len(self):
        assert _run('长度([1,2,3])') == 3
        assert _run('长度("你好")') == 2

    def test_str(self):
        assert _run('字符串(42)') == '42'
        assert _run('字符串(真)') == '真'

    def test_int(self):
        assert _run('整数("42")') == 42

    def test_type(self):
        assert _run('类型(42)') == '整数'
        assert _run('类型("a")') == '字符串'
        assert _run('类型(真)') == '布尔'
        assert _run('类型([1])') == '列表'

    def test_range(self):
        assert _run('范围(5)') == [0, 1, 2, 3, 4]
        assert _run('范围(1, 5)') == [1, 2, 3, 4]

    def test_abs(self):
        assert _run('绝对值(-5)') == 5

    def test_max_min(self):
        assert _run('最大值(1, 5, 3)') == 5
        assert _run('最小值(1, 5, 3)') == 1

    def test_sum(self):
        assert _run('求和([1, 2, 3])') == 6

    def test_sorted(self):
        assert _run('排序([3, 1, 2])') == [1, 2, 3]

    def test_reversed(self):
        assert _run('反转([1, 2, 3])') == [3, 2, 1]


# --- 打印输出 ---

class TestPrint:
    def test_print_number(self):
        assert _capture('打印(42)') == '42'

    def test_print_string(self):
        assert _capture('打印("你好世界")') == '你好世界'

    def test_print_multiple(self):
        assert _capture('打印(1, 2, 3)') == '1 2 3'

    def test_print_expression(self):
        assert _capture('打印(1 + 2)') == '3'


# --- 完整程序 ---

class TestFullProgram:
    def test_fibonacci(self):
        source = """定义 斐波那契(n):
    如果 n 小于等于 1:
        返回 n
    返回 斐波那契(n - 1) + 斐波那契(n - 2)

斐波那契(10)"""
        assert _run(source) == 55

    def test_list_operations(self):
        source = """定义 求平方和(列表):
    总和 = 0
    对于 x 在 列表:
        总和 = 总和 + x * x
    返回 总和

求平方和([1, 2, 3, 4])"""
        assert _run(source) == 30

    def test_nested_if(self):
        source = """x = 15
如果 x 大于 10:
    如果 x 大于 20:
        结果 = "大"
    否则:
        结果 = "中"
否则:
    结果 = "小"
结果"""
        assert _run(source) == '中'

    def test_factorial_loop(self):
        source = """结果 = 1
对于 i 在 范围(1, 6):
    结果 = 结果 * i
结果"""
        assert _run(source) == 120

    def test_greeting(self):
        source = """定义 问候(名字):
    返回 "你好, " + 名字 + "!"

问候("世界")"""
        assert _run(source) == '你好, 世界!'

    def test_even_filter(self):
        source = """定义 是偶数(x):
    返回 x % 2 等于 0

定义 筛选偶数(列表):
    结果 = []
    对于 x 在 列表:
        如果 是偶数(x):
            结果 = 结果 + [x]
    返回 结果

筛选偶数([1, 2, 3, 4, 5, 6])"""
        assert _run(source) == [2, 4, 6]
