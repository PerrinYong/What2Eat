"""
Scoring System Factory

Unified factory for creating and managing different types of scorers.
This provides a clean interface for the decision engine to obtain scorers.
"""

from typing import Dict, Type, Optional
from src.decision.scoring import BaseScorer, EnhancedScorer, ScorerRegistry
from src.decision.scoring.basic_scorers import CommonScorer, HappyScorer, ConvenientScorer, ExploreScorer
from src.decision.scoring.dimension_scorer import DimensionScorer
from src.decision.scoring.health_scorer import HealthScorer
from src.decision.scoring.universal_scorer import (
    UniversalScorer, CommonModeScorer, HappyModeScorer, 
    ExploreModeScorer, ConvenientModeScorer
)
from src.models import UserContext, DecisionMode


class ScorerFactory:
    """
    评分器工厂类
    
    负责根据决策模式创建合适的评分器实例
    支持两套评分系统：
    1. 基础评分器（传统模式）
    2. 通用评分器（基于维度的新系统）
    """

    @staticmethod
    def create_scorer(mode: DecisionMode, use_universal: bool = True) -> BaseScorer:
        """
        根据决策模式创建评分器
        
        Args:
            mode: 决策模式
            use_universal: 是否使用通用评分系统（默认True）
            
        Returns:
            对应的评分器实例
        """
        if use_universal:
            return ScorerFactory.create_universal_scorer(mode)
        else:
            return ScorerFactory.create_basic_scorer(mode)
    
    @staticmethod
    def create_universal_scorer(mode: DecisionMode) -> UniversalScorer:
        """创建通用评分器（基于维度系统）"""
        universal_scorer_map = {
            DecisionMode.COMMON: CommonModeScorer,
            DecisionMode.HAPPY: HappyModeScorer,
            DecisionMode.HEALTH: HealthScorer,  # 健康模式继续使用增强版
            DecisionMode.CONVENIENT: ConvenientModeScorer,
            DecisionMode.EXPLORE: ExploreModeScorer,
        }
        
        scorer_class = universal_scorer_map.get(mode)
        if scorer_class is None:
            raise ValueError(f"不支持的决策模式: {mode}")
        
        return scorer_class()
    
    @staticmethod
    def create_basic_scorer(mode: DecisionMode) -> BaseScorer:
        """创建基础评分器（传统模式）"""
        basic_scorer_map = {
            DecisionMode.COMMON: CommonScorer,
            DecisionMode.HAPPY: HappyScorer,
            DecisionMode.HEALTH: HealthScorer,
            DecisionMode.CONVENIENT: ConvenientScorer,
            DecisionMode.EXPLORE: ExploreScorer,
        }
        
        scorer_class = basic_scorer_map.get(mode)
        if scorer_class is None:
            raise ValueError(f"不支持的决策模式: {mode}")
        
        return scorer_class()

    @staticmethod
    def create_dimension_scorer(mode_name: str = "dimension") -> DimensionScorer:
        """
        创建维度评分器
        
        Args:
            mode_name: 模式名称（用于调试）
            
        Returns:
            维度评分器实例
        """
        return DimensionScorer(mode_name)
    
    @staticmethod
    def create_health_scorer() -> HealthScorer:
        """创建健康模式评分器"""
        return HealthScorer()
    
    @staticmethod
    def register_all_scorers(registry: ScorerRegistry):
        """
        注册所有评分器类型到注册表
        
        Args:
            registry: 评分器注册表
        """
        # 注册基础评分器
        registry.register("common", CommonScorer)
        registry.register("happy", HappyScorer) 
        registry.register("convenient", ConvenientScorer)
        registry.register("explore", ExploreScorer)
        registry.register("health", HealthScorer)
        
        # 注册通用评分器
        registry.register("universal_common", CommonModeScorer)
        registry.register("universal_happy", HappyModeScorer)
        registry.register("universal_convenient", ConvenientModeScorer)
        registry.register("universal_explore", ExploreModeScorer)
        
        # 注册维度评分器
        registry.register("dimension", DimensionScorer)
        """
        创建维度评分器
        
        Args:
            mode_name: 模式名称（用于调试日志）
            
        Returns:
            维度评分器实例
        """
        return DimensionScorer(mode_name=mode_name)

    @staticmethod
    def register_all_scorers():
        """注册所有评分器到注册表中"""
        # 基础评分器
        ScorerRegistry.register("common", CommonScorer())
        ScorerRegistry.register("happy", HappyScorer())
        ScorerRegistry.register("convenient", ConvenientScorer())
        ScorerRegistry.register("explore", ExploreScorer())
        
        # 增强评分器
        ScorerRegistry.register("health", HealthScorer())
        
        # 维度评分器
        ScorerRegistry.register("dimension", DimensionScorer())

    @staticmethod
    def get_scorer_info() -> Dict[str, str]:
        """
        获取所有评分器的信息
        
        Returns:
            评分器信息字典 {名称: 描述}
        """
        return {
            "common": "常吃模式评分器 - 基于用户常吃清单",
            "happy": "快乐模式评分器 - 优先考虑口味匹配",
            "health": "健康模式评分器 - 提供营养分析和健康建议",
            "convenient": "方便模式评分器 - 优先考虑便利性",
            "explore": "探索模式评分器 - 平衡口味和新鲜感",
            "dimension": "维度评分器 - 基于多维度用户偏好",
        }


# 在模块加载时自动注册所有评分器
ScorerFactory.register_all_scorers()