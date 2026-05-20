import pytest
from src.nodes.analyzer import AnalyzerNode
from src.nodes.base import NodeResult


@pytest.fixture
def analyzer_node():
    return AnalyzerNode(minimax_api_key="test_key")


def test_analyzer_node_init(analyzer_node):
    assert analyzer_node.name == "analyzer"
    assert analyzer_node.api_key == "test_key"


@pytest.mark.asyncio
async def test_analyzer_with_empty_notes(analyzer_node):
    result = await analyzer_node.execute({"notes": []})
    assert result.success is False
    assert "No notes to analyze" in result.error


@pytest.mark.asyncio
async def test_analyzer_result_structure(analyzer_node):
    result = await analyzer_node.execute({
        "notes": [
            {
                "id": "note_001",
                "title": "高中数学学习方法",
                "content": "分享三个学习技巧...",
                "likes": 5000,
                "tags": ["数学", "学习"]
            }
        ]
    })
    assert result.success
    data = result.data
    assert "patterns" in data
    assert "insights" in data
    assert "recommendations" in data
    assert "source_notes_count" in data


@pytest.mark.asyncio
async def test_analyzer_with_multiple_notes(analyzer_node):
    notes = [
        {"id": f"note_{i}", "title": f"标题{i}", "content": f"内容{i}", "likes": 1000 * i, "tags": ["测试"]}
        for i in range(1, 6)
    ]
    result = await analyzer_node.execute({"notes": notes})
    assert result.success
    assert result.data["source_notes_count"] == 5


@pytest.mark.asyncio
async def test_analyzer_patterns_structure(analyzer_node):
    result = await analyzer_node.execute({
        "notes": [
            {"id": "note_001", "title": "测试标题", "content": "测试内容", "likes": 100, "tags": ["测试"]}
        ]
    })
    assert result.success
    patterns = result.data["patterns"]
    assert "title_templates" in patterns
    assert "content_structure" in patterns
    assert "tags_frequency" in patterns
    assert "image_style" in patterns


@pytest.mark.asyncio
async def test_analyzer_insights_structure(analyzer_node):
    result = await analyzer_node.execute({
        "notes": [
            {"id": "note_001", "title": "测试标题", "content": "测试内容", "likes": 100, "tags": ["测试"]}
        ]
    })
    assert result.success
    insights = result.data["insights"]
    assert "hot_topics" in insights
    assert "best_post_time" in insights
    assert "optimal_length" in insights


@pytest.mark.asyncio
async def test_analyzer_recommendations_structure(analyzer_node):
    result = await analyzer_node.execute({
        "notes": [
            {"id": "note_001", "title": "测试标题", "content": "测试内容", "likes": 100, "tags": ["测试"]}
        ]
    })
    assert result.success
    recommendations = result.data["recommendations"]
    assert "target_tags" in recommendations
    assert "style_guide" in recommendations