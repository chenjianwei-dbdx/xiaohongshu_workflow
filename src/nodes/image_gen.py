"""节点4：图片生成 - 使用 MiniMax 文生图"""

import httpx
import base64
from pathlib import Path
from typing import Any

from .base import BaseNode, NodeResult


class ImageGenNode(BaseNode):
    """图片生成节点

    使用 MiniMax 文生图 API 生成小红书封面和配图
    """

    BASE_URL = "https://api.minimaxi.com/v1/images/generations"

    def __init__(self, minimax_api_key: str = "", output_dir: Path = None):
        super().__init__(name="image_generator")
        self.api_key = minimax_api_key
        self.output_dir = output_dir or Path("data/images")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.client = httpx.AsyncClient(timeout=120.0)

    async def execute(self, input_data: dict) -> NodeResult:
        """执行图片生成

        Args:
            input_data: {
                "title": "标题",
                "content": "正文",
                "image_prompts": ["封面描述", "配图1描述", "配图2描述"]
            }
        """
        title = input_data.get("title", "")
        prompts = input_data.get("image_prompts", [])

        if not prompts:
            return NodeResult.failure(error="No image prompts provided")

        try:
            images = []
            errors = []

            # 生成封面
            cover_prompt = prompts[0]
            result = await self._generate_image(cover_prompt)
            if result["success"]:
                images.append(result["path"])
            else:
                errors.append(f"封面生成失败: {result['error']}")

            # 生成配图（最多3张）
            content_images = []
            for i, prompt in enumerate(prompts[1:3], 1):
                result = await self._generate_image(prompt)
                if result["success"]:
                    content_images.append(result["path"])
                else:
                    errors.append(f"配图{i}生成失败: {result['error']}")

            if not images and errors:
                return NodeResult.failure(error="; ".join(errors))

            return NodeResult.success(
                data={
                    "cover": images[0] if images else "",
                    "content_images": content_images,
                    "all_prompts": prompts,
                    "errors": errors if errors else None
                }
            )

        except Exception as e:
            return NodeResult.failure(error=str(e))

    async def _generate_image(self, prompt: str) -> dict:
        """调用 MiniMax 文生图 API"""
        # 测试模式：返回模拟图片路径
        if not self.api_key or self.api_key == "test_key":
            return self._get_mock_image(prompt)

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        payload = {
            "model": "image-01",
            "prompt": prompt,
            "aspect_ratio": "3:4",
            "response_type": "url"
        }

        try:
            response = await self.client.post(
                self.BASE_URL,
                headers=headers,
                json=payload
            )

            response.raise_for_status()
            data = response.json()

            # 保存图片
            if data.get("data") and data["data"][0]:
                img_data = data["data"][0]
                if img_data.get("url"):
                    return {"success": True, "path": img_data["url"]}
                elif img_data.get("base64"):
                    return {"success": True, "path": self._save_base64_image(img_data["base64"], prompt)}

            return {"success": False, "error": "No image data returned"}

        except Exception as e:
            return {"success": False, "error": str(e)}

    def _save_base64_image(self, base64_data: str, prompt: str) -> str:
        """保存 Base64 图片到本地"""
        # 生成文件名
        idx = len(list(self.output_dir.glob("*.png"))) + 1
        filename = f"generated_{idx}.png"
        filepath = self.output_dir / filename

        # 解码并保存
        image_data = base64.b64decode(base64_data)
        with open(filepath, "wb") as f:
            f.write(image_data)

        return str(filepath)

    def _get_mock_image(self, prompt: str) -> dict:
        """返回模拟图片用于测试"""
        # 创建模拟图片文件
        idx = len(list(self.output_dir.glob("*.png"))) + 1
        filename = f"mock_{idx}.png"
        filepath = self.output_dir / filename

        # 创建一个简单的图片文件
        with open(filepath, "wb") as f:
            # 写入一个最小的 PNG 文件头 (1x1 像素红色图片)
            # 这是最小的有效 PNG 文件
            f.write(bytes([
                0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A,  # PNG signature
                0x00, 0x00, 0x00, 0x0D, 0x49, 0x48, 0x44, 0x52,  # IHDR chunk
                0x00, 0x00, 0x00, 0x01, 0x00, 0x00, 0x00, 0x01,
                0x08, 0x02, 0x00, 0x00, 0x00, 0x90, 0x77, 0x53,
                0xDE, 0x00, 0x00, 0x00, 0x0C, 0x49, 0x44, 0x41,
                0x54, 0x08, 0xD7, 0x63, 0xF8, 0xFF, 0xFF, 0x3F,
                0x00, 0x05, 0xFE, 0x02, 0xFE, 0xA3, 0x8E, 0xE6,
                0x00, 0x00, 0x00, 0x00, 0x49, 0x45, 0x4E, 0x44,
                0xAE, 0x42, 0x60, 0x82
            ]))

        return {"success": True, "path": str(filepath)}