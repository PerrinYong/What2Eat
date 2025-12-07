# What2Eat 测试套件

这是 What2Eat 项目的现代化单元测试套件，使用 pytest 框架构建。

## 📋 目录结构

```
tests/
├── __init__.py                 # 测试包初始化
├── conftest.py                 # pytest配置和共享fixtures  
├── test_models.py              # 数据模型测试
├── test_decision_engine.py     # 决策引擎测试
├── test_scoring_systems.py     # 评分系统测试
├── test_interaction.py         # 交互系统测试
├── test_data_and_utils.py      # 数据加载和工具测试
├── test_integration.py         # 集成测试
└── test_basic_framework.py     # 框架基础测试
```

## 🧪 测试分类

### 单元测试 (`@pytest.mark.unit`)
- **数据模型测试**: `test_models.py`
- **决策引擎核心逻辑**: `test_decision_engine.py` 
- **评分算法**: `test_scoring_systems.py`
- **交互组件**: `test_interaction.py`
- **工具函数**: `test_data_and_utils.py`

### 集成测试 (`@pytest.mark.integration`)
- **端到端工作流**: `test_integration.py`
- **组件间协作**: 各测试文件中的集成测试类
- **真实场景模拟**: `test_integration.py`

### 冒烟测试 (`@pytest.mark.smoke`)
- **基础功能验证**: `test_basic_framework.py`
- **快速健康检查**: 关键路径测试

### 性能测试 (`@pytest.mark.slow`)
- **大数据集测试**: 100+ 菜品决策性能
- **并发测试**: 多线程决策场景
- **内存使用测试**: 长时间运行检查

## 🛠️ 运行测试

### 使用测试运行脚本 (推荐)
```bash
# 运行所有测试
python run_tests.py

# 只运行单元测试
python run_tests.py --type unit

# 只运行集成测试  
python run_tests.py --type integration

# 生成覆盖率报告
python run_tests.py --type coverage

# 详细输出
python run_tests.py --verbose

# 并行测试
python run_tests.py --parallel 4

# 遇到失败立即停止
python run_tests.py --fail-fast
```

### 直接使用 pytest
```bash
# 运行所有测试
pytest

# 按标记运行
pytest -m unit          # 单元测试
pytest -m integration   # 集成测试  
pytest -m smoke         # 冒烟测试
pytest -m "not slow"    # 排除慢速测试

# 覆盖率测试
pytest --cov=src --cov-report=html

# 详细输出
pytest -v -s

# 并行运行
pytest -n 4

# 指定测试文件
pytest tests/test_models.py

# 指定测试函数
pytest tests/test_models.py::TestDishModel::test_dish_creation
```

## 📊 测试覆盖目标

| 模块 | 目标覆盖率 | 重点测试 |
|------|------------|----------|
| `src.models` | 95%+ | 数据结构、验证逻辑 |
| `src.decision` | 90%+ | 决策算法、过滤器 |
| `src.scoring` | 90%+ | 评分算法、工厂模式 |
| `src.interaction` | 85%+ | 状态机、对话流程 |
| `src.utils` | 80%+ | 工具函数、日志系统 |
| **总体目标** | **85%+** | **关键业务逻辑** |

## 🔧 测试配置

### pytest.ini
```ini
[tool:pytest]
testpaths = tests
addopts = -v --tb=short --cov=src --cov-report=html
markers =
    unit: Unit tests
    integration: Integration tests
    slow: Slow running tests
    smoke: Smoke tests
```

### requirements-test.txt
```
pytest>=7.4.0           # 测试框架
pytest-mock>=3.12.0     # Mock支持
pytest-cov>=4.1.0       # 覆盖率测试
pytest-xdist>=3.3.1     # 并行测试
coverage>=7.3.0         # 覆盖率工具
```

## 🧩 Fixtures 说明

### 数据 Fixtures
- `sample_dish`: 标准测试菜品 (宫保鸡丁)
- `healthy_dish`: 健康菜品 (清蒸鸡胸肉)  
- `unhealthy_dish`: 不健康菜品 (炸鸡汉堡)
- `test_dishes`: 菜品列表组合

### 上下文 Fixtures
- `basic_context`: 基础用户上下文
- `health_context`: 健康模式上下文
- `happy_context`: 快乐模式上下文
- `convenient_context`: 方便模式上下文

### 组件 Fixtures
- `decision_engine`: 决策引擎实例
- `scorer_factory`: 评分器工厂

### 参数化 Fixtures
- `all_modes`: 所有决策模式
- `all_health_goals`: 所有健康目标
- `all_meal_types`: 所有用餐类型
- `all_scene_types`: 所有场景类型

## 🔄 CI/CD 集成

### GitHub Actions
- **多平台测试**: Ubuntu, Windows, macOS
- **多版本Python**: 3.8, 3.9, 3.10, 3.11
- **自动化流水线**: 
  - 代码检查 (flake8, mypy)
  - 单元测试
  - 集成测试  
  - 覆盖率报告
  - 安全扫描

### 测试阶段
1. **Lint检查**: 代码风格和语法
2. **单元测试**: 快速反馈
3. **集成测试**: 组件协作
4. **冒烟测试**: 部署验证
5. **性能测试**: 性能回归检测

## 🐛 测试最佳实践

### 1. 测试命名规范
```python
def test_[功能]_[场景]_[预期结果]():
    """明确的测试描述"""
    # Given - 设置测试数据
    # When - 执行被测试功能  
    # Then - 验证结果
```

### 2. 使用合适的断言
```python
# 好的断言
assert dish.name == "宫保鸡丁"
assert len(dishes) == 3
assert score > 0

# 避免模糊断言
assert dish  # 太模糊
assert result  # 不明确
```

### 3. 隔离测试
```python
@patch('src.data_loader.DishLoader')
def test_with_mock(mock_loader):
    """使用mock隔离外部依赖"""
    mock_loader.return_value = test_data
    # 测试逻辑
```

### 4. 参数化测试
```python
@pytest.mark.parametrize("input,expected", [
    (DecisionMode.HAPPY, "快乐模式"),
    (DecisionMode.HEALTH, "健康模式"),
])
def test_mode_display(input, expected):
    assert get_mode_name(input) == expected
```

## 📈 覆盖率报告

运行覆盖率测试后，查看报告：
```bash
# 生成HTML报告
pytest --cov=src --cov-report=html

# 查看报告
open htmlcov/index.html  # macOS/Linux
start htmlcov/index.html # Windows
```

## 🔍 调试测试

```bash
# 详细输出
pytest -v -s

# 只运行失败的测试
pytest --lf

# 进入调试器
pytest --pdb

# 显示最慢的10个测试
pytest --durations=10
```

## ✅ 健康检查

快速验证测试环境：
```bash
# 基础框架测试
pytest tests/test_basic_framework.py -v

# 冒烟测试
pytest -m smoke

# 检查覆盖率配置
pytest --cov=src --cov-report=term-missing tests/test_basic_framework.py
```

---

## 🤝 贡献指南

1. **添加新功能时**: 同步添加对应测试
2. **修改现有代码**: 确保相关测试通过
3. **提交前检查**: 运行完整测试套件
4. **覆盖率要求**: 新代码覆盖率不低于80%

---

> 💡 **提示**: 使用 `python run_tests.py --type all` 运行完整测试套件，确保所有功能正常工作！