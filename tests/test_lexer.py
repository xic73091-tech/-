"""词法分析器测试"""

import pytest
from zhlang.lexer import Lexer, TokenType


def _types(source: str) -> list[TokenType]:
    """提取token类型列表（去掉EOF）"""
    return [t.type for t in Lexer(source).tokenize() if t.type not in (TokenType.NEWLINE, TokenType.EOF)]


def _first(source: str):
    """取第一个有效token"""
    for t in Lexer(source).tokenize():
        if t.type not in (TokenType.NEWLINE, TokenType.EOF):
            return t
    return None


# --- 关键字 ---

class TestKeywords:
    def test_all_keywords(self):
        cases = {
            '如果': TokenType.IF,
            '否则': TokenType.ELSE,
            '否则如果': TokenType.ELIF,
            '当': TokenType.WHILE,
            '对于': TokenType.FOR,
            '在': TokenType.IN,
            '定义': TokenType.DEF,
            '返回': TokenType.RETURN,
            '打印': TokenType.PRINT,
            '并且': TokenType.AND,
            '或者': TokenType.OR,
            '非': TokenType.NOT,
            '跳出': TokenType.BREAK,
            '继续': TokenType.CONTINUE,
            '空': TokenType.NONE_VAL,
            '类': TokenType.CLASS,
            '导入': TokenType.IMPORT,
        }
        for kw, expected in cases.items():
            tok = _first(kw)
            assert tok is not None, f"关键字 '{kw}' 未识别"
            assert tok.type == expected, f"'{kw}' 应为 {expected.name}, 得到 {tok.type.name}"

    def test_boolean_keywords(self):
        tok = _first('真')
        assert tok.type == TokenType.BOOLEAN
        assert tok.value is True

        tok = _first('假')
        assert tok.type == TokenType.BOOLEAN
        assert tok.value is False

    def test_elif_priority(self):
        """否则如果 应该匹配为 ELIF，不是 ELSE + IF"""
        types = _types('否则如果')
        assert types == [TokenType.ELIF]

    def test_keyword_not_split_ident(self):
        """关键字不应拆分标识符前缀"""
        types = _types('如果x')
        assert TokenType.IDENTIFIER in types

    def test_function_alias(self):
        """函数 是 定义 的别名"""
        tok = _first('函数')
        assert tok.type == TokenType.DEF


# --- 数字 ---

class TestNumbers:
    def test_integer(self):
        tok = _first('42')
        assert tok.type == TokenType.NUMBER
        assert tok.value == 42

    def test_float(self):
        tok = _first('3.14')
        assert tok.type == TokenType.NUMBER
        assert tok.value == 3.14

    def test_leading_dot(self):
        tok = _first('.5')
        assert tok.type == TokenType.NUMBER
        assert tok.value == 0.5


# --- 字符串 ---

class TestStrings:
    def test_double_quote(self):
        tok = _first('"你好世界"')
        assert tok.type == TokenType.STRING
        assert tok.value == '你好世界'

    def test_chinese_bracket(self):
        tok = _first('「你好」')
        assert tok.type == TokenType.STRING
        assert tok.value == '你好'

    def test_double_bracket(self):
        tok = _first('『测试』')
        assert tok.type == TokenType.STRING
        assert tok.value == '测试'

    def test_escape(self):
        tok = _first('"换\\n行"')
        assert tok.value == '换\n行'


# --- 全角符号 ---

class TestFullwidth:
    def test_parens(self):
        types = _types('（１）')
        assert types[0] == TokenType.LPAREN
        assert types[-1] == TokenType.RPAREN

    def test_operators(self):
        types = _types('＋')
        assert types[0] == TokenType.PLUS

    def test_colon(self):
        types = _types('：')
        assert types[0] == TokenType.COLON


# --- 运算符 ---

class TestOperators:
    def test_arithmetic(self):
        types = _types('1 + 2 - 3 * 4 / 5')
        assert types == [
            TokenType.NUMBER, TokenType.PLUS, TokenType.NUMBER,
            TokenType.MINUS, TokenType.NUMBER, TokenType.STAR,
            TokenType.NUMBER, TokenType.SLASH, TokenType.NUMBER,
        ]

    def test_comparison(self):
        types = _types('a == b != c <= d >= e < f > g')
        expected = [
            TokenType.IDENTIFIER, TokenType.EQ, TokenType.IDENTIFIER,
            TokenType.NEQ, TokenType.IDENTIFIER, TokenType.LTE,
            TokenType.IDENTIFIER, TokenType.GTE, TokenType.IDENTIFIER,
            TokenType.LT, TokenType.IDENTIFIER, TokenType.GT, TokenType.IDENTIFIER,
        ]
        assert types == expected

    def test_power(self):
        types = _types('2 ** 3')
        assert TokenType.POWER in types

    def test_unicode_operators(self):
        types = _types('a ≤ b ≥ c ≠ d')
        assert TokenType.LTE in types
        assert TokenType.GTE in types
        assert TokenType.NEQ in types


# --- 缩进 ---

class TestIndentation:
    def test_indent_dedent(self):
        source = "如果 真：\n    打印(1)\n打印(2)"
        types = _types(source)
        assert TokenType.INDENT in types
        assert TokenType.DEDENT in types

    def test_nested_indent(self):
        source = "如果 真：\n    如果 真：\n        打印(1)\n打印(2)"
        types = _types(source)
        assert types.count(TokenType.INDENT) == 2
        assert types.count(TokenType.DEDENT) == 2


# --- 注释 ---

class TestComments:
    def test_hash_comment(self):
        types = _types('1 # 注释')
        assert types == [TokenType.NUMBER]

    def test_slash_comment(self):
        types = _types('1 // 注释')
        assert types == [TokenType.NUMBER]


# --- 标识符 ---

class TestIdentifiers:
    def test_chinese_ident(self):
        tok = _first('变量名')
        assert tok.type == TokenType.IDENTIFIER
        assert tok.value == '变量名'

    def test_english_ident(self):
        tok = _first('myVar')
        assert tok.type == TokenType.IDENTIFIER
        assert tok.value == 'myVar'

    def test_mixed_ident(self):
        tok = _first('count数量')
        assert tok.type == TokenType.IDENTIFIER
        assert tok.value == 'count数量'


# --- 完整示例 ---

class TestFullExample:
    def test_factorial(self):
        source = """定义 阶乘(数字):
    如果 数字 等于 0:
        返回 1
    否则:
        返回 数字 * 阶乘(数字 - 1)

打印(阶乘(5))"""
        tokens = Lexer(source).tokenize()
        types = [t.type for t in tokens]

        # 应该包含关键token
        assert TokenType.DEF in types
        assert TokenType.IF in types
        assert TokenType.ELSE in types
        assert TokenType.RETURN in types
        assert TokenType.PRINT in types
        assert TokenType.INDENT in types
        assert TokenType.DEDENT in types
        assert TokenType.NUMBER in types
        assert TokenType.IDENTIFIER in types

    def test_for_loop(self):
        source = '对于 名字 在 「张三,李四,王五」:\n    打印(名字)'
        tokens = Lexer(source).tokenize()
        types = [t.type for t in tokens]
        assert types[0] == TokenType.FOR
        assert types[1] == TokenType.IDENTIFIER
        assert types[2] == TokenType.IN
        assert types[3] == TokenType.STRING

    def test_while_loop(self):
        source = "计数 = 0\n当 计数 小于 5:\n    打印(计数)\n    计数 = 计数 + 1"
        tokens = Lexer(source).tokenize()
        types = [t.type for t in tokens]
        assert TokenType.WHILE in types
        assert TokenType.ASSIGN in types
