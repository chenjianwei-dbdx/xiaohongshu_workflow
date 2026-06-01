"""API 测试"""

import pytest
from fastapi.testclient import TestClient
from pathlib import Path
from src.api import app, init_workflow, init_workflow_engine


@pytest.fixture
def client(tmp_path):
    """初始化测试客户端"""
    init_workflow(root=tmp_path, api_key="test-key")
    init_workflow_engine(tmp_path)
    return TestClient(app)


class TestRoot:
    """测试根路径"""

    def test_root(self, client):
        """根路径返回正确信息"""
        response = client.get("/")
        assert response.status_code == 200
        assert "message" in response.json()
        assert "version" in response.json()

    def test_health(self, client):
        """健康检查"""
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "ok"


class TestGenerate:
    """测试生成接口"""

    def test_generate_basic(self, client):
        """基础生成"""
        response = client.post(
            "/generate",
            json={"topic": "职场穿搭"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "id" in data
        assert "markdown" in data
        assert "redbook_format" in data

    def test_generate_with_style(self, client):
        """带风格生成"""
        response = client.post(
            "/generate",
            json={
                "topic": "穿搭",
                "style": "default",
                "with_image": False,
            }
        )
        assert response.status_code == 200
        assert "markdown" in response.json()

    def test_generate_with_user_context(self, client):
        """带用户上下文的生成"""
        response = client.post(
            "/generate",
            json={
                "topic": "职场穿搭",
                "user_context": "适合30岁职场女性",
                "with_image": False,
            }
        )
        assert response.status_code == 200

    def test_generate_missing_topic(self, client):
        """缺少必填参数"""
        response = client.post("/generate", json={})
        assert response.status_code == 422


class TestLearn:
    """测试学习接口"""

    def test_learn_post(self, client):
        """学习单个帖子"""
        post = """# 职场穿搭3个技巧

今天分享3个职场穿搭技巧！

1. 选择高腰裤
2. 同色系搭配
3. 简约配饰

#职场 #穿搭 #干货
"""
        response = client.post(
            "/learn",
            json={
                "post_text": post,
                "style_name": "测试博主"
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert data["style_id"] == "测试博主"
        assert "title_pattern" in data
        assert data["has_content"] == True

    def test_learn_multiple(self, client):
        """学习多个帖子"""
        posts = [
            "# 标题1\n\n内容1\n\n#标签1",
            "# 标题2\n\n内容2\n\n#标签2",
        ]
        response = client.post(
            "/learn/multiple",
            json={
                "posts": posts,
                "style_name": "多帖测试"
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert data["style_id"] == "多帖测试"
        assert data["source_count"] == 2

    def test_learn_missing_params(self, client):
        """缺少必填参数"""
        response = client.post("/learn", json={})
        assert response.status_code == 422


class TestStyles:
    """测试风格接口"""

    def test_list_styles(self, client):
        """列出所有风格"""
        post = "# 测试\n\n内容"
        client.post("/learn", json={"post_text": post, "style_name": "风格列表测试"})

        response = client.get("/styles")
        assert response.status_code == 200
        data = response.json()
        assert "styles" in data
        assert "count" in data

    def test_get_style(self, client):
        """获取指定风格"""
        post = "# 测试\n\n内容"
        client.post("/learn", json={"post_text": post, "style_name": "获取测试"})

        response = client.get("/styles/获取测试")
        assert response.status_code == 200
        data = response.json()
        assert "emoji_ratio" in data

    def test_get_style_not_found(self, client):
        """风格不存在"""
        response = client.get("/styles/不存在的风格")
        assert response.status_code == 404


class TestContent:
    """测试内容接口"""

    def test_get_manifest(self, client):
        """获取内容索引"""
        client.post("/generate", json={"topic": "测试", "with_image": False})

        response = client.get("/manifest")
        assert response.status_code == 200
        data = response.json()
        assert "items" in data

    def test_get_content(self, client):
        """获取内容详情"""
        gen_response = client.post("/generate", json={"topic": "测试", "with_image": False})
        content_id = gen_response.json()["id"]

        response = client.get(f"/content/{content_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == content_id
        assert "markdown" in data

    def test_get_content_not_found(self, client):
        """内容不存在"""
        response = client.get("/content/不存在的ID")
        assert response.status_code == 404


class TestSearch:
    """测试搜索接口"""

    def test_search_by_keyword(self, client):
        """关键词搜索"""
        client.post("/generate", json={"topic": "职场穿搭", "with_image": False})

        response = client.post("/search", json={"keyword": "职场"})
        assert response.status_code == 200
        data = response.json()
        assert "results" in data
        assert "count" in data

    def test_search_by_tags(self, client):
        """标签搜索"""
        response = client.post("/search", json={"tags": ["职场"]})
        assert response.status_code == 200

    def test_search_empty(self, client):
        """空搜索"""
        response = client.post("/search", json={})
        assert response.status_code == 200


class TestIntegration:
    """集成测试"""

    def test_full_flow(self, client):
        """完整流程：学习 → 生成"""
        post = """# 职场穿搭3个技巧

今天分享3个职场穿搭技巧！✨

1. 选择高腰裤
2. 同色系搭配
3. 简约配饰

#职场 #穿搭 #干货
"""
        client.post("/learn", json={"post_text": post, "style_name": "集成测试博主"})

        response = client.post(
            "/generate",
            json={
                "topic": "职场搭配",
                "style": "集成测试博主",
                "with_image": False,
                "user_context": "适合25-30岁"
            }
        )

        assert response.status_code == 200
        data = response.json()
        assert "id" in data
        assert data["style_applied"] == "集成测试博主"


# ==================== 工作流 API 测试 ====================

class TestWorkflowAPI:
    """测试工作流管理 API"""

    def test_create_workflow(self, client):
        """测试创建工作流"""
        response = client.post(
            "/workflows",
            json={
                "name": "测试工作流",
                "config": {
                    "scrape": {"mode": "search"},
                    "analyze": {},
                    "generate": {},
                    "image": {},
                    "publish": {}
                }
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert "workflow_id" in data
        assert data["status"] == "pending"
        assert "nodes" in data

    def test_list_workflows(self, client):
        """测试列出工作流"""
        # 先创建一个工作流
        client.post(
            "/workflows",
            json={"name": "测试", "config": {}}
        )

        response = client.get("/workflows")
        assert response.status_code == 200
        data = response.json()
        assert "workflows" in data

    def test_get_workflow(self, client):
        """测试获取工作流状态"""
        # 创建工作流
        create_response = client.post(
            "/workflows",
            json={"name": "获取测试", "config": {}}
        )
        workflow_id = create_response.json()["workflow_id"]

        response = client.get(f"/workflows/{workflow_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["workflow_id"] == workflow_id
        assert "status" in data

    def test_get_workflow_not_found(self, client):
        """测试工作流不存在"""
        response = client.get("/workflows/wf_not_exist")
        assert response.status_code == 404

    def test_delete_workflow(self, client):
        """测试删除工作流"""
        # 创建工作流
        create_response = client.post(
            "/workflows",
            json={"name": "删除测试", "config": {}}
        )
        workflow_id = create_response.json()["workflow_id"]

        response = client.delete(f"/workflows/{workflow_id}")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data

    def test_run_workflow(self, client):
        """测试运行工作流"""
        # 创建工作流
        create_response = client.post(
            "/workflows",
            json={"name": "运行测试", "config": {}}
        )
        workflow_id = create_response.json()["workflow_id"]

        response = client.post(f"/workflows/{workflow_id}/run")
        assert response.status_code == 200
        data = response.json()
        assert data["workflow_id"] == workflow_id
        assert data["status"] == "running"

    def test_stop_workflow(self, client):
        """测试停止工作流"""
        # 创建工作流
        create_response = client.post(
            "/workflows",
            json={"name": "停止测试", "config": {}}
        )
        workflow_id = create_response.json()["workflow_id"]

        response = client.post(f"/workflows/{workflow_id}/stop")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data


class TestNodeAPI:
    """测试节点操作 API"""

    def test_list_available_nodes(self, client):
        """测试列出可用节点"""
        response = client.get("/nodes")
        assert response.status_code == 200
        data = response.json()
        assert "nodes" in data
        assert len(data["nodes"]) >= 3

    def test_list_nodes_in_workflow(self, client):
        """测试列出工作流节点"""
        # 创建工作流
        create_response = client.post(
            "/workflows",
            json={"name": "节点测试", "config": {}}
        )
        workflow_id = create_response.json()["workflow_id"]

        response = client.get(f"/workflows/{workflow_id}/nodes")
        assert response.status_code == 200
        data = response.json()
        assert "nodes" in data

    def test_get_node_config(self, client):
        """测试获取节点配置模板"""
        response = client.get("/nodes/generator/config")
        assert response.status_code == 200
        data = response.json()
        assert "node" in data
        assert data["node"] == "generator"
        assert "config" in data
