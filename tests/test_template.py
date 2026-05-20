"""
模板管理器测试

验收标准：
1. 加载默认模板（default.json）
2. 按名称加载指定模板
3. 动态组合模板：替换 {topic}、{style} 等占位符
4. 模板不存在时回退到 default
5. 模板格式校验（必须有 prompt_template）
6. 支持风格参数注入
"""

import pytest
from src.template import TemplateManager


@pytest.fixture
def template_manager(tmp_path):
    """初始化模板管理器"""
    tm = TemplateManager(root=tmp_path)
    # 创建默认模板
    tm.save_template("default", {
        "name": "default",
        "prompt_template": "请为{topic}写一篇小红书文案，风格：{style}，要求：\n1. 吸引眼球\n2. 有 emoji\n3. 包含标签",
        "style_params": {
            "emoji_level": "medium",
            "tag_count": 5,
            "line_break": True,
        }
    })
    return tm


class TestTemplateLoad:
    """测试模板加载"""

    def test_load_default_template(self, template_manager):
        """加载默认模板"""
        template = template_manager.get_template()
        assert template is not None
        assert "prompt_template" in template
        assert "{topic}" in template["prompt_template"]

    def test_load_named_template(self, template_manager):
        """加载指定名称的模板"""
        template_manager.save_template("职场", {
            "name": "职场",
            "prompt_template": "写一篇职场相关的{topic}文章",
        })
        template = template_manager.get_template("职场")
        assert template is not None
        assert template["name"] == "职场"

    def test_load_nonexistent_returns_default(self, template_manager):
        """加载不存在的模板返回 default"""
        template = template_manager.get_template("不存在的模板")
        assert template is not None
        assert template["name"] == "default"

    def test_list_available_templates(self, template_manager):
        """列出所有可用模板"""
        template_manager.save_template("美妆", {"name": "美妆", "prompt_template": "..."})
        template_manager.save_template("美食", {"name": "美食", "prompt_template": "..."})

        templates = template_manager.list_templates()
        assert "default" in templates
        assert "美妆" in templates
        assert "美食" in templates


class TestTemplateComposition:
    """测试模板组合"""

    def test_compose_basic(self, template_manager):
        """基本模板组合"""
        result = template_manager.compose(
            topic="职场穿搭",
            style="正式"
        )
        assert result is not None
        assert "职场穿搭" in result
        assert "正式" in result
        assert "{topic}" not in result
        assert "{style}" not in result

    def test_compose_with_context(self, template_manager):
        """带上下文的模板组合"""
        result = template_manager.compose(
            topic="护肤心得",
            style="亲和",
            context="干皮用户"
        )
        assert result is not None
        assert "护肤心得" in result

    def test_compose_preserves_structure(self, template_manager):
        """组合后保留模板结构"""
        result = template_manager.compose(
            topic="测试",
            style="测试风格"
        )
        # 模板要求：1. 吸引眼球 2. 有 emoji 3. 包含标签
        assert "吸引眼球" in result
        assert "emoji" in result.lower()
        assert "标签" in result


class TestTemplateFormat:
    """测试模板格式"""

    def test_template_has_required_fields(self, template_manager):
        """模板必须有 prompt_template"""
        with pytest.raises(ValueError):
            template_manager.save_template("invalid", {"name": "invalid"})

    def test_template_style_params(self, template_manager):
        """模板包含 style_params"""
        template = template_manager.get_template()
        assert "style_params" in template
        assert "emoji_level" in template["style_params"]


class TestTemplateEdgeCases:
    """测试边界情况"""

    def test_compose_empty_topic(self, template_manager):
        """空 topic 时的行为"""
        result = template_manager.compose(topic="", style="默认")
        assert result is not None
        assert len(result) > 0

    def test_compose_special_characters(self, template_manager):
        """特殊字符处理"""
        result = template_manager.compose(
            topic="职场#穿搭&美妆",
            style="测试风格"
        )
        assert result is not None
        assert "职场#穿搭&美妆" in result

    def test_compose_multiline_topic(self, template_manager):
        """多行 topic 处理"""
        result = template_manager.compose(
            topic="第一行\n第二行\n第三行",
            style="默认"
        )
        assert result is not None


class TestTemplateStyleParams:
    """测试风格参数"""

    def test_apply_style_params(self, template_manager):
        """应用风格参数"""
        template_manager.save_template("高emoji", {
            "name": "高emoji",
            "prompt_template": "写一篇{topic}文章，需要大量使用 emoji",
            "style_params": {
                "emoji_level": "high",
                "tag_count": 10,
            }
        })

        template = template_manager.get_template("高emoji")
        assert template["style_params"]["emoji_level"] == "high"

    def test_get_composed_prompt_with_style(self, template_manager):
        """获取组合后的 prompt 包含风格参数"""
        prompt, params = template_manager.get_composed(
            topic="测试",
            style="默认"
        )
        assert prompt is not None
        assert params is not None
        assert "emoji_level" in params