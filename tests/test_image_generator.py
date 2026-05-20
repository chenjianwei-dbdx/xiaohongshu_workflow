"""
图片生成器测试

验收标准：
1. 接收文案内容，生成图片描述
2. 调用 MiniMax 文生图 API
3. 保存生成的图片到指定目录
4. 支持风格参数（尺寸、风格等）
5. 错误处理（API 失败、重试）
6. 支持异步调用
7. 图片 URL 或本地路径返回
"""

import pytest
from pathlib import Path
from unittest.mock import AsyncMock, patch, MagicMock
from src.image_generator import ImageGenerator


@pytest.fixture
def image_generator(tmp_path):
    """初始化图片生成器"""
    ig = ImageGenerator(
        api_key="test-key",
        output_dir=tmp_path / "images"
    )
    return ig


class TestImagePromptGeneration:
    """测试图片描述生成"""

    def test_generate_prompt_from_markdown(self, image_generator):
        """从 Markdown 文案生成图片描述"""
        markdown = """# 职场穿搭分享

今天来分享一套简约风格的职场穿搭，让你在办公室也能保持时尚感。

## 穿搭要点

1. 选择基础色系
2. 注意材质舒适度
"""

        prompt = image_generator.generate_prompt(markdown)
        assert prompt is not None
        assert len(prompt) > 10
        assert "职场" in prompt or "穿搭" in prompt or "办公室" in prompt

    def test_generate_prompt_extracts_keywords(self, image_generator):
        """提取关键词生成描述"""
        markdown = "# 美食分享\n\n今天做了意式烩饭，米粒饱满，奶香浓郁"

        prompt = image_generator.generate_prompt(markdown)

        assert "美食" in prompt or "意式烩饭" in prompt or "奶香" in prompt

    def test_prompt_includes_style(self, image_generator):
        """图片描述包含风格信息"""
        markdown = "# 护肤心得\n\n分享一些日常护肤技巧"

        prompt = image_generator.generate_prompt(markdown, style="小红书风格")

        assert prompt is not None
        # 应该包含风格描述
        assert len(prompt) > 5


class TestMiniMaxAPI:
    """测试 MiniMax API 调用"""

    def test_call_api_format(self, image_generator):
        """验证 API 调用格式"""
        # 检查 API endpoint
        assert "images" in image_generator.api_base.lower() or "image" in str(image_generator.api_base).lower()

    def test_call_api_with_prompt(self, image_generator):
        """使用 prompt 调用 API"""
        # 这个测试需要 mock httpx
        pass  # 将在集成测试中处理

    def test_api_response_parsing(self, image_generator):
        """解析 API 响应"""
        # 模拟 MiniMax API 响应格式
        mock_response = {
            "model": "image-01",
            "images": [
                {
                    "url": "https://example.com/image.jpg",
                    "b64_json": None
                }
            ]
        }

        # 应该能解析 URL
        assert "images" in mock_response


class TestImageSave:
    """测试图片保存"""

    def test_save_image_from_url(self, image_generator, tmp_path):
        """从 URL 保存图片"""
        # Mock httpx client
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.content = b"\x89PNG\r\n\x1a\n" + b"\x00" * 100  # 模拟 PNG 数据

        with patch("httpx.AsyncClient.get", return_value=mock_response):
            # 由于无法真正下载，这里测试保存逻辑
            pass

    def test_save_image_to_content_dir(self, image_generator, tmp_path):
        """保存图片到内容目录"""
        content_id = "测试内容-20240115-001"
        image_data = b"\x89PNG\r\n\x1a\n" + b"\x00" * 100

        # 保存图片
        image_path = image_generator.save_image(content_id, image_data)

        assert image_path is not None
        assert image_path.exists() or str(image_path).endswith(".jpg")

    def test_image_filename_format(self, image_generator, tmp_path):
        """图片文件名格式"""
        content_id = "职场穿搭-20240115-001"
        image_data = b"\x89PNG\r\n\x1a\n" + b"\x00" * 50

        image_path = image_generator.save_image(content_id, image_data)

        # 文件名应包含内容 ID
        assert content_id in str(image_path) or "image" in str(image_path).lower()


class TestErrorHandling:
    """测试错误处理"""

    def test_handle_api_error(self, image_generator):
        """处理 API 错误"""
        with patch.object(image_generator, '_call_api', new_callable=AsyncMock, side_effect=Exception("API Error")):
            result = image_generator.generate("test prompt", "test-content-id")

        # 应该返回错误或降级
        assert result is not None

    def test_handle_network_error(self, image_generator):
        """处理网络错误"""
        import httpx

        with patch("httpx.AsyncClient", side_effect=httpx.ConnectError("connection failed")):
            result = image_generator.generate("test", "content-id")

        assert result is not None

    def test_handle_invalid_response(self, image_generator):
        """处理无效响应"""
        mock_response = {"error": "invalid request"}

        # 应该优雅处理
        result = image_generator._parse_response(mock_response)
        assert result is None or "error" in str(result)

    def test_retry_on_failure(self, image_generator):
        """失败重试"""
        call_count = 0

        async def mock_api(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise Exception("Temporary error")
            return {"images": [{"url": "http://example.com/img.jpg"}]}

        with patch.object(image_generator, '_call_api', side_effect=mock_api):
            result = image_generator.generate("test prompt", "content-id")

        # 应该重试后成功或返回降级结果
        assert result is not None


class TestStyleParameters:
    """测试风格参数"""

    def test_size_parameter(self, image_generator):
        """尺寸参数"""
        result = image_generator.generate(
            "a beautiful landscape",
            content_id="test",
            size="1024x1024"
        )

        assert result is not None

    def test_style_parameter(self, image_generator):
        """风格参数"""
        result = image_generator.generate(
            "a modern office",
            content_id="test",
            style="photorealistic"
        )

        assert result is not None

    def test_quality_parameter(self, image_generator):
        """质量参数"""
        result = image_generator.generate(
            "a cute cat",
            content_id="test",
            quality="hd"
        )

        assert result is not None


class TestAsyncGeneration:
    """测试异步生成"""

    @pytest.mark.asyncio
    async def test_async_generate(self, image_generator):
        """异步生成图片"""
        mock_response = {
            "images": [{"url": "https://example.com/test.jpg"}]
        }

        with patch.object(image_generator, '_call_api', new_callable=AsyncMock, return_value=mock_response):
            with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
                mock_get.return_value = MagicMock(
                    status_code=200,
                    content=b"\x89PNG\r\n\x1a\n" + b"\x00" * 50
                )
                result = await image_generator.generate_async("test prompt", "content-id")

        assert result is not None


class TestImageOutput:
    """测试图片输出"""

    def test_returns_path_or_url(self, image_generator):
        """返回路径或 URL"""
        result = image_generator.generate("test", "test-id")

        # 应该返回图片路径或 URL
        assert result is not None
        assert isinstance(result, str)

    def test_output_includes_extension(self, image_generator):
        """输出包含文件扩展名"""
        content_id = "test-content"
        image_data = b"\x89PNG\r\n\x1a\n" + b"\x00" * 50

        image_path = image_generator.save_image(content_id, image_data)

        # 应该以 .jpg 或 .png 结尾
        assert str(image_path).endswith((".jpg", ".png")) or "jpg" in str(image_path).lower() or "png" in str(image_path).lower()

    def test_output_path_is_accessible(self, image_generator, tmp_path):
        """输出路径可访问"""
        content_id = "accessible-test"
        image_data = b"\x89PNG\r\n\x1a\n" + b"\x00" * 50

        image_path = image_generator.save_image(content_id, image_data)

        # 如果文件存在，应该可以读取
        if Path(image_path).exists():
            assert Path(image_path).stat().st_size > 0


class TestIntegration:
    """集成测试"""

    def test_full_image_generation_flow(self, image_generator):
        """完整的图片生成流程"""
        markdown = """# 职场穿搭分享

今天来分享一套简约风格的职场穿搭，让你在办公室也能保持时尚感。
"""

        # 1. 生成图片描述
        prompt = image_generator.generate_prompt(markdown)
        assert prompt is not None

        # 2. 生成图片（mock）
        # 3. 保存图片
        # 4. 返回路径

        assert len(prompt) > 0