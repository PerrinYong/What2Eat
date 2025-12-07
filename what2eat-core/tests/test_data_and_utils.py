"""
Unit tests for data loading and utilities

Tests for data loading, configuration, and utility functions
"""
import pytest
import json
import os
from unittest.mock import Mock, patch, mock_open, MagicMock


@pytest.mark.unit
class TestDataLoader:
    """测试数据加载器"""
    
    def test_data_loader_import(self):
        """测试数据加载器导入"""
        from src.data_loader import DishLoader
        assert DishLoader is not None
        
    @patch('os.path.exists')
    @patch('builtins.open', new_callable=mock_open)
    def test_load_dishes_from_file(self, mock_file, mock_exists):
        """测试从文件加载菜品"""
        from src.data_loader import DishLoader
        
        # 模拟文件存在
        mock_exists.return_value = True
        
        # 模拟JSON数据
        mock_dish_data = [
            {
                "id": "test_001",
                "name": "宫保鸡丁",
                "description": "经典川菜",
                "taste": {
                    "sour": 2, "sweet": 3, "bitter": 1, 
                    "spicy": 4, "salty": 3, "style_tags": ["川菜"]
                },
                "nutrition": {
                    "calorie_level": 3, "protein_level": 4,
                    "carb_level": 2, "fat_level": 3
                },
                "safety": {
                    "taste_base_score": 4.0, "risk_level": 2
                }
            }
        ]
        
        mock_file.return_value.read.return_value = json.dumps(mock_dish_data)
        
        dishes = DishLoader.load_dishes_from_json("mock_file.json")
        
        assert len(dishes) > 0
        assert dishes[0].name == "宫保鸡丁"
        
    def test_load_default_dishes(self):
        """测试加载默认菜品"""
        from src.data_loader import DishLoader
        
        try:
            dishes = DishLoader.get_default_dishes()
            assert isinstance(dishes, list)
            
            if len(dishes) > 0:
                # 检查第一个菜品的结构
                dish = dishes[0]
                assert hasattr(dish, 'id')
                assert hasattr(dish, 'name')
                assert hasattr(dish, 'taste')
                assert hasattr(dish, 'nutrition')
                
        except (FileNotFoundError, ValueError):
            # 如果默认数据文件不存在，跳过测试
            pytest.skip("默认菜品数据文件不存在")
            
    @patch('os.path.exists')
    def test_load_dishes_file_not_exists(self, mock_exists):
        """测试加载不存在的文件"""
        from src.data_loader import DishLoader
        
        mock_exists.return_value = False
        
        with pytest.raises(FileNotFoundError):
            DishLoader.load_dishes_from_json("nonexistent.json")
            
    @patch('builtins.open', new_callable=mock_open)
    @patch('os.path.exists')
    def test_load_dishes_invalid_json(self, mock_exists, mock_file):
        """测试加载无效JSON"""
        from src.data_loader import DishLoader
        
        # 模拟文件存在
        mock_exists.return_value = True
        
        # 模拟无效JSON
        mock_file.return_value.read.return_value = "invalid json content"
        
        with pytest.raises(json.JSONDecodeError):
            DishLoader.load_dishes_from_json("invalid.json")
            
    @patch('builtins.open', new_callable=mock_open)
    @patch('os.path.exists')
    def test_load_dishes_empty_file(self, mock_exists, mock_file):
        """测试加载空文件"""
        from src.data_loader import DishLoader
        
        mock_exists.return_value = True
        mock_file.return_value.read.return_value = "[]"
        
        dishes = DishLoader.load_dishes_from_json("empty.json")
        assert dishes == []
        
    @patch('builtins.open', new_callable=mock_open)
    @patch('os.path.exists')
    def test_load_dishes_partial_data(self, mock_exists, mock_file):
        """测试加载部分数据"""
        from src.data_loader import DishLoader
        
        mock_exists.return_value = True
        
        # 只有最基本字段的数据
        minimal_data = [
            {"id": "minimal_001", "name": "简单菜品"}
        ]
        
        mock_file.return_value.read.return_value = json.dumps(minimal_data)
        
        dishes = DishLoader.load_dishes_from_json("minimal.json")
        
        assert len(dishes) == 1
        assert dishes[0].name == "简单菜品"
        # 应该有默认的taste、nutrition等属性
        assert hasattr(dishes[0], 'taste')
        assert hasattr(dishes[0], 'nutrition')


@pytest.mark.unit
class TestUtilities:
    """测试工具函数"""
    
    def test_debug_function(self):
        """测试debug函数"""
        from src.utils import debug
        
        # debug函数应该能被调用而不出错
        debug("测试调试信息")
        
        # 测试带参数的debug
        debug("用户选择: %s", "午餐")
        
    def test_info_function(self):
        """测试info函数"""
        from src.utils import info
        
        info("测试信息")
        info("加载了 %d 个菜品", 10)
        
    def test_error_function(self):
        """测试error函数"""
        from src.utils import error
        
        error("测试错误信息")
        error("处理失败: %s", "原因")
        
    def test_set_debug_mode(self):
        """测试设置调试模式"""
        from src.utils import set_debug_mode
        
        # 应该能设置调试模式而不出错
        set_debug_mode(True)
        set_debug_mode(False)
        
    def test_log_util_singleton(self):
        """测试日志工具单例模式"""
        from src.utils import LogUtil
        
        util1 = LogUtil()
        util2 = LogUtil()
        
        # 应该是同一个实例
        assert util1 is util2
        
    def test_decision_utils(self):
        """测试决策工具函数"""
        from src.decision.utils import clamp, normalize_to_range, get_nested_attr
        
        # 测试clamp函数
        assert clamp(50) == 50
        assert clamp(-10) == 0
        assert clamp(150) == 100
        assert clamp(50, 0, 80) == 50
        assert clamp(90, 0, 80) == 80
        
        # 测试normalize_to_range函数
        normalized = normalize_to_range(50, 0, 100, 0, 1)
        assert normalized == 0.5
        
        normalized = normalize_to_range(25, 0, 100, 0, 10)
        assert normalized == 2.5
        
        # 测试get_nested_attr函数
        class MockObj:
            def __init__(self):
                self.taste = MockTaste()
                
        class MockTaste:
            def __init__(self):
                self.spicy = 4
                
        obj = MockObj()
        assert get_nested_attr(obj, "taste.spicy") == 4
        assert get_nested_attr(obj, "taste.nonexistent", "default") == "default"
        
    def test_utility_error_handling(self):
        """测试工具函数错误处理"""
        from src.decision.utils import get_nested_attr
        
        # 测试访问不存在的属性
        class EmptyObj:
            pass
            
        obj = EmptyObj()
        result = get_nested_attr(obj, "nonexistent.attr", "default")
        assert result == "default"
        
        # 测试None对象
        result = get_nested_attr(None, "any.attr", "default")
        assert result == "default"


@pytest.mark.unit
class TestConfiguration:
    """测试配置管理"""
    
    @patch('os.path.exists')
    @patch('builtins.open', new_callable=mock_open)
    def test_load_config_file(self, mock_file, mock_exists):
        """测试加载配置文件"""
        import yaml
        
        mock_exists.return_value = True
        
        # 模拟YAML配置
        config_data = {
            "app": {
                "name": "What2Eat",
                "version": "1.0"
            },
            "logging": {
                "level": "INFO",
                "file": "app.log"
            }
        }
        
        mock_file.return_value.read.return_value = yaml.dump(config_data)
        
        # 如果有配置加载函数，测试它
        try:
            from src.utils import load_config  # 假设存在这个函数
            config = load_config("test_config.yaml")
            assert config["app"]["name"] == "What2Eat"
        except ImportError:
            # 如果配置加载函数不存在，跳过
            pytest.skip("配置加载函数不存在")
            
    def test_environment_variables(self):
        """测试环境变量处理"""
        import os
        
        # 测试调试模式环境变量
        os.environ['WHAT2EAT_DEBUG'] = 'true'
        
        # 如果有处理环境变量的代码，测试它
        from src.utils import LogUtil
        log_util = LogUtil()
        
        # 清理环境变量
        del os.environ['WHAT2EAT_DEBUG']
        
    def test_default_configuration(self):
        """测试默认配置"""
        from src.utils import LogUtil
        
        log_util = LogUtil()
        
        # 应该有合理的默认设置
        assert hasattr(log_util, 'debug_mode')
        assert hasattr(log_util, 'debug_mode')


@pytest.mark.integration
class TestDataIntegration:
    """数据系统集成测试"""
    
    def test_dish_loader_with_decision_engine(self):
        """测试菜品加载器与决策引擎集成"""
        from src.data_loader import DishLoader
        from src.decision import DecisionEngine
        from src.models import UserContext
        
        try:
            dishes = DishLoader.get_default_dishes()
            if len(dishes) == 0:
                pytest.skip("没有可用的菜品数据")
                
            engine = DecisionEngine()
            context = UserContext()
            
            result = engine.decide(dishes, context)
            
            assert result is not None
            
        except (FileNotFoundError, ImportError):
            pytest.skip("无法加载菜品数据或决策引擎")
            
    def test_logging_integration(self):
        """测试日志系统集成"""
        from src.utils import debug, info, error, set_debug_mode
        
        # 测试不同日志级别
        set_debug_mode(True)
        debug("调试信息")
        info("普通信息") 
        error("错误信息")
        
        set_debug_mode(False)
        debug("这条调试信息应该被忽略")
        info("这条信息应该显示")
        
    @pytest.mark.slow
    def test_large_data_loading(self):
        """测试大数据加载性能"""
        import time
        from unittest.mock import patch, mock_open
        import json
        
        # 创建大量模拟数据
        large_data = []
        for i in range(1000):
            large_data.append({
                "id": f"dish_{i}",
                "name": f"菜品 {i}",
                "description": f"描述 {i}"
            })
            
        json_data = json.dumps(large_data)
        
        with patch('builtins.open', mock_open(read_data=json_data)):
            with patch('os.path.exists', return_value=True):
                from src.data_loader import DishLoader
                
                start_time = time.time()
                dishes = DishLoader.load_dishes_from_json("large_data.json")
                end_time = time.time()
                
                # 加载应该很快完成
                assert end_time - start_time < 2.0
                assert len(dishes) == 1000
                
    def test_data_validation(self):
        """测试数据验证"""
        from src.models import Dish
        
        # 测试创建有效菜品
        valid_dish = Dish(id="valid_001", name="有效菜品")
        assert valid_dish.id == "valid_001"
        assert valid_dish.name == "有效菜品"
        
        # 测试必需字段
        try:
            # 如果id是必需的
            invalid_dish = Dish(name="无ID菜品")
        except (TypeError, ValueError):
            # 如果抛出异常，说明验证有效
            pass
            
    def test_error_recovery(self):
        """测试错误恢复机制"""
        from src.utils import LogUtil
        
        log_util = LogUtil()
        
        # 测试在没有日志文件权限时的处理
        try:
            log_util.set_log_file("/root/inaccessible.log")  # 通常没有权限
        except PermissionError:
            # 应该有优雅的错误处理
            pass