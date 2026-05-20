"""安全测试 - 验证安全限制生效"""

import pytest
from zhlang.interpreter import Interpreter, ZhlRuntimeError, SAFE_MODULES


def _run(source: str):
    return Interpreter().run(source)


class TestImportSandbox:
    """测试导入白名单"""

    def test_safe_module_allowed(self):
        """允许导入白名单中的模块"""
        _run('导入 math')
        _run('从 math 导入 pi')

    def test_os_blocked(self):
        """禁止导入 os"""
        with pytest.raises(ZhlRuntimeError, match="安全限制.*禁止导入"):
            _run('导入 os')

    def test_subprocess_blocked(self):
        """禁止导入 subprocess"""
        with pytest.raises(ZhlRuntimeError, match="安全限制.*禁止导入"):
            _run('导入 subprocess')

    def test_sys_blocked(self):
        """禁止导入 sys"""
        with pytest.raises(ZhlRuntimeError, match="安全限制.*禁止导入"):
            _run('导入 sys')

    def test_from_import_blocked(self):
        """禁止 from os import system"""
        with pytest.raises(ZhlRuntimeError, match="安全限制.*禁止导入"):
            _run('从 os 导入 system')

    def test_from_import_attr_blocked(self):
        """禁止访问白名单模块中的未授权属性"""
        with pytest.raises(ZhlRuntimeError, match="安全限制.*禁止访问"):
            _run('从 math 导入 __loader__')

    def test_safe_attr_allowed(self):
        """允许访问白名单模块中的授权属性"""
        result = _run('从 math 导入 pi\npi')
        assert abs(result - 3.141592653589793) < 1e-10


class TestLoopLimits:
    """测试循环迭代限制"""

    def test_while_loop_limit(self):
        """while 死循环应被终止"""
        with pytest.raises(ZhlRuntimeError, match="安全限制.*迭代上限"):
            _run('当 真:\n    x = 1')

    def test_for_loop_limit(self):
        """超大 for 循环应被终止"""
        with pytest.raises(ZhlRuntimeError, match="安全限制.*迭代上限"):
            _run('对于 i 在 范围(999999):\n    x = 1')

    def test_normal_loop_works(self):
        """正常循环不受影响"""
        result = _run('总和 = 0\n对于 i 在 范围(100):\n    总和 = 总和 + i\n总和')
        assert result == 4950


class TestRecursionLimits:
    """测试递归深度限制"""

    def test_recursion_limit(self):
        """无限递归应被终止"""
        with pytest.raises(ZhlRuntimeError, match="安全限制.*递归深度"):
            _run('定义 f():\n    f()\nf()')

    def test_normal_recursion_works(self):
        """正常递归不受影响"""
        result = _run('定义 阶乘(n):\n    如果 n 小于等于 1:\n        返回 1\n    返回 n * 阶乘(n - 1)\n阶乘(10)')
        assert result == 3628800


class TestCallableSandbox:
    """测试函数调用沙箱"""

    def test_cannot_call_module_directly(self):
        """禁止直接调用模块对象"""
        with pytest.raises(ZhlRuntimeError, match="安全限制.*禁止访问"):
            # 尝试访问模块的私有属性
            _run('从 math 导入 __loader__')
