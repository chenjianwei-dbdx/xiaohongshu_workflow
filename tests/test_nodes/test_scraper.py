import pytest
from src.nodes.scraper import ScraperNode
from src.nodes.base import NodeResult


@pytest.fixture
def scraper_node():
    return ScraperNode(mcp_url="http://127.0.0.1:9999")


def test_scraper_node_init(scraper_node):
    assert scraper_node.name == "scraper"
    assert scraper_node.mcp_url == "http://127.0.0.1:9999"


@pytest.mark.asyncio
async def test_scraper_search_mode(scraper_node):
    result = await scraper_node.execute({
        "mode": "search",
        "query": "高中数学",
        "limit": 5
    })
    assert result.success
    assert "notes" in result.data
    assert isinstance(result.data["notes"], list)


@pytest.mark.asyncio
async def test_scraper_result_structure(scraper_node):
    result = await scraper_node.execute({
        "mode": "search",
        "query": "Python",
        "limit": 3
    })
    if result.success and result.data.get("notes"):
        note = result.data["notes"][0]
        assert "id" in note
        assert "title" in note
        assert "content" in note
        assert "likes" in note


@pytest.mark.asyncio
async def test_scraper_empty_query(scraper_node):
    result = await scraper_node.execute({
        "mode": "search",
        "query": "",
        "limit": 5
    })
    assert result.success is False
    assert "Query is required" in result.error


@pytest.mark.asyncio
async def test_scraper_account_mode(scraper_node):
    result = await scraper_node.execute({
        "mode": "account",
        "query": "user123",
        "limit": 10
    })
    assert result.success
    assert "notes" in result.data
    assert result.data["metadata"]["mode"] == "account"


@pytest.mark.asyncio
async def test_scraper_topic_mode(scraper_node):
    result = await scraper_node.execute({
        "mode": "topic",
        "query": "学习方法",
        "limit": 8
    })
    assert result.success
    assert "notes" in result.data
    assert result.data["metadata"]["mode"] == "topic"


@pytest.mark.asyncio
async def test_scraper_unknown_mode(scraper_node):
    result = await scraper_node.execute({
        "mode": "unknown",
        "query": "test",
        "limit": 5
    })
    assert result.success is False
    assert "Unknown mode" in result.error


@pytest.mark.asyncio
async def test_scraper_metadata(scraper_node):
    result = await scraper_node.execute({
        "mode": "search",
        "query": "测试",
        "limit": 5
    })
    assert result.success
    metadata = result.data.get("metadata", {})
    assert "total" in metadata
    assert "mode" in metadata
    assert "query" in metadata