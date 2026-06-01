"""节点4：图片生成 - 使用 MiniMax 文生图"""

import httpx
import base64
from pathlib import Path

from .base import BaseNode, NodeResult


class ImageGenNode(BaseNode):
    """图片生成节点

    使用 MiniMax 文生图 API 生成小红书封面和配图
    """

    BASE_URL = "https://api.minimaxi.com/v1/image_generation"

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
                "cover_theme": "封面主题关键词",
                "image_count": 数量
            }
        """
        title = input_data.get("title", "")
        content = input_data.get("content", "")
        cover_theme = input_data.get("cover_theme", "")
        image_count = max(1, min(int(input_data.get("image_count", 2) or 2), 3))
        image_prompts = input_data.get("image_prompts") or []

        if not title and not content:
            return NodeResult.failure(error="No title or content provided")

        try:
            images = []
            errors = []

            prompts = image_prompts[:image_count] if image_prompts else self._build_prompts(
                title,
                content,
                cover_theme,
                image_count,
            )

            # 生成封面
            cover_prompt = prompts[0]
            result = await self._generate_image(cover_prompt)
            if result["success"]:
                images.append(result["path"])
            else:
                errors.append(f"封面生成失败: {result['error']}")

            # 生成配图（最多2张）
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
                    "prompts_used": prompts,
                    "errors": errors if errors else None
                }
            )

        except Exception as e:
            return NodeResult.failure(error=str(e))

    def _build_prompts(self, title: str, content: str, cover_theme: str, count: int) -> list:
        """根据标题、内容和主题构建图片提示词"""
        # 固定前缀
        FIXED_PREFIX = "小红书爆款风格，高清摄影，暖色调，自然光线，现代简约风格，"

        theme_part = f"封面主题：{cover_theme}。" if cover_theme else ""
        dynamic_part = f"{theme_part}根据以下文案生成配图：标题「{title}」，内容摘要「{content[:100]}」"

        # 构建封面提示词
        cover_prompt = FIXED_PREFIX + dynamic_part

        prompts = [cover_prompt]

        # 构建配图提示词
        for i in range(1, count):
            prompt = FIXED_PREFIX + f"配图{i}：{content[100*i:100*i+100]}"
            prompts.append(prompt)

        return prompts

    async def _generate_image(self, prompt: str) -> dict:
        """调用 MiniMax 文生图 API，并下载到本地"""
        import os
        api_key = os.environ.get("MINIMAX_API_KEY") or self.api_key

        # 测试模式：返回模拟图片路径
        if api_key == "test_key":
            print("[ImageGen] API key not configured, using mock")
            return self._get_mock_image(prompt)
        if not api_key:
            return {"success": False, "error": "MINIMAX_API_KEY 未配置，无法生成图片"}

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

        payload = {
            "model": "image-01",
            "prompt": prompt,
            "aspect_ratio": "3:4",
            "response_format": "url"
        }

        print(f"[ImageGen] Calling API with prompt: {prompt[:50]}...")

        try:
            response = await self.client.post(
                self.BASE_URL,
                headers=headers,
                json=payload,
                timeout=120.0
            )

            print(f"[ImageGen] API response status: {response.status_code}")

            if response.status_code != 200:
                print(f"[ImageGen] API error: {response.text[:200]}")
                return {"success": False, "error": f"MiniMax 图片生成失败: HTTP {response.status_code}"}

            data = response.json()

            # 解析响应: {"id": "...", "data": {"image_urls": [...]}, "base_resp": {...}}
            image_urls = data.get("data", {}).get("image_urls", [])
            if image_urls and image_urls[0]:
                # 下载图片到本地
                local_path = await self._download_image(image_urls[0])
                print(f"[ImageGen] Image saved to: {local_path}")
                return {"success": True, "path": local_path}

            # API 返回空数据，使用 mock
            print("[ImageGen] No image URLs in response")
            return {"success": False, "error": "MiniMax 图片生成失败: 响应缺少 image_urls"}

        except Exception as e:
            return {"success": False, "error": f"MiniMax 图片生成异常: {e}"}

    async def _download_image(self, url: str) -> str:
        """下载图片到本地"""
        try:
            # 生成文件名
            idx = len(list(self.output_dir.glob("*.jpg"))) + 1
            filename = f"img_{idx}.jpg"
            filepath = self.output_dir / filename

            # 下载图片
            response = await self.client.get(url)
            response.raise_for_status()

            # 保存到本地
            with open(filepath, "wb") as f:
                f.write(response.content)

            return str(filepath)
        except Exception:
            # 下载失败，返回原始 URL
            return url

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
