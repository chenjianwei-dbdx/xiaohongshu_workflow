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
        "patterns": {
            "title_templates": ["技巧分享", "学习方法"],
            "content_structure": "总分总结构"
        },
        "recommendations": {
            "target_tags": ["高中数学", "学习技巧"],
            "style_guide": "清新、实用"
        }
    })
    assert result.success
    data = result.data
    assert "title" in data
    assert "content" in data
    assert "tags" in data
    assert "image_prompts" in data


@pytest.mark.asyncio
async def test_generator_output_fields(generator_node):
    result = await generator_node.execute({
        "patterns": {"title_templates": ["技巧"], "content_structure": ""},
        "recommendations": {"target_tags": ["数学"], "style_guide": ""}
    })
    assert result.success
    data = result.data
    assert isinstance(data.get("tags", []), list)
    assert isinstance(data.get("image_prompts", []), list)
    assert "source_analysis" in data


@pytest.mark.asyncio
async def test_generator_with_style(generator_node):
    result = await generator_node.execute({
        "patterns": {},
        "recommendations": {},
        "style": "经验分享型"
    })
    assert result.success