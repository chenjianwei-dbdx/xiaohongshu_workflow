"""
存储管理器测试

验收标准：
1. 创建内容目录，目录名格式：<标题-日期-序号>
2. 保存 meta.json（包含标题、正文、标签、prompt、timestamp）
3. 保存图片文件
4. 更新 manifest.json 一级索引
5. 支持通过 ID 读取内容
6. 支持关键词搜索 manifest
"""

import json
import pytest
from pathlib import Path
from src.storage import StorageManager


@pytest.fixture
def temp_root(tmp_path):
    """临时根目录"""
    return tmp_path / "xiaohongshu_test"


@pytest.fixture
def storage(temp_root):
    """初始化存储管理器"""
    return StorageManager(root=temp_root)


class TestStorageInit:
    """测试初始化"""

    def test_creates_root_directories(self, temp_root):
        """初始化时创建必要目录结构"""
        sm = StorageManager(root=temp_root)

        assert (temp_root / "content").exists()
        assert (temp_root / "templates").exists()
        assert (temp_root / "learned").exists()
        assert (temp_root / "manifest.json").exists() or temp_root.exists()


class TestContentStorage:
    """测试内容存储"""

    def test_save_content_creates_directory(self, storage, temp_root):
        """保存内容时创建对应的目录"""
        content = {
            "title": "职场穿搭",
            "markdown": "# 职场穿搭\n正文...",
            "tags": ["职场", "穿搭"],
            "prompt": "prompt text",
        }
        content_id = storage.save_content(content)

        assert content_id is not None
        assert (temp_root / "content" / content_id).exists()

    def test_save_content_creates_meta_json(self, storage, temp_root):
        """保存内容时创建 meta.json"""
        content = {
            "title": "护肤心得",
            "markdown": "# 护肤心得\n正文...",
            "tags": ["护肤", "美妆"],
            "prompt": "test prompt",
        }
        content_id = storage.save_content(content)

        meta_path = temp_root / "content" / content_id / "meta.json"
        assert meta_path.exists()

        with open(meta_path) as f:
            meta = json.load(f)
        assert meta["title"] == "护肤心得"
        assert meta["markdown"] == "# 护肤心得\n正文..."
        assert "created_at" in meta

    def test_save_content_updates_manifest(self, storage, temp_root):
        """保存内容后更新 manifest.json"""
        content = {
            "title": "测试标题",
            "markdown": "# test",
            "tags": ["测试"],
            "prompt": "prompt",
        }
        storage.save_content(content)

        manifest_path = temp_root / "manifest.json"
        with open(manifest_path) as f:
            manifest = json.load(f)

        assert "items" in manifest
        assert len(manifest["items"]) == 1
        assert manifest["items"][0]["title"] == "测试标题"

    def test_save_content_assigns_unique_id(self, storage, temp_root):
        """多次保存生成不同的 ID"""
        content1 = {"title": "标题A", "markdown": "# A", "tags": [], "prompt": ""}
        content2 = {"title": "标题B", "markdown": "# B", "tags": [], "prompt": ""}

        id1 = storage.save_content(content1)
        id2 = storage.save_content(content2)

        assert id1 != id2
        assert id1.split("-")[-1] != id2.split("-")[-1]

    def test_save_content_with_image(self, storage, temp_root):
        """保存带图片的内容"""
        # 创建一个临时的图片文件
        import shutil
        source_image = temp_root / "source_image.jpg"
        source_image.write_bytes(b"\x89PNG\r\n\x1a\n...")  # PNG 头

        content = {
            "title": "穿搭分享",
            "markdown": "# 穿搭",
            "tags": ["穿搭"],
            "prompt": "image prompt",
            "image_path": str(source_image),
        }
        content_id = storage.save_content(content)

        image_path = temp_root / "content" / content_id / "image.jpg"
        assert image_path.exists()


class TestContentRetrieval:
    """测试内容读取"""

    def test_get_content_by_id(self, storage):
        """通过 ID 获取完整内容"""
        content = {
            "title": "查询测试",
            "markdown": "# 查询测试内容",
            "tags": ["测试"],
            "prompt": "test",
        }
        content_id = storage.save_content(content)

        result = storage.get_content(content_id)
        assert result is not None
        assert result["title"] == "查询测试"
        assert result["markdown"] == "# 查询测试内容"

    def test_get_content_not_found(self, storage):
        """获取不存在的 ID 返回 None"""
        result = storage.get_content("不存在的-ID-001")
        assert result is None

    def test_get_manifest(self, storage):
        """获取完整 manifest"""
        storage.save_content({"title": "A", "markdown": "#", "tags": [], "prompt": ""})
        storage.save_content({"title": "B", "markdown": "#", "tags": [], "prompt": ""})

        manifest = storage.get_manifest()
        assert "items" in manifest
        assert len(manifest["items"]) == 2


class TestContentSearch:
    """测试内容搜索"""

    def test_search_by_title(self, storage):
        """通过标题关键词搜索"""
        storage.save_content({"title": "职场穿搭技巧", "markdown": "#", "tags": [], "prompt": ""})
        storage.save_content({"title": "护肤心得", "markdown": "#", "tags": [], "prompt": ""})

        results = storage.search(keyword="职场")
        assert len(results) >= 1
        assert any("职场" in r["title"] for r in results)

    def test_search_by_tags(self, storage):
        """通过标签搜索"""
        storage.save_content({"title": "A", "markdown": "#", "tags": ["职场"], "prompt": ""})
        storage.save_content({"title": "B", "markdown": "#", "tags": ["美妆"], "prompt": ""})

        results = storage.search(tags=["职场"])
        assert len(results) >= 1
        assert all("职场" in r.get("tags", []) for r in results)


class TestTemplateStorage:
    """测试模板存储"""

    def test_save_template(self, storage, temp_root):
        """保存模板"""
        template = {
            "name": "职场",
            "prompt_template": "请写一篇关于{topic}的{style}内容",
            "style_params": {"emoji_level": "medium"},
        }
        storage.save_template("职场", template)

        template_path = temp_root / "templates" / "职场.json"
        assert template_path.exists()

        with open(template_path) as f:
            saved = json.load(f)
        assert saved["name"] == "职场"

    def test_get_template(self, storage):
        """获取模板"""
        storage.save_template("test", {"name": "test", "prompt_template": "..."})

        template = storage.get_template("test")
        assert template is not None
        assert template["name"] == "test"

    def test_get_template_not_found_returns_default(self, storage):
        """获取不存在的模板返回 default"""
        template = storage.get_template("不存在的模板")
        assert template is not None
        assert template["name"] == "default"


class TestStyleLearning:
    """测试风格学习存储"""

    def test_save_learned_style(self, storage, temp_root):
        """保存学习到的风格"""
        style = {
            "title_pattern": "数字+感叹",
            "emoji_ratio": 0.15,
            "tags": ["职场", "干货"],
            "structure": "总分总",
        }
        storage.save_learned_style("博主A", style)

        style_path = temp_root / "learned" / "博主A.json"
        assert style_path.exists()

        with open(style_path) as f:
            saved = json.load(f)
        assert saved["emoji_ratio"] == 0.15

    def test_get_learned_styles(self, storage):
        """获取所有学习到的风格"""
        storage.save_learned_style("博主A", {"title_pattern": "A"})
        storage.save_learned_style("博主B", {"title_pattern": "B"})

        styles = storage.get_learned_styles()
        assert len(styles) >= 2
        assert any(s.get("title_pattern") == "A" for s in styles)