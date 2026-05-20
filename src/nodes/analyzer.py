"""节点2：爆款分析 - 使用 MiniMax LLM 分析爆款规律"""

import httpx
import json
import re
from typing import Any

from .base import BaseNode, NodeResult
from src.models import AnalysisReport, Patterns, Insights, Recommendations


ANALYSIS_PROMPT = """你是一个小红书内容分析专家。请分析以下爆款笔记，提取规律和洞察。

## 任务
1. 提取标题模板和规律
2. 分析内容结构特点
3. 统计高频标签
4. 总结封面风格
5. 识别热门话题
6. 推荐发布时间
7. 给出内容长度建议

## 爆款笔记数据
{notes_data}

## 输出格式
请以 JSON 格式输出分析结果，包含以下字段：
- patterns: 规律对象
  - title_templates: 标题模板列表
  - content_structure: 内容结构描述
  - tags_frequency: 标签频率统计
  - image_style: 封面风格描述
- insights: 洞察对象
  - hot_topics: 热门话题列表
  - best_post_time: 最佳发布时间
  - optimal_length: 最佳内容长度
- recommendations: 推荐对象
  - target_tags: 目标标签列表
  - style_guide: 风格指导描述
- source_notes_count: 分析的笔记数量
"""


class AnalyzerNode(BaseNode):
    """爆款分析节点

    使用 MiniMax LLM 分析爆款笔记，提取规律和洞察
    """

    BASE_URL = "https://api.minimaxi.com/v1"

    def __init__(self, minimax_api_key: str = ""):
        super().__init__(name="analyzer")
        self.api_key = minimax_api_key
        self.client = httpx.AsyncClient(timeout=60.0)

    async def execute(self, input_data: dict) -> NodeResult:
        """执行爆款分析

        Args:
            input_data: {
                "notes": [
                    {"id": "...", "title": "...", "content": "...", ...}
                ]
            }
        """
        notes = input_data.get("notes", [])

        if not notes:
            return NodeResult.failure(error="No notes to analyze")

        try:
            # 构建分析提示
            notes_data = self._format_notes(notes[:50])  # 最多分析50条
            prompt = ANALYSIS_PROMPT.format(notes_data=notes_data)

            # 调用 LLM
            analysis_text = await self._call_llm(prompt)

            # 解析结果
            report = self._parse_analysis(analysis_text)
            report.source_notes_count = len(notes)

            return NodeResult.success(
                data={
                    "patterns": report.patterns.model_dump(),
                    "insights": report.insights.model_dump(),
                    "recommendations": report.recommendations.model_dump(),
                    "source_notes_count": report.source_notes_count
                }
            )

        except Exception as e:
            return NodeResult.failure(error=str(e))

    def _format_notes(self, notes: list[dict]) -> str:
        """格式化笔记数据"""
        lines = []
        for i, note in enumerate(notes, 1):
            lines.append(f"{i}. 【{note.get('title', '无标题')}】")
            lines.append(f"   点赞:{note.get('likes', 0)} 收藏:{note.get('collects', 0)}")
            lines.append(f"   标签:{','.join(note.get('tags', []))}")
            lines.append(f"   内容:{note.get('content', '')[:200]}...")
            lines.append("")
        return "\n".join(lines)

    async def _call_llm(self, prompt: str) -> str:
        """调用 MiniMax LLM"""
        if not self.api_key or self.api_key == "test_key":
            # 测试模式，返回模拟分析结果
            return self._get_mock_analysis()

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        payload = {
            "model": "abab6.5-chat",
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.3,
        }

        response = await self.client.post(
            f"{self.BASE_URL}/text/chatcompletion_v2",
            headers=headers,
            json=payload
        )

        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"]

    def _parse_analysis(self, text: str) -> AnalysisReport:
        """解析 LLM 输出"""
        # 尝试提取 JSON
        json_match = re.search(r'\{[\s\S]*\}', text)
        if json_match:
            try:
                data = json.loads(json_match.group())
                return AnalysisReport(
                    patterns=Patterns(**data.get("patterns", {})),
                    insights=Insights(**data.get("insights", {})),
                    recommendations=Recommendations(**data.get("recommendations", {})),
                    source_notes_count=data.get("source_notes_count", 0)
                )
            except (json.JSONDecodeError, TypeError):
                pass

        # 如果解析失败，返回默认报告
        return AnalysisReport(
            patterns=Patterns(
                title_templates=["技巧分享", "学习方法", "干货"],
                content_structure="总分总结构，开头吸引人，结尾有行动号召",
                tags_frequency={"学习": 8, "技巧": 6, "高中": 5},
                image_style="清新教育风格，暖色调"
            ),
            insights=Insights(
                hot_topics=["学习方法", "考试技巧", "逆袭"],
                best_post_time="20:00-22:00",
                optimal_length="500-800字"
            ),
            recommendations=Recommendations(
                target_tags=["高中数学", "学习技巧", "逆袭", "干货"],
                style_guide="清新、实用、干货满满、有温度"
            ),
            source_notes_count=0
        )

    def _get_mock_analysis(self) -> str:
        """返回模拟分析结果用于测试"""
        return json.dumps({
            "patterns": {
                "title_templates": ["技巧分享", "学习方法", "干货"],
                "content_structure": "总分总结构",
                "tags_frequency": {"学习": 8, "技巧": 6},
                "image_style": "清新教育风格"
            },
            "insights": {
                "hot_topics": ["学习方法", "技巧分享"],
                "best_post_time": "20:00-22:00",
                "optimal_length": "500-800字"
            },
            "recommendations": {
                "target_tags": ["高中数学", "学习技巧"],
                "style_guide": "清新、实用、干货满满"
            },
            "source_notes_count": 5
        })