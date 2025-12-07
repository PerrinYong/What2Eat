# 重构后的评分系统架构文档

## 🏗️ 架构概览

重构后的评分系统采用了更加清晰、对称和可扩展的分层架构：

```
src/decision/scoring/
├── __init__.py          # 核心抽象类和工具
├── basic_scorers.py     # 基础模式评分器
├── dimension_scorer.py  # 维度评分器
├── health_scorer.py     # 健康模式增强评分器
└── factory.py          # 评分器工厂和注册系统
```

## 📊 核心抽象层 (`__init__.py`)

### BaseScorer
所有评分器的基础接口，提供统一的评分方法：
```python
def score(self, dish: Dish, context: UserContext) -> float
```

### EnhancedScorer
支持详细推荐信息的增强评分器基类：
```python
def score_with_details(self, dish: Dish, context: UserContext) -> Dict[str, Any]
```

### ScorerRegistry
评分器注册表，管理所有评分器的注册和获取。

## 🎯 基础评分器层 (`basic_scorers.py`)

实现传统的模式特定评分逻辑，专注于简单、直接的评分算法：

- **CommonScorer** - 常吃模式：基于常吃清单和好吃程度
- **HappyScorer** - 快乐模式：优先考虑口味匹配和好吃程度
- **ConvenientScorer** - 方便模式：根据场景优化便利性评分
- **ExploreScorer** - 探索模式：平衡口味和新鲜感

特点：
- 单一职责，每个评分器专注一个模式
- 算法简洁明了，易于理解和维护
- 继承自 `BaseScorer`，提供统一接口

## 📏 维度评分器层 (`dimension_scorer.py`)

### DimensionScorer
通用的维度评分框架，支持基于用户多维度偏好的评分：

- **目标匹配型** (`target_match`)：用户有明确理想值，越接近越好
- **单调型** (`monotonic`)：越大越好或越小越好，支持方向和强度

特点：
- 高度可配置，通过 `dimensions.py` 定义维度映射
- 支持软性偏好的量化评分
- 为高级个性化推荐提供基础

## 💊 健康增强评分器层 (`health_scorer.py`)

### HealthScorer
专为健康模式设计的增强评分器，继承自 `EnhancedScorer`：

- **营养适配评分** - 基于健康目标的精准营养分析
- **详细推荐理由** - 目标→原则→结果的三层解释体系
- **配量建议** - 根据目标和热量档提供精确分量指导
- **运动建议** - 科学的有氧和力量训练建议

特点：
- 提供最丰富的推荐信息
- 支持减脂、维持、增重三种健康目标
- 集成营养学原理和运动科学

## 🏭 工厂管理层 (`factory.py`)

### ScorerFactory
统一的评分器创建和管理入口：

```python
# 根据模式创建评分器
scorer = ScorerFactory.create_scorer(DecisionMode.HEALTH)

# 创建维度评分器
dimension_scorer = ScorerFactory.create_dimension_scorer("custom_mode")

# 获取所有评分器信息
info = ScorerFactory.get_scorer_info()
```

特点：
- 隐藏创建复杂性，提供统一接口
- 自动注册所有评分器
- 支持扩展和插件化

## 🔄 架构优势

### 1. 清晰的职责分离
- **基础评分器** - 传统模式逻辑
- **维度评分器** - 通用偏好处理
- **增强评分器** - 复杂推荐逻辑
- **工厂系统** - 统一管理

### 2. 高度的可扩展性
- 新增评分器只需实现对应接口
- 支持插件化扩展
- 配置驱动的维度系统

### 3. 对称的设计模式
- 所有评分器都继承统一基类
- 一致的方法签名和返回格式
- 统一的错误处理和日志记录

### 4. 易于测试和维护
- 每个组件职责单一
- 清晰的依赖关系
- 完整的单元测试覆盖

## 📈 使用示例

### 基础用法
```python
from src.decision.scoring.factory import ScorerFactory

# 创建健康评分器
scorer = ScorerFactory.create_scorer(DecisionMode.HEALTH)

# 基础评分
score = scorer.score(dish, context)

# 详细推荐（仅增强评分器支持）
details = scorer.score_with_details(dish, context)
```

### 决策引擎集成
```python
from src.decision.engine import DecisionEngine

engine = DecisionEngine()
result = engine.decide(dishes, context)

# 自动获取对应的评分器和推荐信息
if result.health_recommendations:
    # 健康模式的详细建议
    print(result.health_recommendations)
```

## 🔧 扩展指南

### 添加新的基础评分器
1. 继承 `BaseScorer`
2. 实现 `score()` 方法
3. 在 `factory.py` 中注册

### 添加新的增强评分器
1. 继承 `EnhancedScorer`
2. 实现 `score_with_details()` 方法
3. 定义详细信息的数据结构
4. 在工厂中注册

### 扩展维度系统
1. 在 `dimensions.py` 中定义新维度
2. 更新菜品数据模型
3. 配置评分类型和范围

这个重构后的架构为 What2Eat 决策系统提供了一个坚实、灵活和可扩展的基础，支持未来各种复杂的推荐需求。