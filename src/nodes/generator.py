"""节点1：文案生成 - 基于用户主题生成小红书文案"""

import httpx
import json
import re
from .base import BaseNode, NodeResult


GENERATION_PROMPT = """你是一个专业的小红书内容创作者。

## 任务
根据用户提供的创作需求，生成一篇新的小红书帖子文案。

## 要求
- 标题要有吸引力，能引发好奇或共鸣，15-30字以内
- 正文 500-800 字，结构清晰，语言生动，符合小红书风格
- 标签选择热门且相关的，5-8个
- 封面主题用2-4个关键词描述画面核心元素

## 输出格式
请以 JSON 格式输出，包含以下字段：
- title: 标题
- content: 正文内容
- tags: 标签列表
- cover_theme: 封面主题（2-4个关键词，描述画面核心元素）
- style: 风格类型
- image_count: 需要生成的图片数量（1-3张）

## 创作主题
{topic}
"""


class GeneratorNode(BaseNode):
    """文案生成节点

    基于用户主题，使用 MiniMax LLM 生成新的小红书帖子文案。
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
                "topic": "用户输入的创作主题",
                "style": "干货分享型"        # 可选
            }
        """
        topic = (
            input_data.get("topic")
            or input_data.get("query")
            or input_data.get("user_requirement")
            or ""
        )
        style = input_data.get("style", "干货分享型")

        if not topic:
            return NodeResult.failure(error="请输入创作主题")

        try:
            prompt = GENERATION_PROMPT.format(topic=f"【创作主题】：{topic}\n【内容风格】：{style}")

            # 调用 LLM
            content_text = await self._call_llm(prompt)

            # 解析结果
            result = self._parse_generation(content_text)
            result["topic"] = topic
            result["source_analysis"] = "基于用户主题生成"

            # 如果没有 cover_theme，根据内容生成一个
            if not result.get("cover_theme"):
                result["cover_theme"] = self._generate_cover_theme(result.get("title", ""), result.get("content", ""))

            return NodeResult.success(data=result)

        except Exception as e:
            return NodeResult.failure(error=str(e))

    def _generate_cover_theme(self, title: str, content: str) -> str:
        """在模型未返回 cover_theme 时，从标题和正文生成兜底封面主题。"""
        text = f"{title} {content}".strip()
        if not text:
            return "小红书封面、生活方式、清新自然"

        keywords = []
        for token in re.split(r"[\s，。！？、,.!?\n]+", text):
            token = token.strip("#：:「」《》“”\"'")
            if 2 <= len(token) <= 12 and token not in keywords:
                keywords.append(token)
            if len(keywords) >= 4:
                break

        return "、".join(keywords) if keywords else "小红书封面、生活方式、清新自然"

    async def _call_llm(self, prompt: str) -> str:
        """调用 MiniMax LLM"""
        import os
        api_key = os.environ.get("MINIMAX_API_KEY") or self.api_key

        if api_key == "test_key":
            print("[Generator] API key not configured, using mock")
            return self._get_mock_generation()
        if not api_key:
            raise RuntimeError("MINIMAX_API_KEY 未配置，无法生成文案")

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

        payload = {
            "model": "MiniMax-M2.7",
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.8,
        }

        print(f"[Generator] Calling MiniMax API with prompt length: {len(prompt)}")

        try:
            response = await self.client.post(
                f"{self.BASE_URL}/text/chatcompletion_v2",
                headers=headers,
                json=payload,
                timeout=60.0
            )
            print(f"[Generator] API response status: {response.status_code}")

            if response.status_code != 200:
                print(f"[Generator] API error: {response.text[:200]}")
                raise RuntimeError(f"MiniMax 文案生成失败: HTTP {response.status_code}")

            data = response.json()

            # 检查 API 返回错误
            base_resp = data.get("base_resp", {})
            if base_resp.get("status_code") and base_resp["status_code"] != 0:
                print(f"[Generator] API status_code error: {base_resp}")
                raise RuntimeError(f"MiniMax 文案生成失败: {base_resp}")

            choices = data.get("choices")
            if not choices or not choices[0]:
                print("[Generator] No choices in response")
                raise RuntimeError("MiniMax 文案生成失败: 响应缺少 choices")

            content = choices[0]["message"]["content"]
            print(f"[Generator] Received response length: {len(content)}")
            return content
        except Exception as e:
            print(f"[Generator] Exception: {e}")
            raise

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
            "cover_theme": "数学、笔记、阳光",
            "image_count": 2,
            "style": "干货分享型"
        }

    def _get_mock_generation(self) -> str:
        """返回模拟生成结果用于测试"""
        return json.dumps({
            "title": "高中数学从60到130分，我只用了这3步",
            "content": "很多人问我数学怎么提分，其实关键在于方法。今天分享三个我亲测有效的技巧...\n\n第一，整理错题本。不是抄题目，而是分析错因。第二，刷题要有针对性，别盲目刷。第三，考前复习要抓重点。这三个方法坚持一个月，提分30+不是问题！\n\n💡 记住：方法比努力更重要！",
            "tags": ["高中数学", "学习技巧", "逆袭", "干货", "提分"],
            "cover_theme": "逆袭、数学、窗边学习",
            "image_count": 2,
            "style": "干货分享型"
        })
