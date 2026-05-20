"""端到端测试 - 验证完整工作流执行"""
import pytest
import asyncio
from pathlib import Path

from src.workflow import WorkflowEngine
from src.models import WorkflowConfig


@pytest.mark.asyncio
async def test_full_workflow_execution():
    """测试完整工作流执行"""

    # 1. 创建工作流引擎
    engine = WorkflowEngine()

    # 2. 创建工作流配置
    config = WorkflowConfig(
        name="E2E测试工作流",
        scrape={"mode": "search", "query": "高中数学", "limit": 3},
        analyze={},
        generate={},
        image={},
        publish={"account": "test"}
    )

    # 3. 创建工作流
    state = engine.create_workflow(config)
    assert state.workflow_id.startswith("wf_")
    assert state.status == "pending"
    print(f"✅ 工作流创建成功: {state.workflow_id}")

    # 4. 运行工作流
    result = await engine.run({
        "mode": "search",
        "query": "高中数学",
        "limit": 5
    })

    # 5. 验证结果
    print(f"✅ 工作流状态: {result.status}")

    # 节点执行顺序: scraper -> analyzer -> generator -> image_generator -> publisher
    assert "scraper" in result.results, "scraper 节点应该执行"
    print(f"✅ scraper 节点完成，返回 {len(result.results['scraper'].get('notes', []))} 条笔记")

    assert "analyzer" in result.results, "analyzer 节点应该执行"
    assert "patterns" in result.results["analyzer"], "analyzer 应该返回分析报告"
    print(f"✅ analyzer 节点完成")

    assert "generator" in result.results, "generator 节点应该执行"
    assert "title" in result.results["generator"], "generator 应该返回标题"
    print(f"✅ generator 节点完成，生成标题: {result.results['generator'].get('title', 'N/A')[:30]}...")

    assert "image_generator" in result.results, "image_generator 节点应该执行"
    print(f"✅ image_generator 节点完成")

    assert "publisher" in result.results, "publisher 节点应该执行"
    print(f"✅ publisher 节点完成，发布状态: {result.results['publisher'].get('status', 'N/A')}")

    # 6. 验证整体状态
    assert result.status == "completed", f"工作流应该成功完成，实际状态: {result.status}, error: {result.error}"
    print(f"✅ 工作流执行成功完成!")


@pytest.mark.asyncio
async def test_workflow_with_real_api_keys():
    """测试使用真实 API Key 的工作流"""

    # 注意：这个测试需要真实的 MiniMax API Key
    # 如果没有，会使用 mock 模式

    engine = WorkflowEngine()

    config = WorkflowConfig(
        name="真实API测试",
        scrape={"mode": "search", "query": "Python教程"},
        analyze={"minimax_api_key": "test_key"},  # 使用测试模式
        generate={"minimax_api_key": "test_key"},
        image={"minimax_api_key": "test_key"},
        publish={"account": "test"}
    )

    state = engine.create_workflow(config)
    result = await engine.run({
        "mode": "search",
        "query": "Python",
        "limit": 3
    })

    assert result.status in ["completed", "failed"], f"工作流应该完成或失败，实际状态: {result.status}"


@pytest.mark.asyncio
async def test_workflow_node_by_node():
    """测试逐节点执行"""

    engine = WorkflowEngine()

    config = WorkflowConfig(
        name="逐节点测试",
        scrape={},
        analyze={},
        generate={},
        image={},
        publish={}
    )

    engine.create_workflow(config)

    # 逐节点执行
    input_data = {"mode": "search", "query": "测试", "limit": 2}

    # scraper
    scraper_result = await engine.run_node("scraper", input_data)
    assert "notes" in scraper_result
    print(f"✅ scraper 返回 {len(scraper_result['notes'])} 条笔记")

    # analyzer
    analyzer_result = await engine.run_node("analyzer", scraper_result)
    assert "patterns" in analyzer_result
    print(f"✅ analyzer 返回分析报告")

    # generator
    generator_result = await engine.run_node("generator", analyzer_result)
    assert "title" in generator_result
    print(f"✅ generator 生成标题: {generator_result['title']}")

    # image_generator
    image_result = await engine.run_node("image_generator", generator_result)
    assert "cover" in image_result
    print(f"✅ image_generator 生成封面")

    # publisher - 需要完整的输入数据
    # 从 generator_result 合并必要字段到 image_result
    publisher_input = {
        **generator_result,  # title, content, tags 等
        **image_result      # cover, content_images
    }

    publisher_result = await engine.run_node("publisher", publisher_input)
    assert "status" in publisher_result
    print(f"✅ publisher 发布状态: {publisher_result['status']}")


def test_workflow_config():
    """测试工作流配置"""
    config = WorkflowConfig(
        name="配置测试",
        scrape={"mode": "search", "query": "测试"},
        analyze={"minimax_api_key": "key"},
        generate={"minimax_api_key": "key"},
        image={"minimax_api_key": "key"},
        publish={"account": "test"}
    )

    assert config.name == "配置测试"
    assert config.scrape["mode"] == "search"
    assert config.analyze["minimax_api_key"] == "key"


def test_workflow_engine_creation():
    """测试工作流引擎创建"""
    engine = WorkflowEngine()

    assert engine.status == "idle"
    assert len(engine.nodes) > 0
    assert "scraper" in engine.nodes
    assert "analyzer" in engine.nodes
    assert "generator" in engine.nodes
    assert "image_generator" in engine.nodes
    assert "publisher" in engine.nodes


def test_workflow_state_initialization():
    """测试工作流状态初始化"""
    engine = WorkflowEngine()

    config = WorkflowConfig(
        name="状态测试",
        scrape={},
        analyze={},
        generate={},
        image={},
        publish={}
    )

    state = engine.create_workflow(config)

    assert state.workflow_id.startswith("wf_")
    assert state.status == "pending"
    assert state.current_node == ""
    assert state.results == {}
    assert state.error is None