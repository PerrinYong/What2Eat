"""
Health Mode Enhanced Scorer

Comprehensive health-focused scoring system with detailed recommendations.
This provides nutrition analysis, portion advice, and exercise recommendations.
"""

from typing import List, Optional, Dict, Any

from src.decision.scoring import BaseScorer, EnhancedScorer, clamp
from src.models import Dish, UserContext, DecisionMode, HealthGoal
from src.models.health import HealthReason, PortionAndExerciseAdvice, HealthRecommendation


class HealthScorer(EnhancedScorer):
    """
    健康模式增强评分器
    
    提供完整的健康推荐功能：
    - 营养适配性评分
    - 详细的推荐理由
    - 配量建议
    - 运动建议
    """

    def score(self, dish: Dish, context: UserContext) -> float:
        """基础评分接口"""
        if not self._passes_basic_filter(dish, context):
            return float('-inf')
        
        # 1) 营养适配分
        nutrition_score = self._compute_nutrition_score(dish, context)

        # 2) 菜本身"好吃程度" + 风险
        taste_base_norm = self._normalize_1_to_5(dish.safety.taste_base_score)
        risk_penalty = self._risk_level_to_penalty(dish.safety.risk_level)

        # 3) 综合评分（权重可调）
        final_score = (
            0.5 * nutrition_score    # 健康适配
            + 0.3 * taste_base_norm  # 好吃程度
            + 0.2 * (100.0 - risk_penalty)  # 越不容易踩雷越好
        )
        return clamp(final_score, 0.0, 100.0)

    def score_with_details(self, dish: Dish, context: UserContext) -> Dict[str, Any]:
        """健康模式评分并返回详细推荐信息"""
        # 基础过滤
        if not self._passes_basic_filter(dish, context):
            return {'score': float('-inf'), 'details': None}

        # 1) 营养适配分
        nutrition_score = self._compute_nutrition_score(dish, context)

        # 2) 菜本身"好吃程度" + 风险
        taste_base_norm = self._normalize_1_to_5(dish.safety.taste_base_score)
        risk_penalty = self._risk_level_to_penalty(dish.safety.risk_level)

        # 3) 综合评分（权重可调）
        final_score = (
            0.5 * nutrition_score    # 健康适配
            + 0.3 * taste_base_norm  # 好吃程度
            + 0.2 * (100.0 - risk_penalty)  # 越不容易踩雷越好
        )
        final_score = clamp(final_score, 0.0, 100.0)

        # 4) 构造详细推荐信息
        health_recommendation = self._build_health_recommendation(
            final_score, dish, context, nutrition_score
        )

        return {
            'score': final_score,
            'details': health_recommendation
        }

    def _passes_basic_filter(self, dish: Dish, context: UserContext) -> bool:
        """健康模式基础过滤"""
        # 餐别 / 场景适配
        if context.meal_type not in dish.suitable_meals:
            return False
        if context.place not in dish.suitable_scenes:
            return False

        # 食材禁忌
        taboos = context.taboos
        tags = set(dish.taste.style_tags or [])

        if taboos.no_beef and "beef" in tags:
            return False
        if taboos.no_lamb and "lamb" in tags:
            return False
        if taboos.no_seafood and "seafood" in tags:
            return False
        if taboos.no_offal and "offal" in tags:
            return False
        if taboos.no_coriander and "coriander" in tags:
            return False

        # 不吃辣
        if taboos.no_spicy and dish.taste.spicy > 0:
            return False

        # 太油腻
        if taboos.no_too_greasy and dish.nutrition.oil_level >= 4:
            return False

        return True

    def _compute_nutrition_score(self, dish: Dish, context: UserContext) -> float:
        """计算营养适配评分"""
        goal = context.health_goal
        n = dish.nutrition

        score = 50.0  # 基线

        cal = n.calorie_level
        pro = n.protein_level
        carb = n.carb_level
        fat = n.fat_level
        sugar = n.sugar_level
        proc = n.processed_level
        sat = n.satiety_level

        if goal == HealthGoal.CUT_FAT:
            # 减脂：热量偏低/中等 + 高蛋白 + 适中碳水 + 低脂/低糖/低加工 + 高饱腹
            if cal <= 2:
                score += 12
            elif cal == 3:
                score += 6
            else:  # 4-5
                score -= 12

            if pro >= 4:
                score += 12
            elif pro == 3:
                score += 6
            else:  # <=2
                score -= 6

            # 碳水适中
            if 2 <= carb <= 3:
                score += 4
            elif carb >= 5:
                score -= 6
            elif carb <= 1:
                score -= 4

            # 脂肪 & 糖
            if fat >= 4:
                score -= 10
            elif fat <= 2:
                score += 4

            if sugar >= 4:
                score -= 8
            elif sugar <= 2:
                score += 3

            # 加工度
            if proc <= 2:
                score += 6
            elif proc >= 4:
                score -= 6

            # 饱腹感
            if sat >= 4:
                score += 6
            elif sat <= 2:
                score -= 4

        elif goal == HealthGoal.MAINTAIN:
            # 维持：热量适中 + 营养均衡 + 中等加工度
            if cal == 3:
                score += 10
            elif cal in (2, 4):
                score += 5
            else:
                score -= 5

            # 营养均衡
            if 2 <= pro <= 4 and 2 <= carb <= 4 and 2 <= fat <= 4:
                score += 10

            # 加工度不过高
            if proc <= 3:
                score += 5
            else:
                score -= 5

        elif goal == HealthGoal.GAIN:
            # 增重：热量偏高 + 碳水+蛋白充足 + 加工度不过分
            if cal >= 4:
                score += 12
            elif cal == 3:
                score += 6
            else:  # 1-2
                score -= 4

            # 碳水
            if carb >= 4:
                score += 8
            elif carb in (2, 3):
                score += 4

            # 蛋白
            if pro >= 3:
                score += 8
            elif pro == 2:
                score += 4

            # 加工度太高，适当减分
            if proc >= 4:
                score -= 4
            elif proc <= 2:
                score += 3

        return clamp(score, 0.0, 100.0)

    def _build_health_recommendation(self, score: float, dish: Dish, 
                                   context: UserContext, nutrition_score: float) -> HealthRecommendation:
        """构建完整的健康推荐信息"""
        reason = self._build_health_reason(dish, context)
        advice = self._build_portion_and_exercise_advice(dish, context)
        
        return HealthRecommendation(
            score=score,
            reason=reason,
            advice=advice
        )

    def _build_health_reason(self, dish: Dish, context: UserContext) -> HealthReason:
        """生成健康推荐理由"""
        goal = context.health_goal

        if goal == HealthGoal.CUT_FAT:
            goal_text = "减脂 / 控制体重"
            principles = [
                "整体控制热量在偏低或中等水平",
                "提高蛋白质比例，帮助保留或增加肌肉",
                "降低脂肪、糖分和加工度，减少不健康因素",
                "提升饱腹感，减少想吃零食的冲动"
            ]
        elif goal == HealthGoal.MAINTAIN:
            goal_text = "体重维持 / 日常健康饮食"
            principles = [
                "保持热量在适中水平",
                "保证蛋白、碳水和脂肪的相对均衡",
                "避免长期大量摄入高度加工的食物"
            ]
        else:  # GAIN
            goal_text = "增重 / 增肌"
            principles = [
                "在日常基础上适度提高总热量摄入",
                "保证碳水和蛋白质充足，为训练和恢复提供原料",
                "控制加工度不过分夸张，不靠垃圾食品堆热量"
            ]

        # 生成菜品分析
        n = dish.nutrition
        analysis: List[str] = []

        # 热量分析
        if n.calorie_level <= 2:
            analysis.append("这道菜整体热量偏低。")
        elif n.calorie_level == 3:
            analysis.append("这道菜热量中等，适合作为一餐主菜。")
        else:
            analysis.append("这道菜热量偏高，需要注意搭配和分量。")

        # 蛋白质分析
        if n.protein_level >= 4:
            analysis.append("蛋白质含量偏高，有利于肌肉修复和提升饱腹感。")
        elif n.protein_level <= 2:
            analysis.append("蛋白质相对不高，可以考虑额外搭配鸡蛋/豆制品等蛋白来源。")

        # 脂肪/糖分析
        if n.fat_level >= 4:
            analysis.append("脂肪含量偏高，需要根据目标控制分量。")
        if n.sugar_level >= 4:
            analysis.append("含糖偏高，建议减少含糖饮料或甜品搭配。")

        # 加工度分析
        if n.processed_level <= 2:
            analysis.append("加工度较低，比炸鸡/薯条这类更适合作为日常主食。")
        elif n.processed_level >= 4:
            analysis.append("加工度偏高，建议这一类食物不要太频繁出现。")

        # 饱腹感分析
        if n.satiety_level >= 4:
            analysis.append("饱腹感较强，有助于控制加餐和零食。")

        return HealthReason(
            goal=goal_text,
            principles=principles,
            dish_analysis=analysis
        )

    def _build_portion_and_exercise_advice(self, dish: Dish, context: UserContext) -> PortionAndExerciseAdvice:
        """生成配量和运动建议"""
        goal = context.health_goal
        cal = dish.nutrition.calorie_level

        if goal == HealthGoal.CUT_FAT:
            if cal <= 2:
                portion = "这道菜热量相对不高，减脂期建议控制在 1 份左右，主食 0.5～1 碗，多配蔬菜增加饱腹感。"
                cardio = 25
            elif cal == 3:
                portion = "这道菜热量中等，建议吃 0.8～1 份，主食控制在半碗左右，避免再叠加高脂小吃或甜品。"
                cardio = 30
            else:  # 4-5
                portion = "这道菜热量偏高，建议控制在 0.5～0.8 份，主食减半，多配蔬菜或清汤，并在当天其他餐减少高热量食物。"
                cardio = 35

            strength = 12
            exercise = f"减脂期建议今天安排大约 {cardio} 分钟中等强度有氧（快走/慢跑/骑行），再做 {strength}～15 分钟力量训练（深蹲、俯卧撑、核心等），既帮助消耗热量，也保护肌肉。"

        elif goal == HealthGoal.MAINTAIN:
            if cal <= 2:
                portion = "这道菜热量偏低，可以适当多吃一点，比如 1.2～1.5 份，主食约 1 碗，避免长期吃得过少导致能量不足。"
            elif cal == 3:
                portion = "这道菜热量中等，吃 1 份配 1 碗主食即可，整体比较均衡。"
            else:
                portion = "这道菜热量偏高，建议控制在 0.8～1 份，主食适当减量，多配蔬菜，保证一日总能量不要明显超标。"

            cardio = 20 if cal <= 3 else 25
            strength = 12
            exercise = f"体重维持期，可以安排 {cardio} 分钟有氧活动（快走/慢跑等）+ {strength} 分钟简单力量训练，保持基础活动量即可。"

        else:  # GAIN
            if cal <= 2:
                portion = "这道菜热量偏低，增重期可以吃到 1.5～2 份，配正常主食量，有利于增加总摄入。"
            elif cal == 3:
                portion = "这道菜热量中等，可以吃 1～1.5 份，配足量主食，适合配合力量训练增重/增肌。"
            else:
                portion = "这道菜本身热量就较高，吃 1 份配正常主食即可，注意不要再叠太多垃圾零食和含糖饮料。"

            strength = 30
            cardio = 10
            exercise = f"增重/增肌期建议以力量训练为主：约 {strength} 分钟抗阻训练（如深蹲、硬拉、推举等），再配 {cardio}～15 分钟轻度有氧帮助恢复和维持心肺。"

        return PortionAndExerciseAdvice(
            portion_text=portion,
            cardio_minutes=cardio,
            strength_minutes=strength,
            exercise_text=exercise
        )

    def _normalize_1_to_5(self, x: float) -> float:
        """1~5 -> 0~100"""
        return clamp((x - 1.0) / 4.0 * 100.0, 0.0, 100.0)

    def _risk_level_to_penalty(self, risk_level: int) -> float:
        """越高越危险，惩罚越大"""
        return clamp((risk_level - 1.0) / 4.0 * 50.0, 0.0, 100.0)