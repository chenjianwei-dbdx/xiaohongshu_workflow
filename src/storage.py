"""小红书工作流 - 存储管理器"""

from pathlib import Path
import json
from datetime import datetime


class StorageManager:
    """存储管理器 - 管理内容、模板、风格的持久化"""

    def __init__(self, root: Path):
        self.root = Path(root)
        self.content_dir = self.root / "content"
        self.templates_dir = self.root / "templates"
        self.learned_dir = self.root / "learned"
        self.manifest_path = self.root / "manifest.json"

        self._ensure_directories()

    def _ensure_directories(self):
        """确保目录结构存在"""
        self.content_dir.mkdir(parents=True, exist_ok=True)
        self.templates_dir.mkdir(parents=True, exist_ok=True)
        self.learned_dir.mkdir(parents=True, exist_ok=True)

        if not self.manifest_path.exists():
            self._save_manifest({"items": []})

    def _load_manifest(self) -> dict:
        """加载 manifest"""
        if self.manifest_path.exists():
            with open(self.manifest_path) as f:
                return json.load(f)
        return {"items": []}

    def _save_manifest(self, manifest: dict):
        """保存 manifest"""
        with open(self.manifest_path, "w", encoding="utf-8") as f:
            json.dump(manifest, f, ensure_ascii=False, indent=2)

    def _generate_content_id(self, title: str) -> str:
        """生成内容 ID：标题-日期-序号"""
        date_str = datetime.now().strftime("%Y%m%d")
        safe_title = "".join(c for c in title if c.isalnum() or c in ("-", "_"))[:20]

        manifest = self._load_manifest()
        same_day_count = sum(
            1 for item in manifest["items"]
            if date_str in item.get("id", "")
        )

        serial = f"{same_day_count + 1:03d}"
        return f"{safe_title}-{date_str}-{serial}"

    def save_content(self, content: dict) -> str:
        """保存内容，返回 content_id"""
        title = content.get("title", "未命名")
        content_id = self._generate_content_id(title)

        content_dir = self.content_dir / content_id
        content_dir.mkdir(parents=True, exist_ok=True)

        meta = {
            "id": content_id,
            "title": content.get("title"),
            "markdown": content.get("markdown"),
            "tags": content.get("tags", []),
            "prompt": content.get("prompt"),
            "created_at": datetime.now().isoformat(),
            "has_image": "image_data" in content,
        }
        if "redbook_format" in content:
            meta["redbook_format"] = content["redbook_format"]
        if "style" in content:
            meta["style"] = content["style"]
        if "user_context" in content:
            meta["user_context"] = content["user_context"]

        with open(content_dir / "meta.json", "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False, indent=2)

        if "image_path" in content and content["image_path"]:
            source_image = Path(content["image_path"])
            # 如果 image_content_id 存在就用它，否则从 image_path 中提取
            if "image_content_id" in content:
                image_filename = f"{content['image_content_id']}.jpg"
            else:
                # 从路径中提取文件名（不含扩展名）作为 image_content_id
                image_filename = source_image.stem + ".jpg"
            if source_image.exists():
                import shutil
                shutil.copy(source_image, content_dir / image_filename)
                meta["image_path"] = image_filename
                meta["has_image"] = True

        manifest = self._load_manifest()
        manifest["items"].append({
            "id": content_id,
            "title": meta["title"],
            "tags": meta["tags"],
            "created_at": meta["created_at"],
            "has_image": meta.get("has_image", False),
        })
        self._save_manifest(manifest)

        return content_id

    def get_content(self, content_id: str) -> dict | None:
        """获取内容"""
        meta_path = self.content_dir / content_id / "meta.json"
        if not meta_path.exists():
            return None

        with open(meta_path, encoding="utf-8") as f:
            return json.load(f)

    def get_manifest(self) -> dict:
        """获取 manifest"""
        return self._load_manifest()

    def search(self, keyword: str = None, tags: list = None) -> list:
        """搜索内容"""
        manifest = self._load_manifest()
        results = []

        for item in manifest["items"]:
            match = True

            if keyword:
                if keyword.lower() not in item.get("title", "").lower():
                    match = False

            if tags and match:
                item_tags = item.get("tags", [])
                if not any(t in item_tags for t in tags):
                    match = False

            if match:
                results.append(item)

        return results

    def save_template(self, name: str, template: dict) -> None:
        """保存模板"""
        template_path = self.templates_dir / f"{name}.json"
        with open(template_path, "w", encoding="utf-8") as f:
            json.dump(template, f, ensure_ascii=False, indent=2)

    def get_template(self, name: str = "default") -> dict:
        """获取模板"""
        template_path = self.templates_dir / f"{name}.json"
        default_path = self.templates_dir / "default.json"

        if template_path.exists():
            with open(template_path, encoding="utf-8") as f:
                return json.load(f)
        elif default_path.exists():
            with open(default_path, encoding="utf-8") as f:
                return json.load(f)
        else:
            return self._get_default_template()

    def list_templates(self) -> list:
        """列出模板"""
        templates = []
        for path in self.templates_dir.glob("*.json"):
            templates.append(path.stem)
        return templates

    def _get_default_template(self) -> dict:
        """获取默认模板"""
        return {
            "name": "default",
            "prompt_template": "请为{topic}写一篇小红书文案，风格：{style}",
            "style_params": {
                "emoji_level": "medium",
                "tag_count": 5,
                "line_break": True,
            }
        }

    def save_learned_style(self, name: str, style: dict) -> None:
        """保存学习到的风格"""
        style_path = self.learned_dir / f"{name}.json"
        with open(style_path, "w", encoding="utf-8") as f:
            json.dump(style, f, ensure_ascii=False, indent=2)

    def get_learned_styles(self) -> list:
        """获取所有学习的风格"""
        styles = []
        for path in self.learned_dir.glob("*.json"):
            with open(path, encoding="utf-8") as f:
                styles.append(json.load(f))
        return styles