"""zhlang 中文编程语言 - 入口"""

import sys
from .interpreter import Interpreter
from .lexer import Lexer


def run(source: str, debug_tokens: bool = False):
    if debug_tokens:
        for tok in Lexer(source).tokenize():
            print(tok)
    else:
        Interpreter().run(source)


def repl():
    print("zhlang 中文编程语言 v0.1.0")
    print("输入 '退出' 或 Ctrl+C 退出")
    interp = Interpreter()
    while True:
        try:
            line = input(">>> ")
            if line.strip() in ("退出", "exit", "quit"):
                break
            result = interp.run(line)
            if result is not None:
                print(result)
        except KeyboardInterrupt:
            print("\n再见！")
            break
        except Exception as e:
            print(f"错误: {e}")


def main():
    debug = '--tokens' in sys.argv
    args = [a for a in sys.argv[1:] if a != '--tokens']

    if args:
        filepath = args[0]
        with open(filepath, "r", encoding="utf-8") as f:
            source = f.read()
        run(source, debug_tokens=debug)
    else:
        repl()


if __name__ == "__main__":
    main()
