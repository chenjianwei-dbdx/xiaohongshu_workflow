"""节点3：文案生成 - 基于分析报告生成新文案"""

import httpx
import json
import re
from typing import Any

from .base import BaseNode, NodeResult


GENERATION_PROMPT = """你是一个小红书内容创作者。请根据以下分析报告，生成一篇新的小红书帖子文案。

## 爆款规律分析
{analysis}

## 任务
1. 生成一个吸引人的标题
2. 写一篇符合爆款规律的正文
3. 选择合适的标签
4. 给出图片生成提示词

## 要求
- 标题要有吸引力，能引发好奇或共鸣
- 正文结构清晰，语言生动
- 标签选择热门且相关
- 图片提示词要描述清晰，风格统一

## 输出格式
请以 JSON 格式输出，包含以下字段：
- title: 标题
- content: 正文内容
- tags: 标签列表
- image_prompts: 图片生成提示词列表
- style: 风格类型
"""


class GeneratorNode(BaseNode):
    """文案生成节点

    基于爆款分析报告，使用 MiniMax LLM 生成新的小红书帖子文案
    """

    BASE_URL = "https://api.minimaxi.com/v1"

    def __init__(self, minimax_api_key: str = ""):
        super().__init__(name="generator")
        self.api_key = minimax_api_key
        self.client = httpx.AsyncClient(timeout=60.0)

    async def execute(self, input_data: dict) -> NodeResult:
        """执行文案生成

        Args:
            input_data: {
                "patterns": {...},
                "recommendations": {...},
                "style": "干货分享型"  # 可选
            }
        """
        patterns = input_data.get("patterns", {})
        recommendations = input_data.get("recommendations", {})
        style = input_data.get("style", "干货分享型")

        try:
            # 构建分析内容
            analysis = self._format_analysis(patterns, recommendations, style)
            prompt = GENERATION_PROMPT.format(analysis=analysis)

            # 调用 LLM
            content_text = await self._call_llm(prompt)

            # 解析结果
            result = self._parse_generation(content_text)
            result["source_analysis"] = "基于爆款规律分析生成"

            return NodeResult.success(data=result)

        except Exception as e:
            return NodeResult.failure(error=str(e))

    def _format_analysis(self, patterns: dict, recommendations: dict, style: str) -> str:
        """格式化分析内容"""
        return f"""爆款规律：
- 标题模板：{', '.join(patterns.get('title_templates', []))}
- 内容结构：{patterns.get('content_structure', '')}
- 标签频率：{patterns.get('tags_frequency', {})}
- 封面风格：{patterns.get('image_style', '')}

推荐策略：
- 目标标签：{', '.join(recommendations.get('target_tags', []))}
- 风格指导：{recommendations.get('style_guide', '')}

内容风格：{style}
"""

    async def _call_llm(self, prompt: str) -> str:
        """调用 MiniMax LLM"""
        if not self.api_key or self.api_key == "test_key":
            # 测试模式，返回模拟生成结果
            return self._get_mock_generation()

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        payload = {
            "model": "abab6.5-chat",
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.8,
        }

        response = await self.client.post(
            f"{self.BASE_URL}/text/chatcompletion_v2",
            headers=headers,
            json=payload
        )

        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"]

    def _parse_generation(self, text: str) -> dict:
        """解析 LLM 输出"""
        # 尝试提取 JSON
        json_match = re.search(r'\{[\s\S]*\}', text)
        if json_match:
            try:
                return json.loads(json_match.group())
            except json.JSONDecodeError:
                pass

        # 如果解析失败，返回默认结果
        return {
            "title": "高中数学学习技巧分享",
            "content": "今天分享三个提高数学成绩的学习方法...",
            "tags": ["高中数学", "学习技巧", "干货"],
            "image_prompts": ["清新教育风格，数学公式在书本上"],
            "style": "干货分享型"
        }

    def _get_mock_generation(self) -> str:
        """返回模拟生成结果用于测试"""
        return json.dumps({
            "title": "高中数学从60到130分，我只用了这3步",
            "content": "很多人问我数学怎么提分，其实关键在于方法。今天分享三个我亲测有效的技巧...",
            "tags": ["高中数学", "学习技巧", "逆袭", "干货"],
            "image_prompts": [
                "清新教育风格，数学公式浮现在书本上，阳光色调",
                "学生认真学习的场景，暖色调，激励感"
            ],
            "style": "干货分享型"
        })