"""
User Interaction Module

This module handles the chatbot-like interaction flow based on state machine
described in V1-功能-字段与评分模型设计-2-上下文获取与计算.md
"""

from src.interaction.state_machine import DialogueStateMachine, DialogueNode
from src.interaction.chatbot import ChatBot

__all__ = [
    'DialogueStateMachine',
    'DialogueNode', 
    'ChatBot'
]