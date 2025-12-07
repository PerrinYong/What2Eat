"""
Simple test file to verify test framework setup

This is a minimal test to ensure pytest is working correctly
"""
import pytest


@pytest.mark.smoke
def test_basic_imports():
    """测试基本导入功能"""
    # 测试标准库导入
    import json
    import os
    import sys
    assert json
    assert os
    assert sys
    
    
@pytest.mark.smoke  
def test_pytest_working():
    """测试pytest框架正常工作"""
    assert True
    assert 1 == 1
    assert "hello" == "hello"
    
    
@pytest.mark.unit
def test_basic_math():
    """测试基础数学运算"""
    assert 1 + 1 == 2
    assert 5 * 2 == 10
    assert 10 / 2 == 5
    
    
@pytest.mark.unit
def test_string_operations():
    """测试字符串操作"""
    test_str = "What2Eat"
    assert len(test_str) == 8
    assert test_str.lower() == "what2eat"
    assert "2" in test_str
    

@pytest.mark.unit
def test_list_operations():
    """测试列表操作"""
    test_list = [1, 2, 3, 4, 5]
    assert len(test_list) == 5
    assert 3 in test_list
    assert test_list[0] == 1
    assert test_list[-1] == 5


def test_fixture_example(sample_dish):
    """测试fixture使用"""
    # 使用conftest.py中定义的fixture
    assert sample_dish is not None
    assert sample_dish.name == "宫保鸡丁"
    assert sample_dish.id == "test_001"


@pytest.mark.parametrize("input_val,expected", [
    (1, 2),
    (2, 4), 
    (3, 6),
    (4, 8)
])
def test_parametrized_double(input_val, expected):
    """测试参数化测试"""
    assert input_val * 2 == expected


class TestExampleClass:
    """测试类示例"""
    
    def test_class_method_1(self):
        """测试类方法1"""
        assert True
        
    def test_class_method_2(self):
        """测试类方法2"""
        result = [i for i in range(5)]
        assert result == [0, 1, 2, 3, 4]
        
    @pytest.mark.slow
    def test_slow_operation(self):
        """测试慢速操作（模拟）"""
        import time
        time.sleep(0.1)  # 模拟慢速操作
        assert True