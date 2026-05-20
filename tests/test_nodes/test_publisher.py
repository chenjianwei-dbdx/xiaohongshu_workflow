import pytest
from src.nodes.publisher import PublisherNode
from src.nodes.base import NodeResult


@pytest.fixture
def publisher_node(tmp_path):
    return PublisherNode(
        sau_path=str(tmp_path / "social-auto-upload"),
        account="test_account"
    )


def test_publisher_node_init(publisher_node):
    assert publisher_node.name == "publisher"
    assert publisher_node.account == "test_account"


@pytest.mark.asyncio
async def test_publisher_with_content(publisher_node):
    result = await publisher_node.execute({
        "title": "测试标题",
        "content": "测试内容",
        "tags": ["测试"],
        "cover": "/path/to/cover.png"
    })
    # sau 命令不存在时会返回 mock 结果
    assert result.success
    assert "status" in result.data
    assert "published" in result.data["status"]


@pytest.mark.asyncio
async def test_publisher_empty_title(publisher_node):
    result = await publisher_node.execute({
        "title": "",
        "content": "测试内容"
    })
    assert result.success is False
    assert "Title is required" in result.error


@pytest.mark.asyncio
async def test_publisher_no_images(publisher_node):
    result = await publisher_node.execute({
        "title": "测试标题",
        "content": "测试内容",
        "cover": ""
    })
    assert result.success is False
    assert "No images" in result.error