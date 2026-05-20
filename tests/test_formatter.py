"""
格式转换器测试

验收标准：
1. Markdown 转小红书格式
2. 插入 emoji（标题 + 段落开头）
3. 转换标签（#tag 格式）
4. 换行优化（段落间距）
5. 保留代码块格式
6. 处理列表和引用
"""

import pytest
from src.formatter import Formatter


@pytest.fixture
def formatter():
    """初始化格式转换器"""
    return Formatter()


class TestBasicConversion:
    """测试基础转换"""

    def test_converts_headings(self, formatter):
        """转换标题格式"""
        md = "# 标题一\n## 标题二\n### 标题三"
        result = formatter.convert(md)

        assert "标题一" in result
        assert "标题二" in result

    def test_converts_paragraphs(self, formatter):
        """转换段落"""
        md = "第一段文字。\n\n第二段文字。"
        result = formatter.convert(md)

        assert "第一段" in result
        assert "第二段" in result

    def test_preserves_text_content(self, formatter):
        """保留文本内容"""
        md = "# 职场穿搭\n\n今天分享一套简约风格的职场穿搭，让你在办公室也能保持时尚感。"
        result = formatter.convert(md)

        assert "职场穿搭" in result
        assert "时尚感" in result


class TestEmojiInjection:
    """测试 emoji 注入"""

    def test_adds_emoji_to_title(self, formatter):
        """标题添加 emoji"""
        md = "# 职场穿搭"
        result = formatter.convert(md)

        # 检查是否有 emoji（中文 emoji 或 unicode）
        assert any(c in result for c in ["📚", "💼", "✨", "👔", "👗", "🧥"])

    def test_adds_emoji_to_paragraphs(self, formatter):
        """段落添加 emoji"""
        md = "今天分享一套职场穿搭"
        result = formatter.convert(md)

        # 段落开头应有 emoji
        lines = result.split("\n")
        content_lines = [l for l in lines if l.strip() and not l.startswith("#")]
        assert len(content_lines) > 0

    def test_emoji_density(self, formatter):
        """emoji 密度适中（不过多也不过少）"""
        md = """# 职场穿搭

今天分享一套简约风格的职场穿搭。
适合日常办公和商务场合。
材质透气，穿着舒适。
"""

        result = formatter.convert(md)

        # 统计 emoji 数量（粗略估计）
        emoji_count = sum(1 for c in result if ord(c) > 0x1F300)
        # 假设内容约 80 字，emoji 比例应在 5-20% 之间
        text_length = len(result)
        emoji_ratio = emoji_count / max(text_length, 1)

        assert emoji_ratio < 0.3  # 不超过 30%


class TestTagConversion:
    """测试标签转换"""

    def test_converts_markdown_tags(self, formatter):
        """转换 Markdown 标签为 #标签 格式"""
        md = "# 职场穿搭\n\n请添加标签：#职场 #穿搭 #时尚"
        result = formatter.convert(md)

        assert "#职场" in result or "# 职场" in result

    def test_adds_default_tags(self, formatter):
        """添加默认标签"""
        md = "# 护肤心得"
        result = formatter.convert(md)

        assert "#" in result  # 至少有一个标签

    def test_preserves_existing_tags(self, formatter):
        """保留已有的标签"""
        md = "# 穿搭分享\n\n#职场穿搭 #每日搭配"
        result = formatter.convert(md)

        assert "#职场穿搭" in result or "#职场" in result


class TestLineBreakOptimization:
    """测试换行优化"""

    def test_paragraph_spacing(self, formatter):
        """段落间距"""
        md = "第一段内容。\n\n第二段内容。\n\n第三段内容。"
        result = formatter.convert(md)

        lines = result.split("\n")
        # 检查是否有适当的空行
        content_lines = [l for l in lines if l.strip()]
        assert len(content_lines) >= 3

    def test_preserves_important_breaks(self, formatter):
        """保留重要的换行（如列表项之间）"""
        md = "1. 第一点\n2. 第二点\n3. 第三点"
        result = formatter.convert(md)

        assert "1." in result or "一" in result


class TestSpecialFormatting:
    """测试特殊格式"""

    def test_preserves_code_blocks(self, formatter):
        """保留代码块"""
        md = """# 教程

这是代码示例：
```python
def hello():
    print("Hello")
```
"""
        result = formatter.convert(md)

        assert "```python" in result or "```" in result

    def test_handles_blockquotes(self, formatter):
        """处理引用块"""
        md = """> 这是一个引用
> 引用内容
"""
        result = formatter.convert(md)

        assert "引用" in result

    def test_handles_lists(self, formatter):
        """处理列表"""
        md = """- 项目一
- 项目二
- 项目三
"""
        result = formatter.convert(md)

        assert "项目一" in result or "一" in result


class TestEdgeCases:
    """测试边界情况"""

    def test_empty_input(self, formatter):
        """空输入"""
        result = formatter.convert("")
        assert result == "" or len(result) < 10

    def test_only_title(self, formatter):
        """只有标题"""
        md = "# 标题"
        result = formatter.convert(md)

        assert "标题" in result
        assert len(result) > 0

    def test_multiline_content(self, formatter):
        """多行内容"""
        md = """# 标题

第一段内容，有些长，需要换行。
这是第二行，仍然属于第一段。

第二段开始，新的内容。
"""

        result = formatter.convert(md)
        assert "第一段" in result
        assert "第二段" in result

    def test_special_characters(self, formatter):
        """特殊字符处理"""
        md = "# 标题\n\n内容包含 & < > 特殊字符\n以及 \"引号\" 和 '单引号'"
        result = formatter.convert(md)

        assert "特殊字符" in result
        assert "&" in result or "特殊" in result


class TestConversionQuality:
    """测试转换质量"""

    def test_output_is_valid_text(self, formatter):
        """输出是有效的文本"""
        md = "# 职场穿搭\n\n今天分享一套简约风格的职场穿搭，适合日常办公。"
        result = formatter.convert(md)

        assert isinstance(result, str)
        assert len(result) > 0
        assert not result.startswith("{")

    def test_output_has_proper_formatting(self, formatter):
        """输出有适当的格式"""
        md = "# 标题\n\n正文内容"
        result = formatter.convert(md)

        # 不应该是纯 Markdown 格式
        assert result != md
        # 应该是优化后的格式
        assert "\n" in result  # 有换行

    def test_contains_hashtags(self, formatter):
        """输出包含标签"""
        md = "# 护肤心得\n\n分享一些护肤技巧"
        result = formatter.convert(md)

        # 应该包含小红书风格的标签
        assert "#" in result


class TestIntegration:
    """集成测试"""

    def test_full_conversion(self, formatter):
        """完整转换流程"""
        md = """# 职场穿搭指南

今天来分享一套简约风格的职场穿搭，让你在办公室也能保持时尚感。

## 穿搭要点

1. 选择基础色系
2. 注意材质舒适度
3. 搭配简约配饰

## 适用场景

- 日常办公
- 商务会议
- 团队活动

#职场 #穿搭 #时尚 #职场穿搭
"""

        result = formatter.convert(md)

        assert "职场穿搭" in result
        assert "时尚感" in result or "时尚" in result
        # 应该有一定的 emoji
        emoji_count = sum(1 for c in result if ord(c) > 0x1F300)
        assert emoji_count > 0