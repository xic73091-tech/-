"""zhlang 语法分析器 - 递归下降"""

from .lexer import Token, TokenType, Lexer
from . import ast_nodes as ast


class ParseError(Exception):
    def __init__(self, message: str, token: Token | None = None):
        if token:
            super().__init__(f"行 {token.line} 列 {token.column}: {message}")
        else:
            super().__init__(message)


class Parser:
    def __init__(self, tokens: list[Token]):
        self.tokens = tokens
        self.pos = 0

    @classmethod
    def from_source(cls, source: str) -> 'Parser':
        tokens = Lexer(source).tokenize()
        return cls(tokens)

    def parse(self) -> ast.Program:
        stmts = self._parse_block_body(top_level=True)
        return ast.Program(stmts)

    # --- 核心工具方法 ---

    def _current(self) -> Token:
        return self.tokens[self.pos] if self.pos < len(self.tokens) else self.tokens[-1]

    def _peek(self, offset: int = 0) -> Token:
        p = self.pos + offset
        return self.tokens[p] if p < len(self.tokens) else self.tokens[-1]

    def _advance(self) -> Token:
        tok = self._current()
        self.pos += 1
        return tok

    def _expect(self, ttype: TokenType) -> Token:
        tok = self._current()
        if tok.type != ttype:
            raise ParseError(f"期望 {ttype.name}, 实际得到 {tok.type.name}({tok.value!r})", tok)
        return self._advance()

    def _match(self, *ttypes: TokenType) -> Token | None:
        if self._current().type in ttypes:
            return self._advance()
        return None

    def _skip_newlines(self):
        while self._current().type == TokenType.NEWLINE:
            self._advance()

    def _at_end(self) -> bool:
        return self._current().type == TokenType.EOF

    # --- 语句解析 ---

    def _parse_block_body(self, top_level: bool = False) -> list:
        stmts = []
        self._skip_newlines()
        while not self._at_end():
            if not top_level and self._current().type == TokenType.DEDENT:
                break
            stmt = self._parse_statement()
            if stmt:
                stmts.append(stmt)
            self._skip_newlines()
        return stmts

    def _parse_block(self) -> list:
        """解析一个缩进块：冒号 + 换行 + INDENT + 语句 + DEDENT"""
        self._expect(TokenType.COLON)
        self._skip_newlines()
        self._expect(TokenType.INDENT)
        stmts = []
        while self._current().type != TokenType.DEDENT and not self._at_end():
            self._skip_newlines()
            if self._current().type == TokenType.DEDENT:
                break
            stmt = self._parse_statement()
            if stmt:
                stmts.append(stmt)
        self._match(TokenType.DEDENT)
        return stmts

    def _parse_statement(self):
        tok = self._current()

        if tok.type == TokenType.IF:
            return self._parse_if()
        if tok.type == TokenType.WHILE:
            return self._parse_while()
        if tok.type == TokenType.FOR:
            return self._parse_for()
        if tok.type == TokenType.DEF:
            return self._parse_func_def()
        if tok.type == TokenType.CLASS:
            return self._parse_class_def()
        if tok.type == TokenType.RETURN:
            return self._parse_return()
        if tok.type == TokenType.PRINT:
            return self._parse_print()
        if tok.type == TokenType.IMPORT:
            return self._parse_import()
        if tok.type == TokenType.FROM:
            return self._parse_from_import()
        if tok.type == TokenType.BREAK:
            self._advance()
            return ast.BreakStmt()
        if tok.type == TokenType.CONTINUE:
            self._advance()
            return ast.ContinueStmt()

        # 赋值或表达式语句
        return self._parse_assign_or_expr()

    def _parse_assign_or_expr(self):
        # 先 peek 判断是否为赋值/增强赋值，避免表达式解析消耗掉 +/-
        if self._current().type == TokenType.IDENTIFIER:
            next_tok = self._peek(1)
            # 普通赋值: x = ...
            if next_tok.type == TokenType.ASSIGN:
                name = self._advance().value
                self._advance()  # 跳过 =
                value = self._parse_expression()
                return ast.AssignStmt(name, value)
            # 增强赋值: x += / -= / *= / /=
            aug_map = {
                TokenType.PLUS: '+=', TokenType.MINUS: '-=',
                TokenType.STAR: '*=', TokenType.SLASH: '/=',
            }
            if next_tok.type in aug_map:
                peek2 = self._peek(2)
                if peek2.type == TokenType.ASSIGN:
                    name = self._advance().value
                    op = aug_map[self._advance().type]
                    self._advance()  # 跳过 =
                    value = self._parse_expression()
                    return ast.AugAssignStmt(name, op, value)

        expr = self._parse_expression()
        return ast.ExprStmt(expr)

    def _parse_if(self) -> ast.IfStmt:
        self._expect(TokenType.IF)
        condition = self._parse_expression()
        then_body = self._parse_block()

        elif_clauses = []
        else_body = []

        self._skip_newlines()

        # 否则如果
        while self._current().type == TokenType.ELIF:
            self._advance()
            elif_cond = self._parse_expression()
            elif_body = self._parse_block()
            elif_clauses.append((elif_cond, elif_body))
            self._skip_newlines()

        # 否则
        if self._current().type == TokenType.ELSE:
            self._advance()
            else_body = self._parse_block()

        return ast.IfStmt(condition, then_body, elif_clauses, else_body)

    def _parse_while(self) -> ast.WhileStmt:
        self._expect(TokenType.WHILE)
        condition = self._parse_expression()
        body = self._parse_block()
        return ast.WhileStmt(condition, body)

    def _parse_for(self) -> ast.ForStmt:
        self._expect(TokenType.FOR)
        var_tok = self._expect(TokenType.IDENTIFIER)
        self._expect(TokenType.IN)
        iterable = self._parse_expression()
        body = self._parse_block()
        return ast.ForStmt(var_tok.value, iterable, body)

    def _parse_func_def(self) -> ast.FuncDef:
        self._expect(TokenType.DEF)
        name_tok = self._expect(TokenType.IDENTIFIER)
        self._expect(TokenType.LPAREN)
        params = self._parse_param_list()
        self._expect(TokenType.RPAREN)
        body = self._parse_block()
        return ast.FuncDef(name_tok.value, params, body)

    def _parse_param_list(self) -> list[str]:
        params = []
        if self._current().type == TokenType.RPAREN:
            return params
        tok = self._expect(TokenType.IDENTIFIER)
        params.append(tok.value)
        while self._match(TokenType.COMMA):
            tok = self._expect(TokenType.IDENTIFIER)
            params.append(tok.value)
        return params

    def _parse_class_def(self) -> ast.ClassDef:
        self._expect(TokenType.CLASS)
        name_tok = self._expect(TokenType.IDENTIFIER)
        body = self._parse_block()
        return ast.ClassDef(name_tok.value, body)

    def _parse_return(self) -> ast.ReturnStmt:
        self._expect(TokenType.RETURN)
        value = None
        if self._current().type not in (TokenType.NEWLINE, TokenType.EOF, TokenType.DEDENT):
            value = self._parse_expression()
        return ast.ReturnStmt(value)

    def _parse_print(self) -> ast.PrintStmt:
        self._expect(TokenType.PRINT)
        self._expect(TokenType.LPAREN)
        args = self._parse_arg_list()
        self._expect(TokenType.RPAREN)
        return ast.PrintStmt(args)

    def _parse_import(self) -> ast.ImportStmt:
        self._expect(TokenType.IMPORT)
        name = self._expect(TokenType.IDENTIFIER).value
        alias = None
        if self._match(TokenType.AS):
            alias = self._expect(TokenType.IDENTIFIER).value
        return ast.ImportStmt(name, alias)

    def _parse_from_import(self) -> ast.FromImportStmt:
        self._expect(TokenType.FROM)
        module = self._expect(TokenType.IDENTIFIER).value
        self._expect(TokenType.IMPORT)
        names = [self._expect(TokenType.IDENTIFIER).value]
        while self._match(TokenType.COMMA):
            names.append(self._expect(TokenType.IDENTIFIER).value)
        return ast.FromImportStmt(module, names)

    # --- 表达式解析（优先级从低到高） ---

    def _parse_expression(self):
        return self._parse_or()

    def _parse_or(self):
        left = self._parse_and()
        while self._current().type == TokenType.OR:
            self._advance()
            right = self._parse_and()
            left = ast.BinaryOp('或者', left, right)
        return left

    def _parse_and(self):
        left = self._parse_not()
        while self._current().type == TokenType.AND:
            self._advance()
            right = self._parse_not()
            left = ast.BinaryOp('并且', left, right)
        return left

    def _parse_not(self):
        if self._current().type == TokenType.NOT:
            self._advance()
            operand = self._parse_not()
            return ast.UnaryOp('非', operand)
        return self._parse_comparison()

    def _parse_comparison(self):
        left = self._parse_addition()
        comp_ops = {
            TokenType.EQ: '==',
            TokenType.NEQ: '!=',
            TokenType.LT: '<',
            TokenType.GT: '>',
            TokenType.LTE: '<=',
            TokenType.GTE: '>=',
            TokenType.ZH_EQ: '==',
            TokenType.ZH_NEQ: '!=',
            TokenType.ZH_LT: '<',
            TokenType.ZH_GT: '>',
            TokenType.ZH_LTE: '<=',
            TokenType.ZH_GTE: '>=',
        }
        while self._current().type in comp_ops:
            op = comp_ops[self._current().type]
            self._advance()
            right = self._parse_addition()
            left = ast.BinaryOp(op, left, right)
        return left

    def _parse_addition(self):
        left = self._parse_multiplication()
        while self._current().type in (TokenType.PLUS, TokenType.MINUS):
            op = '+' if self._current().type == TokenType.PLUS else '-'
            self._advance()
            right = self._parse_multiplication()
            left = ast.BinaryOp(op, left, right)
        return left

    def _parse_multiplication(self):
        left = self._parse_power()
        while self._current().type in (TokenType.STAR, TokenType.SLASH, TokenType.PERCENT):
            op_map = {TokenType.STAR: '*', TokenType.SLASH: '/', TokenType.PERCENT: '%'}
            op = op_map[self._current().type]
            self._advance()
            right = self._parse_power()
            left = ast.BinaryOp(op, left, right)
        return left

    def _parse_power(self):
        left = self._parse_unary()
        if self._current().type == TokenType.POWER:
            self._advance()
            right = self._parse_power()  # 右结合：递归调用自身
            left = ast.BinaryOp('**', left, right)
        return left

    def _parse_unary(self):
        if self._current().type == TokenType.MINUS:
            self._advance()
            operand = self._parse_unary()
            return ast.UnaryOp('-', operand)
        return self._parse_postfix()

    def _parse_postfix(self):
        expr = self._parse_primary()
        while True:
            # 函数调用
            if self._current().type == TokenType.LPAREN:
                self._advance()
                args = self._parse_arg_list()
                self._expect(TokenType.RPAREN)
                expr = ast.CallExpr(expr, args)
            # 索引
            elif self._current().type == TokenType.LBRACKET:
                self._advance()
                index = self._parse_expression()
                self._expect(TokenType.RBRACKET)
                expr = ast.IndexExpr(expr, index)
            # 属性访问
            elif self._current().type == TokenType.DOT:
                self._advance()
                attr = self._expect(TokenType.IDENTIFIER)
                expr = ast.CallExpr(
                    ast.Identifier('__getattr__'),
                    [expr, ast.StringLit(attr.value)]
                )
            else:
                break
        return expr

    def _parse_primary(self):
        tok = self._current()

        if tok.type == TokenType.NUMBER:
            self._advance()
            return ast.NumberLit(tok.value)

        if tok.type == TokenType.STRING:
            self._advance()
            return ast.StringLit(tok.value)

        if tok.type == TokenType.BOOLEAN:
            self._advance()
            return ast.BoolLit(tok.value)

        if tok.type == TokenType.NONE_VAL:
            self._advance()
            return ast.NoneLit()

        if tok.type == TokenType.IDENTIFIER:
            self._advance()
            return ast.Identifier(tok.value)

        if tok.type == TokenType.LPAREN:
            self._advance()
            expr = self._parse_expression()
            self._expect(TokenType.RPAREN)
            return expr

        if tok.type == TokenType.LBRACKET:
            return self._parse_list()

        if tok.type == TokenType.LBRACE:
            return self._parse_dict()

        raise ParseError(f"意外的 token: {tok.type.name}({tok.value!r})", tok)

    def _parse_arg_list(self) -> list:
        args = []
        if self._current().type == TokenType.RPAREN:
            return args
        args.append(self._parse_expression())
        while self._match(TokenType.COMMA):
            args.append(self._parse_expression())
        return args

    def _parse_list(self) -> ast.ListLit:
        self._expect(TokenType.LBRACKET)
        elements = []
        if self._current().type != TokenType.RBRACKET:
            elements.append(self._parse_expression())
            while self._match(TokenType.COMMA):
                elements.append(self._parse_expression())
        self._expect(TokenType.RBRACKET)
        return ast.ListLit(elements)

    def _parse_dict(self) -> ast.DictLit:
        self._expect(TokenType.LBRACE)
        pairs = []
        if self._current().type != TokenType.RBRACE:
            key = self._parse_expression()
            self._expect(TokenType.COLON)
            value = self._parse_expression()
            pairs.append((key, value))
            while self._match(TokenType.COMMA):
                key = self._parse_expression()
                self._expect(TokenType.COLON)
                value = self._parse_expression()
                pairs.append((key, value))
        self._expect(TokenType.RBRACE)
        return ast.DictLit(pairs)
