"""小红书工作流 - 图片生成器"""

import httpx
from pathlib import Path
from typing import Optional


class ImageGenerator:
    """图片生成器 - 调用 MiniMax 文生图 API"""

    BASE_URL = "https://api.minimaxi.com/v1/images/generations"

    def __init__(self, api_key: str, output_dir: Path):
        self.api_key = api_key
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.api_base = self.BASE_URL
        self.client = httpx.AsyncClient(timeout=120.0)

    def generate_prompt(self, markdown: str, style: str = None) -> str:
        """从文案生成图片描述"""
        lines = markdown.split("\n")
        title = ""
        keywords = []

        for line in lines:
            if line.startswith("# ") and not title:
                title = line[2:].strip()
            if any(k in line for k in ["要点", "技巧", "方法", "建议"]):
                keywords.append(line.strip())

        prompt = title or "小红书配图"
        if keywords:
            prompt += "，风格：" + "，".join(keywords[:2])

        if style:
            prompt += f"，{style}"

        prompt += "，高质量摄影风格，小红书封面"

        return prompt

    async def _call_api(self, prompt: str, **kwargs) -> dict:
        """调用 MiniMax 文生图 API"""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        payload = {
            "model": "image-01",
            "prompt": prompt,
            "num_images": kwargs.get("num_images", 1),
            "size": kwargs.get("size", "1024x1024"),
            "response_format": "url",
        }

        try:
            response = await self.client.post(
                self.BASE_URL,
                headers=headers,
                json=payload,
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            return {"error": str(e)}

    def _parse_response(self, response: dict) -> dict | None:
        """解析 API 响应"""
        if "error" in response:
            return None
        if "images" in response and len(response["images"]) > 0:
            return response["images"][0]
        return None

    def generate(self, prompt: str, content_id: str, **kwargs) -> str:
        """生成图片（同步）"""
        import asyncio
        try:
            return asyncio.run(self.generate_async(prompt, content_id, **kwargs))
        except Exception:
            return ""

    async def generate_async(self, prompt: str, content_id: str, **kwargs) -> str:
        """异步生成图片"""
        response = await self._call_api(prompt, **kwargs)
        image_info = self._parse_response(response)

        if image_info and "url" in image_info:
            try:
                img_response = await self.client.get(image_info["url"])
                img_response.raise_for_status()
                return self.save_image(content_id, img_response.content)
            except Exception:
                pass

        return self._fallback_image_path(content_id)

    def save_image(self, content_id: str, image_data: bytes) -> Path:
        """保存图片"""
        image_path = self.output_dir / f"{content_id}.jpg"
        with open(image_path, "wb") as f:
            f.write(image_data)
        return image_path

    def _fallback_image_path(self, content_id: str) -> str:
        """降级返回图片路径"""
        return str(self.output_dir / f"{content_id}.jpg")