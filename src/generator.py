"""小红书工作流 - 文案生成器"""

import httpx
from typing import Optional


class TextGenerator:
    """文案生成器 - 调用 MiniMax LLM 生成文案"""

    BASE_URL = "https://api.minimaxi.com/v1"
    MODEL = "MiniMax-M2"

    def __init__(self, api_key: str):
        self.api_key = api_key
        self.client = httpx.AsyncClient(timeout=60.0)

    async def _call_llm(self, prompt: str) -> str:
        """调用 LLM API"""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        payload = {
            "model": self.MODEL,
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.8,
        }

        try:
            response = await self.client.post(
                f"{self.BASE_URL}/chat/completions",
                headers=headers,
                json=payload,
            )
            response.raise_for_status()
            data = response.json()
            content = data["choices"][0]["message"]["content"]
            if not content or not content.strip():
                return self._fallback_response(prompt)
            return content
        except Exception as e:
            return self._fallback_response(prompt)

    def _fallback_response(self, prompt: str) -> str:
        """降级响应"""
        topic_match = prompt.split("{topic}")[0] if "{topic}" in prompt else prompt.split("关于")[-1][:10]
        return f"""# {topic_match}分享

抱歉，暂时无法生成内容。请稍后重试。

#小红书 #分享"""

    def generate(self, prompt: str, topic: str = None) -> str:
        """生成文案（同步）"""
        import asyncio
        try:
            result = asyncio.run(self._call_llm(prompt))
            if not result or not result.strip():
                return self._fallback_response(prompt)
            return result
        except Exception:
            return self._fallback_response(prompt)

    async def generate_async(self, prompt: str, topic: str = None) -> str:
        """异步生成文案"""
        try:
            return await self._call_llm(prompt)
        except Exception:
            return self._fallback_response(prompt)

    def build_prompt(self, base: str, **kwargs) -> str:
        """构建 prompt"""
        result = base
        for key, value in kwargs.items():
            result = result.replace(f"{{{key}}}", str(value))
        return result