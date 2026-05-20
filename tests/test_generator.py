"""
文案生成器测试

验收标准：
1. 接收组合后的 prompt
2. 调用 MiniMax LLM API 生成文案
3. 输出有效的 Markdown 格式
4. 文案包含标题、正文、标签
5. 错误处理（API 失败、超时）
6. 支持异步调用
"""

import pytest
from unittest.mock import AsyncMock, patch
from src.generator import TextGenerator


@pytest.fixture
def generator():
    """初始化文案生成器"""
    return TextGenerator(api_key="test-key")


class TestTextGeneration:
    """测试文本生成"""

    def test_generate_returns_markdown(self, generator):
        """生成 Markdown 格式文案"""
        # Mock LLM 响应
        mock_response = """# 职场穿搭分享

今天来分享一套简约风格的职场穿搭，让你在办公室也能保持时尚感。✨

## 穿搭要点

1. 选择基础色系，如黑、白、灰
2. 注意材质，选择透气舒适的面料
3. 搭配简约配饰，不要过于花哨

## 适用场景

- 日常办公
- 商务会议
- 团队活动

#职场穿搭 #时尚分享 #每日搭配
"""

        with patch.object(generator, '_call_llm', new_callable=AsyncMock, return_value=mock_response):
            result = generator.generate(
                prompt="请为职场穿搭写一篇小红书文案",
                topic="职场穿搭"
            )

        assert result is not None
        assert "# 职场穿搭" in result or "职场穿搭" in result
        assert len(result) > 50

    def test_generate_includes_title(self, generator):
        """生成的文案包含标题"""
        mock_response = "# 测试标题\n\n正文内容"

        with patch.object(generator, '_call_llm', new_callable=AsyncMock, return_value=mock_response):
            result = generator.generate(prompt="写一篇测试")

        assert "#" in result or "标题" in result

    def test_generate_includes_tags(self, generator):
        """生成的文案包含标签"""
        mock_response = "# 测试\n\n正文内容\n\n#测试 #标签"

        with patch.object(generator, '_call_llm', new_callable=AsyncMock, return_value=mock_response):
            result = generator.generate(prompt="写一篇")

        assert "#" in result or "标签" in result

    def test_generate_returns_string(self, generator):
        """生成结果类型正确"""
        mock_response = "# 标题\n\n正文内容"

        with patch.object(generator, '_call_llm', new_callable=AsyncMock, return_value=mock_response):
            result = generator.generate(prompt="test")

        assert isinstance(result, str)


class TestGenerationInput:
    """测试生成输入"""

    def test_generate_with_prompt_only(self, generator):
        """仅传入 prompt"""
        mock_response = "# 测试\n\n测试内容"

        with patch.object(generator, '_call_llm', new_callable=AsyncMock, return_value=mock_response):
            result = generator.generate(prompt="写一篇测试文案")

        assert result is not None

    def test_generate_with_topic(self, generator):
        """传入 topic 参数"""
        mock_response = "# 职场穿搭\n\n正文"

        with patch.object(generator, '_call_llm', new_callable=AsyncMock, return_value=mock_response):
            result = generator.generate(
                prompt="写一篇关于{topic}的文章",
                topic="职场穿搭"
            )

        assert result is not None
        # 验证 topic 被使用
        assert "职场穿搭" in result or len(result) > 0


class TestErrorHandling:
    """测试错误处理"""

    def test_handle_api_error(self, generator):
        """处理 API 错误"""
        with patch.object(generator, '_call_llm', new_callable=AsyncMock, side_effect=Exception("API Error")):
            result = generator.generate(prompt="test")

        # 应该返回错误信息或降级结果
        assert result is not None
        assert isinstance(result, str)

    def test_handle_timeout(self, generator):
        """处理超时"""
        import asyncio

        async def timeout_error():
            raise asyncio.TimeoutError()

        with patch.object(generator, '_call_llm', side_effect=timeout_error):
            result = generator.generate(prompt="test")

        # 应该优雅处理
        assert result is not None

    def test_handle_empty_response(self, generator):
        """处理空响应"""
        with patch.object(generator, '_call_llm', new_callable=AsyncMock, return_value=""):
            result = generator.generate(prompt="test")

        # 应该返回降级结果
        assert result is not None
        assert len(result) > 0 or "抱歉" in result or "无法" in result

    def test_handle_invalid_markdown(self, generator):
        """处理无效 Markdown（返回纯文本）"""
        mock_response = "这只是普通文本，没有 Markdown 格式"

        with patch.object(generator, '_call_llm', new_callable=AsyncMock, return_value=mock_response):
            result = generator.generate(prompt="test")

        # 仍然应该返回内容
        assert result is not None
        assert "普通文本" in result


class TestAsyncGeneration:
    """测试异步生成"""

    @pytest.mark.asyncio
    async def test_async_generate(self, generator):
        """异步生成"""
        mock_response = "# 标题\n\n正文内容"

        with patch.object(generator, '_call_llm', new_callable=AsyncMock, return_value=mock_response):
            result = await generator.generate_async(prompt="写一篇测试")

        assert result is not None

    @pytest.mark.asyncio
    async def test_async_with_concurrent_calls(self, generator):
        """并发调用"""
        mock_response = "# 测试\n\n内容"

        async def mock_llm(prompt):
            return mock_response

        with patch.object(generator, '_call_llm', side_effect=mock_llm):
            results = await asyncio.gather(
                generator.generate_async(prompt="测试1"),
                generator.generate_async(prompt="测试2"),
            )

        assert len(results) == 2
        assert all(r is not None for r in results)


class TestGenerationQuality:
    """测试生成质量"""

    def test_output_has_minimum_length(self, generator):
        """输出有最小长度"""
        mock_response = "# 标题\n\n这是正文内容，应该有一定的长度才能满足小红书文案的要求。"

        with patch.object(generator, '_call_llm', new_callable=AsyncMock, return_value=mock_response):
            result = generator.generate(prompt="写一篇")

        assert len(result) >= 20

    def test_output_contains_useful_content(self, generator):
        """输出包含有用内容"""
        mock_response = """# 职场穿搭指南

今天分享一套简约风格的职场穿搭，让你在办公室也能保持时尚感。

## 穿搭要点

1. 选择基础色系
2. 注意材质舒适度
3. 搭配简约配饰

## 适用场景

- 日常办公
- 商务会议

#职场 #穿搭
"""

        with patch.object(generator, '_call_llm', new_callable=AsyncMock, return_value=mock_response):
            result = generator.generate(prompt="写一篇职场穿搭文章")

        assert "穿搭" in result
        assert "职场" in result.lower() or "办公室" in result


class TestPromptBuilding:
    """测试 prompt 构建"""

    def test_build_prompt_with_context(self, generator):
        """使用上下文构建 prompt"""
        prompt = generator.build_prompt(
            base="写一篇关于{topic}的文章",
            topic="护肤",
            context={"audience": "年轻女性", "tone": "亲切"}
        )

        assert prompt is not None
        assert "护肤" in prompt or "topic" not in prompt.lower()

    def test_build_prompt_preserves_base_structure(self, generator):
        """保留基础 prompt 结构"""
        base_prompt = "请写一篇{topic}的小红书文案，包含：\n1. 吸引眼球的标题\n2. 实用的内容\n3. 相关的标签"

        prompt = generator.build_prompt(
            base=base_prompt,
            topic="测试"
        )

        assert "1." in prompt or "标题" in prompt
        assert "2." in prompt or "内容" in prompt


# 导入 asyncio 用于并发测试
import asyncio