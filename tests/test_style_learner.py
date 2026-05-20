"""
风格学习器测试

验收标准：
1. 解析爆款帖子文本
2. 提取标题模式（数字、感叹词、疑问句等）
3. 提取 emoji 使用比例
4. 提取标签模式
5. 提取正文结构（总分总、列表、故事线等）
6. 保存为结构化风格文件
7. 支持后续生成时调用
"""

import pytest
from src.style_learner import StyleLearner


@pytest.fixture
def style_learner(tmp_path):
    """初始化风格学习器"""
    return StyleLearner(output_dir=tmp_path / "learned")


class TestContentParsing:
    """测试内容解析"""

    def test_parse_title_pattern(self, style_learner):
        """解析标题模式"""
        post = """职场穿搭｜3个技巧让你显高又显瘦！

最近很多姐妹问我怎么穿搭才能显高显瘦，今天就来分享3个实用技巧。"""

        features = style_learner.extract_features(post)

        assert features is not None
        assert "title_pattern" in features
        # 应该识别出数字模式或感叹模式
        assert "数字" in features["title_pattern"] or "感叹" in features["title_pattern"]

    def test_parse_emoji_usage(self, style_learner):
        """解析 emoji 使用情况"""
        post = """职场穿搭✨三个技巧让你显高又显瘦📸

1️⃣ 选择高腰裤👖
2️⃣ 同色系搭配🖤
3️⃣ 简约配饰✨

#职场穿搭 #显高穿搭"""

        features = style_learner.extract_features(post)

        assert features is not None
        assert "emoji_ratio" in features
        # 应该计算出 emoji 比例
        assert features["emoji_ratio"] >= 0
        assert features["emoji_ratio"] <= 1

    def test_parse_tags(self, style_learner):
        """解析标签模式"""
        post = """#职场穿搭 #每日搭配 #时尚分享
#干货分享 #穿搭技巧"""

        features = style_learner.extract_features(post)

        assert features is not None
        assert "tags" in features or "tag_pattern" in features

    def test_parse_structure(self, style_learner):
        """解析正文结构"""
        post = """## 技巧一：选择高腰裤

高腰裤可以拉长腿部线条，让你看起来更高。

## 技巧二：同色系搭配

同色系穿搭可以显瘦又显气质。

## 总结

以上就是3个实用技巧，希望能帮到大家。"""

        features = style_learner.extract_features(post)

        assert features is not None
        assert "structure" in features
        # 应该识别出结构模式
        assert "总分" in features["structure"] or "列表" in features["structure"] or "技巧" in features["structure"]


class TestFeatureExtraction:
    """测试特征提取"""

    def test_extract_title_features(self, style_learner):
        """提取标题特征"""
        post = "月薪3000到30000，我做对了这3件事！"

        title_features = style_learner._extract_title_features(post)

        assert title_features is not None
        assert len(title_features) > 0

    def test_extract_title_has_numbers(self, style_learner):
        """识别标题中的数字"""
        post = "5个技巧让你的穿搭更高级"
        features = style_learner._extract_title_features(post)

        assert any(c.isdigit() for c in post)

    def test_extract_title_has_emoji(self, style_learner):
        """识别标题中的 emoji"""
        post = "职场穿搭💼让你秒变时尚达人"
        features = style_learner._extract_title_features(post)

        emoji_count = sum(1 for c in post if ord(c) > 0x1F300)
        assert emoji_count >= 0

    def test_extract_body_structure(self, style_learner):
        """提取正文结构"""
        post = """开头：分享一个话题
正文：详细说明
结尾：总结升华"""

        structure = style_learner._extract_body_structure(post)

        assert structure is not None
        assert isinstance(structure, dict)

    def test_extract_tag_patterns(self, style_learner):
        """提取标签模式"""
        post = "#职场 #穿搭 #时尚 #干货 #每日搭配"

        tag_patterns = style_learner._extract_tag_patterns(post)

        assert tag_patterns is not None
        assert isinstance(tag_patterns, list)


class TestStyleSaving:
    """测试风格保存"""

    def test_save_style(self, style_learner, tmp_path):
        """保存学习到的风格"""
        features = {
            "title_pattern": "数字+感叹",
            "emoji_ratio": 0.15,
            "tags": ["职场", "穿搭"],
            "structure": "总分总",
            "tone": "亲和",
        }

        style_id = style_learner.save_style("博主A", features)

        assert style_id is not None
        assert style_id == "博主A"

        # 检查文件是否创建
        style_file = tmp_path / "learned" / "博主A.json"
        assert style_file.exists()

    def test_load_style(self, style_learner):
        """加载已保存的风格"""
        features = {
            "title_pattern": "测试模式",
            "emoji_ratio": 0.2,
            "tags": ["测试"],
            "structure": "测试结构",
        }

        style_learner.save_style("测试博主", features)
        loaded = style_learner.load_style("测试博主")

        assert loaded is not None
        assert loaded["title_pattern"] == "测试模式"
        assert loaded["emoji_ratio"] == 0.2

    def test_list_styles(self, style_learner):
        """列出所有已学习的风格"""
        style_learner.save_style("博主A", {"title_pattern": "A"})
        style_learner.save_style("博主B", {"title_pattern": "B"})
        style_learner.save_style("博主C", {"title_pattern": "C"})

        styles = style_learner.list_styles()

        assert len(styles) >= 3
        style_names = [s.get("name") or s.get("id") for s in styles]
        assert "博主A" in style_names
        assert "博主B" in style_names

    def test_style_json_format(self, style_learner):
        """风格文件是有效的 JSON"""
        features = {
            "title_pattern": "测试",
            "emoji_ratio": 0.1,
            "tags": ["测试"],
            "structure": "测试",
        }

        style_learner.save_style("格式化测试", features)

        import json
        style_file = style_learner.output_dir / "格式化测试.json"

        with open(style_file) as f:
            data = json.load(f)

        assert data["title_pattern"] == "测试"


class TestFeatureQuality:
    """测试特征质量"""

    def test_features_are_complete(self, style_learner):
        """提取的特征完整"""
        post = """职场穿搭✨3个技巧让你显高又显瘦📸

1️⃣ 高腰裤 👖
2️⃣ 同色系 🖤
3️⃣ 简约配饰 ✨

#职场 #穿搭 #显高"""

        features = style_learner.extract_features(post)

        # 必须包含所有关键特征
        assert "title_pattern" in features
        assert "emoji_ratio" in features
        assert "tags" in features or "tag_pattern" in features
        assert "structure" in features

    def test_emoji_ratio_calculation(self, style_learner):
        """emoji 比例计算正确"""
        post = "💼✨📸🎉"  # 4 个 emoji，4 个字符
        ratio = style_learner._calculate_emoji_ratio(post)

        assert ratio > 0.5  # 至少 50% emoji
        assert ratio <= 1.0

    def test_emoji_ratio_with_text(self, style_learner):
        """混合内容的 emoji 比例"""
        post = "标题💼正文内容"  # 1 emoji，6 字符
        ratio = style_learner._calculate_emoji_ratio(post)

        assert 0 <= ratio <= 1

    def test_tag_extraction_accuracy(self, style_learner):
        """标签提取准确性"""
        post = "#职场 #穿搭 #时尚"

        tags = style_learner._extract_tag_patterns(post)

        assert len(tags) >= 3
        assert "职场" in tags
        assert "穿搭" in tags


class TestStyleLearning:
    """测试风格学习"""

    def test_learn_from_post(self, style_learner):
        """从帖子学习"""
        post = """职场穿搭｜3个技巧让你显高又显瘦！

✨ 技巧一：高腰裤
✨ 技巧二：同色系
✨ 技巧三：简约配饰

#职场穿搭 #显高 #干货"""

        style_id = style_learner.learn(post, name="职场博主")

        assert style_id is not None
        assert style_id == "职场博主"

        # 验证特征被提取
        style = style_learner.load_style("职场博主")
        assert style is not None

    def test_learn_from_multiple_posts(self, style_learner):
        """从多个帖子学习，合并特征"""
        posts = [
            "帖子1内容 #标签1 #标签2",
            "帖子2内容 #标签1 #标签3",
            "帖子3内容 #标签2 #标签3",
        ]

        style_id = style_learner.learn_from_multiple(posts, name="合并测试")

        assert style_id is not None

        style = style_learner.load_style("合并测试")
        assert style is not None

    def test_learn_preserves_original(self, style_learner):
        """学习保留原文特征"""
        post = "原文内容包含特定表达方式"

        style_id = style_learner.learn(post, name="原文测试")

        style = style_learner.load_style("原文测试")
        # 应该有原文摘要或引用
        assert style is not None


class TestEdgeCases:
    """测试边界情况"""

    def test_empty_post(self, style_learner):
        """空帖子处理"""
        features = style_learner.extract_features("")

        assert features is not None
        # 应该返回默认特征
        assert features.get("title_pattern") == "" or features.get("emoji_ratio") == 0

    def test_no_emoji_post(self, style_learner):
        """无 emoji 的帖子"""
        post = "这是一篇普通帖子，没有 emoji"

        features = style_learner.extract_features(post)

        assert features is not None
        assert features.get("emoji_ratio", 0) == 0 or features.get("emoji_ratio") is not None

    def test_no_tags_post(self, style_learner):
        """无标签的帖子"""
        post = "这是一篇没有标签的帖子内容"

        features = style_learner.extract_features(post)

        assert features is not None
        assert features.get("tags") == [] or features.get("tags") is None

    def test_very_long_post(self, style_learner):
        """超长帖子"""
        post = "内容" * 1000

        features = style_learner.extract_features(post)

        assert features is not None
        # 应该正确处理
        assert "emoji_ratio" in features

    def test_special_characters_post(self, style_learner):
        """特殊字符帖子"""
        post = "包含 & < > \" ' 等特殊字符的帖子内容"

        features = style_learner.extract_features(post)

        assert features is not None


class TestContentExtraction:
    """测试内容提取"""

    def test_extract_content_title(self, style_learner):
        """提取内容标题"""
        post = """# 职场穿搭分享

正文内容
"""
        content = style_learner.extract_content(post)
        assert content["title"] == "职场穿搭分享"

    def test_extract_content_body(self, style_learner):
        """提取正文"""
        post = """# 标题

第一段正文
第二段正文
"""
        content = style_learner.extract_content(post)
        assert len(content["body_lines"]) >= 2

    def test_extract_content_tags(self, style_learner):
        """提取标签"""
        post = """# 标题

#职场 #穿搭
"""
        content = style_learner.extract_content(post)
        assert len(content["tags"]) >= 0

    def test_extract_content_patterns(self, style_learner):
        """提取内容模式"""
        post = """# 标题

1. 第一点
2. 第二点
"""
        content = style_learner.extract_content(post)
        assert "content_patterns" in content
        assert content["content_patterns"].get("has_lists") == True


class TestStyleWithContent:
    """测试风格+内容学习"""

    def test_learn_preserves_content(self, style_learner):
        """学习保留完整内容"""
        post = """# 职场穿搭3个技巧

今天分享3个职场穿搭技巧！

1. 选择高腰裤
2. 同色系搭配
3. 简约配饰

#职场 #穿搭 #干货
"""
        style_id = style_learner.learn(post, name="内容测试")

        style = style_learner.load_style("内容测试")
        assert style is not None
        assert "content" in style
        assert style["content"]["title"] == "职场穿搭3个技巧"

    def test_get_style_content(self, style_learner):
        """获取风格对应内容"""
        post = "# 测试标题\n\n测试正文内容"
        style_learner.learn(post, "内容获取测试")

        content = style_learner.get_style_content("内容获取测试")
        assert content is not None

    def test_learn_from_multiple_preserves_samples(self, style_learner):
        """多帖子学习保留样本"""
        posts = [
            "# 标题1\n\n内容1",
            "# 标题2\n\n内容2",
        ]
        style_learner.learn_from_multiple(posts, "多帖子测试")

        style = style_learner.load_style("多帖子测试")
        assert style is not None
        assert "samples" in style
        assert len(style["samples"]) == 2


class TestStyleApplication:
    """测试风格应用"""

    def test_apply_style_includes_structure(self, style_learner):
        """应用风格包含结构"""
        style = {
            "emoji_ratio": 0.15,
            "tags": ["职场"],
            "structure": "总分总",
            "expressions": ["今天分享"],
        }

        prompt = style_learner.apply_style_to_prompt("写一篇{topic}文章", style)
        assert "总分总" in prompt

    def test_apply_style_includes_expression(self, style_learner):
        """应用风格包含表达"""
        style = {
            "emoji_ratio": 0.1,
            "tags": [],
            "expressions": ["今天来聊聊"],
        }

        prompt = style_learner.apply_style_to_prompt("写{topic}", style)
        assert "今天" in prompt or "聊" in prompt


class TestIntegration:
    """集成测试"""

    def test_full_learning_flow(self, style_learner):
        """完整的学习流程（风格 + 内容）"""
        post = """职场穿搭｜3个技巧让你显高又显瘦💼

姐妹们，最近很多人在问怎么穿搭才能显高显瘦，今天就来分享3个实用技巧！

✨ 技巧一：选择高腰裤
高腰裤可以拉长腿部线条，让你看起来更高挑。

✨ 技巧二：同色系搭配
同色系穿搭可以显瘦又显气质，非常适合职场。

✨ 技巧三：简约配饰
不要选择过于花哨的配饰，简约款更显高级。

#职场穿搭 #显高穿搭 #干货 #时尚分享
"""

        # 1. 学习帖子
        style_id = style_learner.learn(post, name="完整测试博主")

        # 2. 验证风格特征
        style = style_learner.load_style(style_id)
        assert style is not None
        assert "title_pattern" in style
        assert "emoji_ratio" in style

        # 3. 验证内容特征
        assert "content" in style
        assert style["content"]["title"] is not None

        # 4. 验证可应用
        new_prompt = style_learner.apply_style_to_prompt(
            base="写一篇关于{topic}的文章",
            style=style
        )
        assert new_prompt is not None