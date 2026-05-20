"""zhlang 词法分析器"""

from enum import Enum, auto
from dataclasses import dataclass
from typing import Any


class TokenType(Enum):
    # 字面量
    NUMBER = auto()
    STRING = auto()
    BOOLEAN = auto()

    # 标识符
    IDENTIFIER = auto()

    # 关键字
    IF = auto()          # 如果
    ELSE = auto()        # 否则
    ELIF = auto()        # 否则如果
    WHILE = auto()       # 当
    FOR = auto()         # 对于
    IN = auto()          # 在
    DEF = auto()         # 定义
    RETURN = auto()      # 返回
    PRINT = auto()       # 打印
    AND = auto()         # 并且
    OR = auto()          # 或者
    NOT = auto()         # 非
    TRUE = auto()        # 真
    FALSE = auto()       # 假
    BREAK = auto()       # 跳出
    CONTINUE = auto()    # 继续
    NONE_VAL = auto()    # 空
    CLASS = auto()       # 类
    IMPORT = auto()      # 导入
    AS = auto()          # 作为
    FROM = auto()        # 从

    # 中文比较运算符（映射到同类型 token）
    ZH_EQ = auto()       # 等于
    ZH_NEQ = auto()      # 不等于
    ZH_LT = auto()       # 小于
    ZH_GT = auto()       # 大于
    ZH_LTE = auto()      # 小于等于
    ZH_GTE = auto()      # 大于等于

    # 运算符
    PLUS = auto()        # + ＋
    MINUS = auto()       # - －
    STAR = auto()        # * ＊
    SLASH = auto()       # / ／
    PERCENT = auto()     # % ％
    POWER = auto()       # **
    ASSIGN = auto()      # =
    EQ = auto()          # ==
    NEQ = auto()         # != ≠
    LT = auto()          # < ＜
    GT = auto()          # > ＞
    LTE = auto()         # <= ≤
    GTE = auto()         # >= ≥

    # 分隔符
    LPAREN = auto()      # ( （
    RPAREN = auto()      # ) ）
    LBRACKET = auto()    # [ ［
    RBRACKET = auto()    # ] ］
    LBRACE = auto()      # { ｛
    RBRACE = auto()      # } ｝
    COMMA = auto()       # , ，
    COLON = auto()       # : ：
    SEMICOLON = auto()   # ; ；
    DOT = auto()         # .
    ARROW = auto()       # ->

    # 特殊
    NEWLINE = auto()
    INDENT = auto()
    DEDENT = auto()
    EOF = auto()


@dataclass
class Token:
    type: TokenType
    value: Any
    line: int
    column: int

    def __repr__(self):
        return f"Token({self.type.name}, {self.value!r}, {self.line}:{self.column})"


# --- 全角 → 半角映射 ---
FULLWIDTH_MAP = {
    '（': '(', '）': ')', '［': '[', '］': ']', '｛': '{', '｝': '}',
    '，': ',', '：': ':', '；': ';', '。': '.',
    '＋': '+', '－': '-', '＊': '*', '／': '/', '％': '%',
    '＝': '=', '＜': '<', '＞': '>', '！': '!',
    '～': '~', '＆': '&', '｜': '|', '＾': '^',
    '＋': '+', '＝': '=',
}

# --- 关键字表（长词优先） ---
KEYWORDS: dict[str, TokenType] = {
    '否则如果': TokenType.ELIF,
    '否则': TokenType.ELSE,
    '如果': TokenType.IF,
    '当': TokenType.WHILE,
    '对于': TokenType.FOR,
    '在': TokenType.IN,
    '定义': TokenType.DEF,
    '返回': TokenType.RETURN,
    '打印': TokenType.PRINT,
    '并且': TokenType.AND,
    '或者': TokenType.OR,
    '非': TokenType.NOT,
    '真': TokenType.TRUE,
    '假': TokenType.FALSE,
    '跳出': TokenType.BREAK,
    '继续': TokenType.CONTINUE,
    '空': TokenType.NONE_VAL,
    '类': TokenType.CLASS,
    '导入': TokenType.IMPORT,
    '作为': TokenType.AS,
    '从': TokenType.FROM,
    '函数': TokenType.DEF,      # 函数 = 定义 的别名
    '小于等于': TokenType.ZH_LTE,
    '大于等于': TokenType.ZH_GTE,
    '不等于': TokenType.ZH_NEQ,
    '等于': TokenType.ZH_EQ,
    '小于': TokenType.ZH_LT,
    '大于': TokenType.ZH_GT,
}

# 关键字最大长度（用于最长匹配）
_MAX_KW_LEN = max(len(k) for k in KEYWORDS)


class _TrieNode:
    __slots__ = ('children', 'token_type')

    def __init__(self):
        self.children: dict[str, '_TrieNode'] = {}
        self.token_type: TokenType | None = None


def _build_trie() -> _TrieNode:
    root = _TrieNode()
    # 按长度降序插入，保证最长匹配优先
    for kw in sorted(KEYWORDS, key=len, reverse=True):
        node = root
        for ch in kw:
            if ch not in node.children:
                node.children[ch] = _TrieNode()
            node = node.children[ch]
        node.token_type = KEYWORDS[kw]
    return root


_TRIE_ROOT = _build_trie()

# --- 运算符表（双字符优先） ---
OPERATORS: dict[str, TokenType] = {
    '**': TokenType.POWER,
    '==': TokenType.EQ,
    '!=': TokenType.NEQ,
    '<=': TokenType.LTE,
    '>=': TokenType.GTE,
    '->': TokenType.ARROW,
    '≤': TokenType.LTE,
    '≥': TokenType.GTE,
    '≠': TokenType.NEQ,
    '+': TokenType.PLUS,
    '-': TokenType.MINUS,
    '*': TokenType.STAR,
    '/': TokenType.SLASH,
    '%': TokenType.PERCENT,
    '=': TokenType.ASSIGN,
    '<': TokenType.LT,
    '>': TokenType.GT,
}

SINGLE_CHARS: dict[str, TokenType] = {
    '(': TokenType.LPAREN,
    ')': TokenType.RPAREN,
    '[': TokenType.LBRACKET,
    ']': TokenType.RBRACKET,
    '{': TokenType.LBRACE,
    '}': TokenType.RBRACE,
    ',': TokenType.COMMA,
    ':': TokenType.COLON,
    ';': TokenType.SEMICOLON,
    '.': TokenType.DOT,
}


class Lexer:
    """中文编程语言词法分析器"""

    def __init__(self, source: str):
        self.source = source
        self.pos = 0
        self.line = 1
        self.column = 1
        self.tokens: list[Token] = []
        self._indent_stack: list[int] = [0]

    def tokenize(self) -> list[Token]:
        while self.pos < len(self.source):
            ch = self._current()

            # 换行
            if ch == '\n':
                self._handle_newline()
                continue

            # 空白（非换行）
            if ch in (' ', '\t', '\r'):
                self._advance()
                continue

            # 注释
            if ch == '#':
                self._skip_line_comment()
                continue
            if ch == '/' and self._peek() == '/':
                self._advance()
                self._advance()
                self._skip_line_comment()
                continue

            # 字符串
            if ch in ('"', "'", '「', '『'):
                self._read_string()
                continue

            # 数字
            if ch.isdigit() or (ch == '.' and self._peek().isdigit()):
                self._read_number()
                continue

            # 全角符号 → 半角
            if ch in FULLWIDTH_MAP:
                mapped = FULLWIDTH_MAP[ch]
                self._advance()
                ttype = SINGLE_CHARS.get(mapped) or OPERATORS.get(mapped) or TokenType.IDENTIFIER
                self._add_token(ttype, mapped)
                continue

            # 运算符（尝试双字符）
            two = ch + (self._peek() or '')
            if two in OPERATORS:
                self._advance()
                self._advance()
                self._add_token(OPERATORS[two], two)
                continue

            # 单字符运算符/分隔符
            if ch in OPERATORS:
                self._advance()
                self._add_token(OPERATORS[ch], ch)
                continue

            if ch in SINGLE_CHARS:
                self._advance()
                self._add_token(SINGLE_CHARS[ch], ch)
                continue

            # 中文/英文标识符或关键字（最长匹配）
            if self._is_ident_start(ch):
                self._read_identifier_or_keyword()
                continue

            # 未知字符，跳过
            self._advance()

        # 处理剩余的 DEDENT
        while len(self._indent_stack) > 1:
            self._indent_stack.pop()
            self._add_token(TokenType.DEDENT, '')

        self._add_token(TokenType.EOF, '')
        return self.tokens

    # --- 内部方法 ---

    def _current(self) -> str:
        return self.source[self.pos]

    def _peek(self, offset: int = 1) -> str:
        p = self.pos + offset
        return self.source[p] if p < len(self.source) else ''

    def _advance(self):
        if self.pos < len(self.source):
            if self.source[self.pos] == '\n':
                self.line += 1
                self.column = 1
            else:
                self.column += 1
            self.pos += 1

    def _add_token(self, ttype: TokenType, value: Any):
        self.tokens.append(Token(ttype, value, self.line, self.column))

    def _skip_line_comment(self):
        while self.pos < len(self.source) and self.source[self.pos] != '\n':
            self._advance()

    def _handle_newline(self):
        self._add_token(TokenType.NEWLINE, '\\n')
        self._advance()

        # 计算下一行缩进
        indent = 0
        while self.pos < len(self.source) and self.source[self.pos] in (' ', '\t'):
            if self.source[self.pos] == '\t':
                indent += 4
            else:
                indent += 1
            self._advance()

        # 跳过空行和注释行
        if self.pos >= len(self.source) or self.source[self.pos] in ('\n', '#'):
            return

        current_indent = self._indent_stack[-1]
        if indent > current_indent:
            self._indent_stack.append(indent)
            self._add_token(TokenType.INDENT, indent)
        elif indent < current_indent:
            while self._indent_stack[-1] > indent:
                self._indent_stack.pop()
                self._add_token(TokenType.DEDENT, '')
            if self._indent_stack[-1] != indent:
                raise SyntaxError(
                    f"行 {self.line}: 缩进不一致 (期望 {self._indent_stack[-1]}, 实际 {indent})"
                )

    def _read_string(self):
        start_line, start_col = self.line, self.column
        open_char = self._current()

        # 中文引号配对
        close_char_map = {'「': '」', '『': '』', '"': '"', "'": "'"}
        close_char = close_char_map.get(open_char, open_char)

        self._advance()  # 跳过开始引号
        chars = []

        while self.pos < len(self.source):
            ch = self._current()
            if ch == close_char:
                self._advance()
                self.tokens.append(
                    Token(TokenType.STRING, ''.join(chars), start_line, start_col)
                )
                return
            if ch == '\\' and self._peek():
                self._advance()
                escape_map = {'n': '\n', 't': '\t', '\\': '\\', '"': '"', "'": "'"}
                esc = self._current()
                chars.append(escape_map.get(esc, esc))
                self._advance()
            else:
                chars.append(ch)
                self._advance()

        raise SyntaxError(f"行 {start_line}: 字符串未闭合")

    def _read_number(self):
        start_col = self.column
        start_line = self.line
        chars = []
        has_dot = False

        while self.pos < len(self.source):
            ch = self._current()
            if ch.isdigit():
                chars.append(ch)
                self._advance()
            elif ch == '.' and not has_dot and self._peek().isdigit():
                has_dot = True
                chars.append(ch)
                self._advance()
            else:
                break

        value = float(''.join(chars)) if has_dot else int(''.join(chars))
        self.tokens.append(Token(TokenType.NUMBER, value, start_line, start_col))

    def _is_ident_start(self, ch: str) -> bool:
        return (
            ch.isalpha()
            or ch == '_'
            or '一' <= ch <= '鿿'   # CJK 基本
            or '㐀' <= ch <= '䶿'   # CJK 扩展A
            or '豈' <= ch <= '﫿'   # CJK 兼容
        )

    def _is_ident_char(self, ch: str) -> bool:
        return self._is_ident_start(ch) or ch.isdigit()

    def _read_identifier_or_keyword(self):
        start_line, start_col = self.line, self.column

        # 尝试 Trie 最长匹配关键字
        node = _TRIE_ROOT
        match_len = 0
        match_type: TokenType | None = None
        i = 0

        while self.pos + i < len(self.source):
            ch = self.source[self.pos + i]
            if ch in node.children:
                node = node.children[ch]
                i += 1
                if node.token_type is not None:
                    match_len = i
                    match_type = node.token_type
            else:
                break

        # 如果匹配到关键字，且后面不是标识符字符（避免误匹配变量前缀）
        if match_type is not None:
            after_pos = self.pos + match_len
            if after_pos >= len(self.source) or not self._is_ident_char(self.source[after_pos]):
                kw_text = self.source[self.pos: self.pos + match_len]
                for _ in range(match_len):
                    self._advance()
                # 真/假 → BOOLEAN
                if match_type in (TokenType.TRUE, TokenType.FALSE):
                    self.tokens.append(
                        Token(TokenType.BOOLEAN, match_type == TokenType.TRUE, start_line, start_col)
                    )
                else:
                    self._add_token(match_type, kw_text)
                return

        # 否则作为标识符
        chars = []
        while self.pos < len(self.source) and self._is_ident_char(self._current()):
            chars.append(self._current())
            self._advance()

        ident = ''.join(chars)
        self.tokens.append(Token(TokenType.IDENTIFIER, ident, start_line, start_col))
