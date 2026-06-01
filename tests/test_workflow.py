"""工作流测试"""

import pytest
from pathlib import Path
from unittest.mock import patch, AsyncMock, MagicMock
from src.workflow import Workflow


@pytest.fixture
def workflow(tmp_path):
    """初始化工作流"""
    return Workflow(
        root=tmp_path,
        api_key="test-key",
    )


class TestWorkflowInit:
    """测试工作流初始化"""

    def test_init_creates_components(self, workflow):
        """初始化创建所有组件"""
        assert workflow.storage is not None
        assert workflow.template is not None
        assert workflow.formatter is not None
        assert workflow.style_learner is not None
        assert workflow.text_generator is not None
        assert workflow.image_generator is not None

    def test_init_creates_directories(self, workflow, tmp_path):
        """初始化创建目录结构"""
        assert (tmp_path / "content").exists()
        assert (tmp_path / "templates").exists()
        assert (tmp_path / "learned").exists()


class TestGenerate:
    """测试生成流程"""

    def test_generate_returns_structure(self, workflow):
        """生成返回正确的结构"""
        mock_markdown = "# 职场穿搭\n\n正文内容"

        with patch.object(workflow.text_generator, 'generate', return_value=mock_markdown):
            with patch.object(workflow.image_generator, 'generate', return_value=str(workflow.root / "test.jpg")):
                result = workflow.generate(topic="职场穿搭", with_image=False)

        assert "id" in result
        assert "markdown" in result
        assert "redbook_format" in result

    def test_generate_saves_content(self, workflow):
        """生成保存内容"""
        mock_markdown = "# 测试标题\n\n测试内容"

        with patch.object(workflow.text_generator, 'generate', return_value=mock_markdown):
            result = workflow.generate(topic="测试", with_image=False)

        assert result["id"] is not None

        content = workflow.get_content(result["id"])
        assert content is not None
        assert content["markdown"] == mock_markdown

    def test_generate_with_style(self, workflow):
        """使用风格生成"""
        workflow.style_learner.save_style("博主A", {
            "emoji_ratio": 0.15,
            "tags": ["职场"],
            "structure": "总分总",
        })

        mock_markdown = "# 职场穿搭\n\n内容"

        with patch.object(workflow.text_generator, 'generate', return_value=mock_markdown):
            result = workflow.generate(topic="穿搭", style="博主A", with_image=False)

        assert result is not None

    def test_generate_with_image(self, workflow):
        """生成包含图片"""
        mock_markdown = "# 标题\n\n内容"

        with patch.object(workflow.text_generator, 'generate', return_value=mock_markdown):
            with patch.object(workflow.image_generator, 'generate', return_value="test.jpg"):
                result = workflow.generate(topic="测试", with_image=True)

        assert "image_path" in result


class TestLearnPost:
    """测试学习帖子"""

    def test_learn_post_returns_style(self, workflow):
        """学习帖子返回风格信息"""
        post = """# 职场穿搭3个技巧

今天分享3个职场穿搭技巧！

1. 选择高腰裤
2. 同色系搭配
3. 简约配饰

#职场 #穿搭 #干货
"""
        result = workflow.learn_post(post, "测试博主")

        assert result["style_id"] == "测试博主"
        assert result["title_pattern"] is not None
        assert result["has_content"] == True

    def test_learn_post_creates_style_file(self, workflow):
        """学习帖子创建风格文件"""
        post = "# 测试\n\n内容"
        workflow.learn_post(post, "文件测试")

        style = workflow.style_learner.load_style("文件测试")
        assert style is not None
        assert "emoji_ratio" in style

    def test_learn_posts(self, workflow):
        """学习多个帖子"""
        posts = [
            "# 标题1\n\n内容1\n\n#标签1",
            "# 标题2\n\n内容2\n\n#标签2",
        ]
        result = workflow.learn_posts(posts, "多帖子测试")

        assert result["style_id"] == "多帖子测试"
        assert result["source_count"] == 2


class TestQuery:
    """测试查询功能"""

    def test_list_styles(self, workflow):
        """列出所有风格"""
        workflow.style_learner.save_style("风格A", {"emoji_ratio": 0.1})
        workflow.style_learner.save_style("风格B", {"emoji_ratio": 0.2})

        styles = workflow.list_styles()
        assert len(styles) >= 2

    def test_get_manifest(self, workflow):
        """获取 manifest"""
        workflow.storage.save_content({
            "title": "测试",
            "markdown": "# 测试",
            "tags": [],
            "prompt": "",
        })

        manifest = workflow.get_manifest()
        assert "items" in manifest
        assert len(manifest["items"]) >= 1

    def test_search_content(self, workflow):
        """搜索内容"""
        workflow.storage.save_content({
            "title": "职场穿搭",
            "markdown": "# 职场穿搭",
            "tags": ["职场"],
            "prompt": "",
        })

        results = workflow.search(keyword="职场")
        assert len(results) >= 1


class TestAsyncGenerate:
    """测试异步生成"""

    @pytest.mark.asyncio
    async def test_generate_async(self, workflow):
        """异步生成"""
        mock_markdown = "# 标题\n\n内容"

        with patch.object(workflow.text_generator, 'generate_async', new_callable=AsyncMock, return_value=mock_markdown):
            with patch.object(workflow.image_generator, 'generate_async', new_callable=AsyncMock, return_value="test.jpg"):
                result = await workflow.generate_async(topic="测试", with_image=True)

        assert result is not None
        assert "id" in result
        assert "markdown" in result


class TestContextPrompt:
    """测试上下文 prompt 构建"""

    def test_build_context_with_style(self, workflow):
        """构建带风格的上下文"""
        workflow.style_learner.save_style("风格测试", {
            "title_pattern": "数字+感叹",
            "emoji_ratio": 0.15,
            "tags": ["职场", "穿搭"],
            "structure": "总分总",
            "expressions": ["今天分享"],
            "content": {
                "body_lines": ["第一段内容", "第二段内容"],
            }
        })

        style_data = workflow.style_learner.load_style("风格测试")
        prompt = workflow._build_context_prompt("穿搭", "风格测试", style_data)

        assert "穿搭" in prompt
        assert "数字" in prompt or "感叹" in prompt

    def test_build_context_with_content_sample(self, workflow):
        """构建带内容样本的上下文"""
        workflow.style_learner.save_style("内容样本测试", {
            "content": {
                "body_lines": ["示例内容第一行", "示例内容第二行"],
            }
        })

        style_data = workflow.style_learner.load_style("内容样本测试")
        prompt = workflow._build_context_prompt("测试", "内容样本测试", style_data)

        assert "示例内容" in prompt

    def test_build_context_with_user_context(self, workflow):
        """构建带用户上下文的 prompt"""
        result = workflow.generate(
            topic="穿搭",
            style="default",
            with_image=False,
            user_context="需要适合30岁职场女性"
        )

        assert result is not None
        assert result["id"] is not None

        content = workflow.get_content(result["id"])
        assert content is not None
        assert "用户补充需求" in content.get("prompt", "")

    def test_build_context_combines_style_and_user(self, workflow):
        """组合风格和用户上下文"""
        workflow.style_learner.save_style("组合测试", {
            "emoji_ratio": 0.2,
            "tags": ["职场"],
            "structure": "总分总",
        })

        result = workflow.generate(
            topic="职场穿搭",
            style="组合测试",
            with_image=False,
            user_context="需要正式一点的风格"
        )

        assert result["style_applied"] == "组合测试"
        content = workflow.get_content(result["id"])
        assert "组合测试" in content.get("prompt", "") or "总分总" in content.get("prompt", "")


class TestIntegration:
    """集成测试"""

    def test_full_workflow(self, workflow):
        """完整工作流"""
        post = """# 职场穿搭3个技巧

今天分享3个职场穿搭技巧！

1. 选择高腰裤
2. 同色系搭配
3. 简约配饰

#职场 #穿搭 #干货
"""
        workflow.learn_post(post, "博主X")

        mock_markdown = "# 新标题\n\n新内容"

        with patch.object(workflow.text_generator, 'generate', return_value=mock_markdown):
            with patch.object(workflow.image_generator, 'generate', return_value=""):
                result = workflow.generate(topic="穿搭", style="博主X", with_image=False)

        assert result["id"] is not None
        assert result["markdown"] is not None

    def test_learn_then_generate_with_context(self, workflow):
        """学习后生成包含完整上下文"""
        post = """# 职场穿搭3个技巧

今天分享3个职场穿搭技巧！✨

1. 选择高腰裤
2. 同色系搭配
3. 简约配饰

#职场 #穿搭 #干货
"""
        workflow.learn_post(post, "完整上下文测试")

        mock_markdown = "# 职场穿搭指南\n\n正文"

        with patch.object(workflow.text_generator, 'generate', return_value=mock_markdown):
            result = workflow.generate(
                topic="职场搭配",
                style="完整上下文测试",
                with_image=False,
                user_context="针对25-30岁职场新人"
            )

        assert result["style_applied"] == "完整上下文测试"
        content = workflow.get_content(result["id"])
        assert content is not None
        assert content.get("user_context") == "针对25-30岁职场新人"


class TestWorkflowEngine:
    """测试 WorkflowEngine 工作流引擎"""

    def test_registry_singleton(self):
        """测试全局注册表是单例"""
        from src.registry import get_registry
        registry1 = get_registry()
        registry2 = get_registry()
        assert registry1 is registry2

    def test_registry_list_nodes(self):
        """测试列出所有节点"""
        from src.registry import get_registry
        registry = get_registry()
        nodes = registry.list_nodes()
        expected_nodes = ["generator", "image_generator", "publisher"]
        for node in expected_nodes:
            assert node in nodes

    def test_workflow_engine_init(self):
        """测试工作流引擎初始化"""
        from src.workflow import WorkflowEngine
        engine = WorkflowEngine()
        assert engine.status == "idle"
        assert len(engine.nodes) >= 3

    def test_workflow_create(self):
        """测试创建工作流"""
        from src.workflow import WorkflowEngine
        from src.models import WorkflowConfig
        engine = WorkflowEngine()
        config = WorkflowConfig(
            name="测试工作流",
            scrape={"mode": "search", "query": "测试"},
            analyze={},
            generate={"minimax_api_key": "test_key"},
            image={"minimax_api_key": "test_key"},
            publish={"account": "default"}
        )
        state = engine.create_workflow(config)
        assert state.workflow_id.startswith("wf_")
        assert state.status == "pending"
        assert len(engine.node_instances) == 3

    @pytest.mark.asyncio
    async def test_workflow_run(self):
        """测试运行工作流"""
        from src.workflow import WorkflowEngine
        from src.models import WorkflowConfig
        engine = WorkflowEngine()
        config = WorkflowConfig(
            name="测试工作流",
            scrape={"mode": "search", "query": "测试", "limit": 3},
            analyze={},
            generate={"minimax_api_key": "test_key"},
            image={"minimax_api_key": "test_key"},
            publish={"account": "default"}
        )
        state = engine.create_workflow(config)
        result = await engine.run({"mode": "search", "query": "测试", "limit": 2})

        # 应该成功完成所有节点
        assert result.status == "completed"
        assert "generator" in result.results
        assert "image_generator" in result.results
        assert "publisher" in result.results

    def test_workflow_get_node_result(self):
        """测试获取节点输出"""
        from src.workflow import WorkflowEngine
        from src.models import WorkflowConfig
        engine = WorkflowEngine()
        config = WorkflowConfig(
            name="测试",
            scrape={},
            analyze={},
            generate={"minimax_api_key": "test_key"},
            image={"minimax_api_key": "test_key"},
            publish={},
        )
        engine.create_workflow(config)

        # 未运行的节点应该返回空结果
        result = engine.get_node_result("generator")
        assert isinstance(result, dict)
