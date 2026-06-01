"""小红书工作流 - 工作流编排器"""

from pathlib import Path
from typing import Optional, List
from .storage import StorageManager
from .template import TemplateManager
from .formatter import Formatter
from .generator import TextGenerator
from .image_generator import ImageGenerator
from .style_learner import StyleLearner


class Workflow:
    """小红书工作流编排器"""

    def __init__(
        self,
        root: Path,
        api_key: str,
        text_api_key: Optional[str] = None,
        image_api_key: Optional[str] = None,
    ):
        self.root = Path(root)
        self.api_key = api_key

        self.storage = StorageManager(root)
        self.template = TemplateManager(root)
        self.formatter = Formatter()
        self.style_learner = StyleLearner(root / "learned")

        text_key = text_api_key or api_key
        image_key = image_api_key or api_key

        self.text_generator = TextGenerator(text_key)
        self.image_generator = ImageGenerator(image_key, root / "content")

    def _build_context_prompt(
        self,
        topic: str,
        style: str,
        style_data: dict,
    ) -> str:
        """构建上下文 prompt：将学习到的风格和内容与用户需求拼接"""
        base_prompt, style_params = self.template.get_composed(topic, style)

        context_parts = [base_prompt]

        if style_data:
            style_context = self._build_style_context(style_data)
            if style_context:
                context_parts.append(style_context)

        return "\n\n".join(context_parts)

    def _build_style_context(self, style_data: dict) -> str:
        """构建风格上下文"""
        parts = []

        if "title_pattern" in style_data and style_data["title_pattern"]:
            parts.append(f"标题风格：{style_data['title_pattern']}")

        if "emoji_ratio" in style_data:
            emoji_level = "高" if style_data["emoji_ratio"] > 0.1 else "中低"
            parts.append(f"emoji 使用密度：{emoji_level}")

        if "structure" in style_data and style_data["structure"]:
            parts.append(f"文章结构：{style_data['structure']}")

        if "tags" in style_data and style_data["tags"]:
            parts.append(f"常用标签：{' '.join(f'#{t}' for t in style_data['tags'][:5])}")

        if "expressions" in style_data and style_data["expressions"]:
            parts.append(f"参考表达：{style_data['expressions'][0]}")

        if "content" in style_data and style_data["content"]:
            content = style_data["content"]
            if "body_lines" in content and content["body_lines"]:
                sample_text = "\n".join(content["body_lines"][:5])
                parts.append(f"内容示例参考：\n{sample_text}")

        if "samples" in style_data and style_data["samples"]:
            sample = style_data["samples"][0]
            if isinstance(sample, dict) and "title" in sample:
                parts.append(f"风格参考标题：{sample['title']}")
            elif isinstance(sample, str):
                parts.append(f"风格参考内容：\n{sample[:200]}...")

        return "\n".join(parts) if parts else ""

    def generate(
        self,
        topic: str,
        style: str = "default",
        with_image: bool = True,
        user_context: Optional[str] = None,
    ) -> dict:
        """全自动生成流程"""
        style_data = None
        if style != "default" and style != "默认":
            style_data = self.style_learner.load_style(style)

        prompt = self._build_context_prompt(topic, style, style_data)

        if user_context:
            prompt = f"{prompt}\n\n用户补充需求：{user_context}"

        markdown = self.text_generator.generate(prompt, topic)

        redbook_format = self.formatter.convert(markdown)

        content = {
            "title": topic,
            "markdown": markdown,
            "redbook_format": redbook_format,
            "tags": style_data.get("tags", []) if style_data else [],
            "prompt": prompt,
            "style": style,
            "user_context": user_context,
        }

        if with_image:
            image_prompt = self.image_generator.generate_prompt(markdown)
            # 先生成 content_id，再生成图片，确保路径一致
            temp_id = f"{topic}-{self._get_timestamp()}"
            image_path = self.image_generator.generate(image_prompt, temp_id)
            content["image_path"] = image_path
            content["image_content_id"] = temp_id

        content_id = self.storage.save_content(content)

        return {
            "id": content_id,
            "markdown": markdown,
            "redbook_format": redbook_format,
            "image_path": content.get("image_path"),
            "content_dir": str(self.storage.content_dir / content_id),
            "style_applied": style if style_data else "default",
        }

    async def generate_async(
        self,
        topic: str,
        style: str = "default",
        with_image: bool = True,
        user_context: Optional[str] = None,
    ) -> dict:
        """异步生成流程"""
        style_data = None
        if style != "default" and style != "默认":
            style_data = self.style_learner.load_style(style)

        prompt = self._build_context_prompt(topic, style, style_data)

        if user_context:
            prompt = f"{prompt}\n\n用户补充需求：{user_context}"

        markdown = await self.text_generator.generate_async(prompt, topic)

        redbook_format = self.formatter.convert(markdown)

        content = {
            "title": topic,
            "markdown": markdown,
            "redbook_format": redbook_format,
            "tags": style_data.get("tags", []) if style_data else [],
            "prompt": prompt,
            "style": style,
            "user_context": user_context,
        }

        if with_image:
            image_prompt = self.image_generator.generate_prompt(markdown)
            image_path = await self.image_generator.generate_async(
                image_prompt,
                f"{topic}-{self._get_timestamp()}"
            )
            content["image_path"] = image_path

        content_id = self.storage.save_content(content)

        return {
            "id": content_id,
            "markdown": markdown,
            "redbook_format": redbook_format,
            "image_path": content.get("image_path"),
            "content_dir": str(self.storage.content_dir / content_id),
            "style_applied": style if style_data else "default",
        }

    def learn_post(self, post_text: str, style_name: str) -> dict:
        """学习爆款帖子（风格 + 内容）"""
        style_id = self.style_learner.learn(post_text, style_name)
        style_data = self.style_learner.load_style(style_name)

        return {
            "style_id": style_id,
            "title_pattern": style_data.get("title_pattern", ""),
            "emoji_ratio": style_data.get("emoji_ratio", 0),
            "tags": style_data.get("tags", []),
            "structure": style_data.get("structure", ""),
            "expressions": style_data.get("expressions", []),
            "has_content": "content" in style_data or "samples" in style_data,
        }

    def learn_posts(self, posts: list, style_name: str) -> dict:
        """从多个帖子学习"""
        style_id = self.style_learner.learn_from_multiple(posts, style_name)
        style_data = self.style_learner.load_style(style_name)

        return {
            "style_id": style_id,
            "source_count": style_data.get("source_count", 0),
            "tags": style_data.get("tags", []),
            "merged_patterns": {
                "title_pattern": style_data.get("title_pattern", ""),
                "emoji_ratio": style_data.get("emoji_ratio", 0),
                "structure": style_data.get("structure", ""),
            },
        }

    def list_styles(self) -> list:
        """列出所有学习的风格"""
        return self.style_learner.list_styles()

    def get_content(self, content_id: str) -> dict | None:
        """获取内容详情"""
        return self.storage.get_content(content_id)

    def get_manifest(self) -> dict:
        """获取内容索引"""
        return self.storage.get_manifest()

    def search(self, keyword: str = None, tags: list = None) -> list:
        """搜索内容"""
        return self.storage.search(keyword=keyword, tags=tags)

    def _get_timestamp(self) -> str:
        """获取时间戳"""
        from datetime import datetime
        return datetime.now().strftime("%Y%m%d%H%M%S")


from datetime import datetime as dt
from typing import Optional, List, Any, Dict
from pathlib import Path

from .models import WorkflowState, WorkflowConfig
from .registry import get_registry, setup_default_nodes


WORKFLOW_NODE_ORDER = ["generator", "image_generator", "publisher"]


class WorkflowEngine:
    """工作流引擎 - 编排和管理工作流执行"""

    def __init__(self, root: Path = None):
        self.root = root or Path(".")
        self.registry = get_registry()

        # 工作流状态
        self.current_workflow: Optional[WorkflowState] = None
        self.node_instances: Dict[str, Any] = {}

        # 确保节点已注册
        setup_default_nodes()

    @property
    def status(self) -> str:
        """获取当前状态"""
        if self.current_workflow:
            return self.current_workflow.status
        return "idle"

    @property
    def nodes(self) -> List[str]:
        """获取所有节点名称"""
        return self.registry.list_nodes()

    def create_workflow(self, config: WorkflowConfig) -> WorkflowState:
        """创建工作流"""
        workflow_id = f"wf_{dt.now().strftime('%Y%m%d_%H%M%S')}"

        state = WorkflowState(
            workflow_id=workflow_id,
            status="pending",
            results={}
        )

        self.current_workflow = state

        # 初始化节点
        self._init_nodes(config)

        return state

    def _init_nodes(self, config: WorkflowConfig):
        """初始化节点实例"""
        config_map = {
            "generator": config.generate,
            "image_generator": config.image,
            "publisher": config.publish
        }

        self.node_instances = {}
        for node_name in WORKFLOW_NODE_ORDER:
            node_config = config_map.get(node_name, {})
            factory = self.registry.get(node_name)
            if factory:
                self.node_instances[node_name] = factory(node_config)

    async def run(self, input_data: Dict = None) -> WorkflowState:
        """运行工作流"""
        if not self.current_workflow:
            raise RuntimeError("No workflow created")

        workflow = self.current_workflow
        workflow.status = "running"
        workflow.updated_at = dt.now()

        # 数据流
        current_data = input_data or {}
        topic = current_data.get("topic") or current_data.get("query")
        if topic:
            current_data = {**current_data, "topic": topic}

        try:
            for node_name in WORKFLOW_NODE_ORDER:
                workflow.current_node = node_name

                node = self.node_instances.get(node_name)
                if not node:
                    raise RuntimeError(f"Node {node_name} not initialized")

                # 执行节点
                result = await node.run(current_data)

                # 存储结果
                workflow.results[node_name] = result.data

                if not result.success:
                    workflow.status = "failed"
                    workflow.error = result.error
                    workflow.updated_at = dt.now()
                    return workflow

                if node_name == "generator":
                    current_data = result.data.copy()
                elif node_name == "image_generator":
                    # image_generator 输出需要与 generator 的输出合并
                    generator_data = workflow.results.get("generator", {})
                    merged = generator_data.copy()
                    merged.update(result.data)
                    current_data = merged
                else:
                    current_data = result.data

                # 检查 publisher 节点是否成功（包括草稿模式）
                if node_name == "publisher":
                    pub_data = result.data
                    status = pub_data.get("status", "") if pub_data else ""
                    # published 或 draft 都算成功
                    is_success = "published" in status or "draft" in status
                    if not is_success:
                        workflow.status = "failed"
                        workflow.error = f"发布失败: {pub_data.get('error', '未知错误') if pub_data else '未知错误'}"
                        workflow.updated_at = dt.now()
                        return workflow

            # 所有节点成功
            workflow.status = "completed"
            workflow.current_node = ""

        except Exception as e:
            workflow.status = "failed"
            workflow.error = str(e)

        workflow.updated_at = dt.now()
        return workflow

    async def run_node(self, node_name: str, input_data: Dict) -> Dict:
        """运行单个节点"""
        node = self.node_instances.get(node_name)
        if not node:
            raise RuntimeError(f"Node {node_name} not found")

        result = await node.run(input_data)
        return result.data if result.success else {"error": result.error}

    def get_workflow_state(self) -> Optional[WorkflowState]:
        """获取当前工作流状态"""
        return self.current_workflow

    def get_node_result(self, node_name: str) -> Dict:
        """获取节点输出"""
        if self.current_workflow:
            return self.current_workflow.results.get(node_name, {})
        return {}
