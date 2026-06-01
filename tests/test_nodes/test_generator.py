import pytest
from src.nodes.generator import GeneratorNode
from src.nodes.base import NodeResult


@pytest.fixture
def generator_node():
    return GeneratorNode(minimax_api_key="test_key")


def test_generator_node_init(generator_node):
    assert generator_node.name == "generator"


@pytest.mark.asyncio
async def test_generator_with_analysis(generator_node):
    result = await generator_node.execute({
        "topic": "高中数学学习技巧"
    })
    assert result.success
    data = result.data
    assert "title" in data
    assert "content" in data
    assert "tags" in data
    assert "cover_theme" in data or "image_prompts" in data


@pytest.mark.asyncio
async def test_generator_output_fields(generator_node):
    result = await generator_node.execute({
        "topic": "数学提分方法"
    })
    assert result.success
    data = result.data
    assert isinstance(data.get("tags", []), list)
    assert "source_analysis" in data
    assert ("cover_theme" in data) or ("image_prompts" in data)


@pytest.mark.asyncio
async def test_generator_with_style(generator_node):
    result = await generator_node.execute({
        "topic": "职场沟通技巧",
        "style": "经验分享型"
    })
    assert result.success
