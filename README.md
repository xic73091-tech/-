# zhlang - 中文编程语言 | Chinese Programming Language

> 一门以中文为关键字和语法的编程语言解释器。
> A programming language interpreter with Chinese keywords and syntax.

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://python.org)
[![Tests](https://img.shields.io/badge/Tests-116%20passed-brightgreen.svg)](#测试--testing)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

---

[English](#english) | [中文](#中文)

---

## 中文

### 简介

zhlang 是一门以中文为关键字和语法的编程语言，从零设计并实现。支持变量、函数、闭包、递归、列表、字典等现代编程语言特性。

### 快速开始

```bash
# 运行示例
python -m zhlang.main examples/demo.zhl

# 进入 REPL 交互模式
python -m zhlang.main

# 查看 token 调试
python -m zhlang.main --tokens examples/demo.zhl
```

### 语法示例

```python
# 变量
名字 = "世界"
问候 = "你好, " + 名字 + "!"

# 条件
如果 x 大于 0:
    打印("正数")
否则如果 x 等于 0:
    打印("零")
否则:
    打印("负数")

# 循环
对于 i 在 范围(1, 11):
    打印(i)

计数 = 0
当 计数 小于 5:
    打印(计数)
    计数 = 计数 + 1

# 函数
定义 阶乘(n):
    如果 n 小于等于 1:
        返回 1
    返回 n * 阶乘(n - 1)

打印(阶乘(5))  # 120

# 闭包
定义 计数器():
    n = 0
    定义 递增():
        n = n + 1
        返回 n
    返回 递增

c = 计数器()
打印(c())  # 1
打印(c())  # 2

# 列表和字典
列表 = [1, 2, 3]
字典 = {"姓名": "张三", "年龄": 20}
```

### 关键字表

| 中文关键字 | 英文对应 | 说明 |
|-----------|---------|------|
| 如果 | if | 条件判断 |
| 否则 | else | 否则分支 |
| 否则如果 | elif | 否则如果 |
| 当 | while | 当循环 |
| 对于 | for | 对于循环 |
| 在 | in | 在...中 |
| 定义 / 函数 | def | 函数定义 |
| 返回 | return | 返回值 |
| 打印 | print | 输出 |
| 并且 | and | 逻辑与 |
| 或者 | or | 逻辑或 |
| 非 | not | 逻辑非 |
| 真 / 假 | true / false | 布尔值 |
| 空 | none | 空值 |
| 跳出 | break | 跳出循环 |
| 继续 | continue | 继续下一轮 |
| 类 | class | 类定义 |
| 导入 | import | 导入模块 |

### 内建函数

| 中文函数 | 英文对应 | 说明 |
|---------|---------|------|
| 打印 | print | 输出到控制台 |
| 长度 | len | 获取长度 |
| 字符串 | str | 转为字符串 |
| 整数 | int | 转为整数 |
| 浮点数 | float | 转为浮点数 |
| 类型 | type | 获取类型 |
| 范围 | range | 生成范围 |
| 输入 | input | 用户输入 |
| 绝对值 | abs | 绝对值 |
| 最大值 | max | 最大值 |
| 最小值 | min | 最小值 |
| 求和 | sum | 求和 |
| 排序 | sorted | 排序 |
| 反转 | reversed | 反转 |
| 映射 | map | 映射 |
| 过滤 | filter | 过滤 |

### 运算符

| 运算符 | 中文写法 | 说明 |
|-------|---------|------|
| `+` `-` `*` `/` `%` `**` | `＋` `－` `＊` `／` `％` | 算术运算 |
| `==` `!=` `<` `>` `<=` `>=` | `等于` `不等于` `小于` `大于` `小于等于` `大于等于` | 比较运算 |
| `=` `+=` `-=` `*=` `/=` | — | 赋值运算 |
| `并且` `或者` `非` | — | 逻辑运算 |

### 技术架构

```
源代码(中文) → 词法分析器(Lexer) → Token流 → 语法分析器(Parser) → AST → 解释执行(Interpreter)
```

- **词法分析器**: Trie 树加速关键字匹配，最长匹配原则，全角/半角自动映射
- **语法分析器**: 递归下降分析，支持完整的表达式优先级
- **解释器**: 树遍历执行，作用域链，闭包支持

### 项目结构

```
zhlang/
├── main.py          # 入口（REPL + 文件执行）
├── lexer.py         # 词法分析器
├── parser.py        # 语法分析器
├── ast_nodes.py     # AST 节点定义
├── interpreter.py   # 解释器
├── pyproject.toml   # 项目配置
├── examples/
│   └── demo.zhl     # 示例程序
└── tests/
    ├── test_lexer.py        # 词法分析器测试
    ├── test_parser.py       # 语法分析器测试
    └── test_interpreter.py  # 解释器测试
```

### 测试 / Testing

```bash
# 运行所有测试
python -m pytest tests/ -v

# 运行特定模块测试
python -m pytest tests/test_lexer.py -v
python -m pytest tests/test_parser.py -v
python -m pytest tests/test_interpreter.py -v
```

当前测试：**116 个全部通过**

### 开发阶段

| 阶段 | 内容 | 状态 |
|------|------|------|
| 第一阶段 | 词法分析器 + Token | ✅ 完成 |
| 第二阶段 | 语法分析器 + AST | ✅ 完成 |
| 第三阶段 | 树遍历解释器 | ✅ 完成 |
| 第四阶段 | 标准库 + 错误处理 | 🔄 进行中 |
| 第五阶段 | VS Code 插件 | ⏳ 待开始 |
| 第六阶段 | 文档 + 社区 | ⏳ 待开始 |

### 贡献

欢迎提交 Issue 和 Pull Request！

---

## English

### Introduction

zhlang is a programming language with Chinese keywords and syntax, designed and implemented from scratch. It supports variables, functions, closures, recursion, lists, dictionaries, and other modern language features.

### Quick Start

```bash
# Run example
python -m zhlang.main examples/demo.zhl

# Start REPL
python -m zhlang.main

# Token debug mode
python -m zhlang.main --tokens examples/demo.zhl
```

### Syntax Examples

```python
# Variables
name = "World"
greeting = "Hello, " + name + "!"

# Conditionals
if x greater-than 0:
    print("positive")
else-if x equals 0:
    print("zero")
else:
    print("negative")

# Loops
for i in range(1, 11):
    print(i)

count = 0
while count less-than 5:
    print(count)
    count = count + 1

# Functions
def factorial(n):
    if n less-than-or-equal 1:
        return 1
    return n * factorial(n - 1)

print(factorial(5))  # 120

# Closures
def counter():
    n = 0
    def increment():
        n = n + 1
        return n
    return increment

c = counter()
print(c())  # 1
print(c())  # 2

# Lists and Dictionaries
list = [1, 2, 3]
dict = {"name": "Zhang San", "age": 20}
```

### Keywords

| Chinese | English | Description |
|---------|---------|-------------|
| 如果 | if | Conditional |
| 否则 | else | Else branch |
| 否则如果 | elif | Else-if |
| 当 | while | While loop |
| 对于 | for | For loop |
| 在 | in | In (for iteration) |
| 定义 / 函数 | def | Function definition |
| 返回 | return | Return value |
| 打印 | print | Output |
| 并且 | and | Logical AND |
| 或者 | or | Logical OR |
| 非 | not | Logical NOT |
| 真 / 假 | true / false | Boolean values |
| 空 | none | None value |
| 跳出 | break | Break loop |
| 继续 | continue | Continue to next iteration |
| 类 | class | Class definition |
| 导入 | import | Import module |

### Built-in Functions

| Chinese | English | Description |
|---------|---------|-------------|
| 打印 | print | Print to console |
| 长度 | len | Get length |
| 字符串 | str | Convert to string |
| 整数 | int | Convert to integer |
| 浮点数 | float | Convert to float |
| 类型 | type | Get type |
| 范围 | range | Generate range |
| 输入 | input | User input |
| 绝对值 | abs | Absolute value |
| 最大值 | max | Maximum |
| 最小值 | min | Minimum |
| 求和 | sum | Sum |
| 排序 | sorted | Sort |
| 反转 | reversed | Reverse |
| 映射 | map | Map function |
| 过滤 | filter | Filter function |

### Technical Architecture

```
Source (Chinese) → Lexer → Token Stream → Parser → AST → Interpreter
```

- **Lexer**: Trie tree for keyword matching, longest match principle, full-width/half-width auto-mapping
- **Parser**: Recursive descent with full expression precedence support
- **Interpreter**: Tree-walking execution, scope chains, closure support

### Project Structure

```
zhlang/
├── main.py          # Entry point (REPL + file execution)
├── lexer.py         # Lexical analyzer
├── parser.py        # Syntax parser
├── ast_nodes.py     # AST node definitions
├── interpreter.py   # Interpreter
├── pyproject.toml   # Project config
├── examples/
│   └── demo.zhl     # Example program
└── tests/
    ├── test_lexer.py        # Lexer tests
    ├── test_parser.py       # Parser tests
    └── test_interpreter.py  # Interpreter tests
```

### Testing

```bash
# Run all tests
python -m pytest tests/ -v

# Run specific module tests
python -m pytest tests/test_lexer.py -v
python -m pytest tests/test_parser.py -v
python -m pytest tests/test_interpreter.py -v
```

Current: **116 tests passing**

### Development Roadmap

| Phase | Description | Status |
|-------|-------------|--------|
| Phase 1 | Lexer + Token | ✅ Done |
| Phase 2 | Parser + AST | ✅ Done |
| Phase 3 | Tree-walking Interpreter | ✅ Done |
| Phase 4 | Standard Library + Error Handling | 🔄 In Progress |
| Phase 5 | VS Code Extension | ⏳ Planned |
| Phase 6 | Documentation + Community | ⏳ Planned |

### Contributing

Issues and Pull Requests are welcome!

### License

MIT
