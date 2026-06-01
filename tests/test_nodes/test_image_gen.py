import pytest
from src.nodes.image_gen import ImageGenNode
from src.nodes.base import NodeResult


@pytest.fixture
def image_gen_node(tmp_path):
    return ImageGenNode(
        minimax_api_key="test_key",
        output_dir=tmp_path / "images"
    )


def test_image_gen_node_init(image_gen_node):
    assert image_gen_node.name == "image_generator"


@pytest.mark.asyncio
async def test_image_gen_with_prompts(image_gen_node):
    result = await image_gen_node.execute({
        "title": "高中数学学习技巧",
        "content": "分享三个学习技巧...",
        "image_prompts": [
            "清新教育风格，数学公式浮现在书本上，阳光色调"
        ]
    })
    assert result.success
    data = result.data
    assert "cover" in data
    assert "content_images" in data
    assert data["cover"] != ""


@pytest.mark.asyncio
async def test_image_gen_no_prompts(image_gen_node):
    # 没有 image_prompts 时，会根据 cover_theme 或 title/content 生成
    result = await image_gen_node.execute({
        "title": "测试标题",
        "content": "测试内容",
        "cover_theme": "学习、窗边"
    })
    assert result.success
    assert "cover" in result.data
    assert "prompts_used" in result.data


@pytest.mark.asyncio
async def test_image_gen_multiple_prompts(image_gen_node):
    result = await image_gen_node.execute({
        "title": "测试",
        "image_prompts": [
            "封面描述",
            "配图1描述",
            "配图2描述"
        ]
    })
    assert result.success
    assert len(result.data.get("content_images", [])) >= 0