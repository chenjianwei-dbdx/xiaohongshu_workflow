"""小红书工作流 - 模板管理器"""

from pathlib import Path
import json
from src.storage import StorageManager


class TemplateManager:
    """模板管理器 - 管理 Prompt 模板，支持动态组合"""

    def __init__(self, root: Path):
        self.root = Path(root)
        self.templates_dir = root / "templates"
        self._storage = StorageManager(root)

    def get_template(self, name: str = "default") -> dict:
        """获取模板"""
        return self._storage.get_template(name)

    def compose(self, topic: str, style: str = "默认", context: dict = None) -> str:
        """组合模板，返回填充后的 prompt"""
        template = self.get_template("default")
        prompt_template = template.get("prompt_template", "")

        result = prompt_template
        result = result.replace("{topic}", topic)
        result = result.replace("{style}", style)

        if context and isinstance(context, dict):
            for key, value in context.items():
                result = result.replace(f"{{{key}}}", str(value))

        return result

    def get_composed(self, topic: str, style: str = "默认") -> tuple[str, dict]:
        """获取组合后的 prompt 和风格参数"""
        template = self.get_template(style) if style != "默认" else self.get_template("default")
        prompt = self.compose(topic, style)

        params = template.get("style_params", {})
        return prompt, params

    def save_template(self, name: str, template: dict) -> None:
        """保存模板"""
        if "prompt_template" not in template:
            raise ValueError("Template must have 'prompt_template' field")
        self._storage.save_template(name, template)

    def list_templates(self) -> list:
        """列出模板"""
        return self._storage.list_templates()