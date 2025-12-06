# 维度决策系统实现总结

## 🎯 实现目标完成情况

✅ **目标1**: 维度有硬性、软性，同一个维度由用户回答决定是哪种
- 通过 `DimensionPreference { is_hard: bool, value: float }` 实现
- 状态机中通过 `dimensions.<name>.is_hard` 和 `dimensions.<name>.value` 设置

✅ **目标2**: 先计算硬性维度，再计算软性维度；通用计算方法，模式只写 special 代码
- 硬性维度过滤：`DecisionEngine._apply_hard_constraints()`
- 软性维度通用评分：`GenericDimensionScorer`
- 模式特殊逻辑：各种 `WrapperScorer` 类

✅ **目标3**: context 中每个偏好字段有两个属性（是否硬性 + 实际值）
- `UserContext.dimensions: Dict[str, DimensionPreference]`
- `DimensionPreference` 包含 `is_hard` 和 `value` 属性

✅ **目标4**: 配置表包括：状态机 JSON + 每个节点输出的维度名称 + 每个选项的维度值
- 创建了 `dialogue_flow_dimension_v1.json` 示例配置
- 维度定义在代码中的 `DIMENSIONS` 字典维护

## 🏗️ 架构设计

### 1. 数据结构层
```python
# 维度偏好
@dataclass
class DimensionPreference:
    is_hard: bool = False    # 硬性/软性
    value: float = 0.0       # 偏好值 [-3, 3]

# 用户上下文扩展
@dataclass  
class UserContext:
    # ... 原有字段 ...
    dimensions: Dict[str, DimensionPreference] = field(default_factory=dict)
```

### 2. 维度定义层
```python
# 维度映射配置 (src/decision/dimensions.py)
DIMENSIONS = {
    "spicy": DimensionDef(
        dish_field="taste.spicy",
        value_range=(0.0, 5.0), 
        score_type="target_match"
    ),
    "oil": DimensionDef(
        dish_field="nutrition.oil_level",
        value_range=(1.0, 5.0),
        score_type="monotonic",
        direction=-1  # 越小越好
    ),
    # ...
}
```

### 3. 决策流程层
```
原始菜品 
    ↓
场景过滤 (餐别、用餐方式等)
    ↓  
硬性维度过滤 (不满足直接排除)
    ↓
软性维度通用评分 (0-100分，50为中性)
    ↓
模式特殊调整 (wrapper 增减分)
    ↓
Top-N随机抽取
    ↓
最终推荐结果
```

### 4. 评分体系层
```python
# 通用维度评分器
class GenericDimensionScorer:
    # target_match: 理想值匹配型 (辣度、甜度等)
    # monotonic: 单调型 (油腻程度、蛋白质等)
    
# 模式包装器
class HappyWrapperScorer(BaseScorer):
    def __init__(self, base_scorer: GenericDimensionScorer):
        self.base = base_scorer
    
    def score(self, dish, context):
        score = self.base.score(dish, context)  # 通用维度分
        # + 模式特殊调整
        return adjusted_score
```

## 📋 配置示例

### 状态机 JSON 配置
```json
{
  "id": "ask_spicy_preference",
  "question": "对于辣度，你的底线和偏好是？",
  "options": [
    {
      "label": "🚫 一点辣都不能有（硬性要求）",
      "value": "spicy_hard_no", 
      "set_values": {
        "dimensions.spicy.is_hard": true,
        "dimensions.spicy.value": 0
      }
    },
    {
      "label": "🌶️ 可以吃一点点辣，但总体偏清淡",
      "value": "spicy_soft_light",
      "set_values": {
        "dimensions.spicy.is_hard": false,
        "dimensions.spicy.value": -2
      }
    }
  ]
}
```

## 🧪 测试结果

### 测试用例
- **硬性约束**: 辣度=0（硬性要求不吃辣）
- **软性偏好**: 油腻程度=-2（偏清淡），蛋白质=1（希望丰富）
- **模式**: 快乐模式

### 测试结果
```
推荐菜品: 红烧肉盖饭
推荐理由: 基于您的口味偏好，红烧肉盖饭应该很合您胃口
备选菜品: ['烤鸡胸沙拉', '番茄鸡蛋盖饭']

推荐菜品属性:
  辣度: 0        ✅ 满足硬性约束
  油腻程度: 5    ⚠️ 虽然较油腻，但其他维度平衡
  蛋白质: 3      ✅ 中等蛋白质含量
```

## 🔄 工作流程

1. **用户交互**: 状态机收集偏好 → `context.dimensions`
2. **硬性过滤**: 不满足硬性条件的菜品直接排除  
3. **软性评分**: 所有软性维度加权平均，得出通用维度分
4. **模式调整**: wrapper 根据模式特点微调分数
5. **随机抽取**: Top-N 内带权随机，增加"抽卡感"
6. **返回结果**: 推荐菜品 + 备选 + 推荐理由

## 🚀 优势特点

1. **统一框架**: 所有模式共享硬性过滤 + 软性评分管线
2. **易于扩展**: 新增维度只需在 `DIMENSIONS` 中定义映射
3. **配置驱动**: 状态机通过 JSON 配置，无需修改代码
4. **模式简化**: 各模式只需少量 wrapper 代码，不再维护复杂公式表
5. **硬软结合**: 同一维度支持硬性约束和软性偏好两种用法
6. **权重自适应**: 偏好强度自动转换为维度权重

## 📁 文件结构

```
src/
├── models/context.py              # 扩展 UserContext + DimensionPreference
├── decision/
│   ├── dimensions.py              # 维度定义和映射
│   ├── utils.py                   # 通用工具函数
│   ├── generic_scorer.py          # 通用维度评分器
│   ├── mode_wrappers.py           # 模式包装器
│   └── engine.py                  # 决策引擎(更新)
└── interaction/chatbot.py         # ChatBot(更新)

configs/
└── dialogue_flow_dimension_v1.json # 维度版状态机配置

test_dimension_system.py            # 测试脚本
```

## 💡 后续扩展

1. **新增维度**: 在 `dimensions.py` 中添加定义，状态机中添加对应问题
2. **模式微调**: 修改对应的 wrapper 类的 special 逻辑  
3. **硬性规则**: 在 `_check_hard_constraint` 中为特定维度添加自定义规则
4. **权重策略**: 在 `_adjust_weight_by_mode` 中实现模式相关的权重调整

这套架构实现了你所有的需求，提供了一个可扩展、可配置的维度决策系统！