"""测试工作流数据模型"""
import pytest
from datetime import datetime

from src.models import (
    Author,
    Note,
    ScrapeResult,
    Patterns,
    Insights,
    Recommendations,
    AnalysisReport,
    GeneratedContent,
    GeneratedImages,
    PublishResult,
    WorkflowState,
    WorkflowConfig,
)


def test_author_structure():
    """测试 Author 模型"""
    author = Author(id="author_001", name="测试作者")
    assert author.id == "author_001"
    assert author.name == "测试作者"


def test_note_structure():
    """测试 Note 模型"""
    author = Author(id="author_001", name="测试作者")
    note = Note(
        id="note_001",
        title="测试标题",
        content="测试内容",
        images=["image1.jpg", "image2.jpg"],
        likes=1000,
        collects=500,
        comments=100,
        shares=50,
        tags=["标签1", "标签2"],
        author=author,
        created_at="2024-01-01",
        url="https://example.com/note/001",
    )
    assert note.title == "测试标题"
    assert note.content == "测试内容"
    assert len(note.images) == 2
    assert note.likes == 1000
    assert note.author.name == "测试作者"


def test_note_default_values():
    """测试 Note 模型的默认值"""
    author = Author(id="author_001", name="测试作者")
    note = Note(
        id="note_001",
        title="测试",
        content="内容",
        author=author,
        created_at="2024-01-01",
    )
    assert note.images == []
    assert note.likes == 0
    assert note.tags == []
    assert note.url == ""


def test_scrape_result_structure():
    """测试 ScrapeResult 模型"""
    author = Author(id="author_001", name="测试作者")
    note = Note(
        id="note_001",
        title="测试",
        content="内容",
        author=author,
        created_at="2024-01-01",
    )
    result = ScrapeResult(
        notes=[note],
        metadata={"source": "test", "count": 1},
    )
    assert len(result.notes) == 1
    assert result.metadata["source"] == "test"


def test_patterns_structure():
    """测试 Patterns 模型"""
    patterns = Patterns(
        title_templates=["模板1", "模板2"],
        content_structure="结构说明",
        tags_frequency={"标签A": 100, "标签B": 50},
        image_style="风格说明",
    )
    assert len(patterns.title_templates) == 2
    assert patterns.tags_frequency["标签A"] == 100


def test_insights_structure():
    """测试 Insights 模型"""
    insights = Insights(
        hot_topics=["热门话题1", "热门话题2"],
        best_post_time="20:00",
        optimal_length="500-800字",
    )
    assert len(insights.hot_topics) == 2
    assert insights.best_post_time == "20:00"


def test_recommendations_structure():
    """测试 Recommendations 模型"""
    recs = Recommendations(
        target_tags=["标签1", "标签2"],
        style_guide="风格指南",
    )
    assert len(recs.target_tags) == 2
    assert recs.style_guide == "风格指南"


def test_analysis_report_structure():
    """测试 AnalysisReport 模型"""
    patterns = Patterns(
        title_templates=["模板1"],
        content_structure="结构",
        tags_frequency={"标签": 10},
        image_style="风格",
    )
    insights = Insights(
        hot_topics=["话题1"],
        best_post_time="20:00",
        optimal_length="500-800字",
    )
    recommendations = Recommendations(
        target_tags=["标签1"],
        style_guide="指南",
    )
    report = AnalysisReport(
        patterns=patterns,
        insights=insights,
        recommendations=recommendations,
        source_notes_count=10,
    )
    assert report.source_notes_count == 10
    assert len(report.patterns.title_templates) == 1


def test_generated_content_structure():
    """测试 GeneratedContent 模型"""
    content = GeneratedContent(
        title="生成的标题",
        content="生成的正文内容",
        tags=["标签1", "标签2"],
        image_prompts=["提示词1", "提示词2"],
        style="简洁风格",
        source_analysis="基于爆款分析生成",
    )
    assert len(content.tags) == 2
    assert content.title == "生成的标题"
    assert len(content.image_prompts) == 2


def test_generated_content_default_values():
    """测试 GeneratedContent 模型的默认值"""
    content = GeneratedContent(title="标题", content="正文")
    assert content.tags == []
    assert content.image_prompts == []
    assert content.style == ""
    assert content.source_analysis == ""


def test_generated_images_structure():
    """测试 GeneratedImages 模型"""
    images = GeneratedImages(
        cover="/path/to/cover.png",
        content_images=["img1.jpg", "img2.jpg"],
    )
    assert images.cover == "/path/to/cover.png"
    assert len(images.content_images) == 2


def test_generated_images_default_values():
    """测试 GeneratedImages 模型的默认值"""
    images = GeneratedImages()
    assert images.cover == ""
    assert images.content_images == []


def test_publish_result_structure():
    """测试 PublishResult 模型"""
    result = PublishResult(
        status="success",
        note_id="note_001",
        url="https://example.com/note/001",
        published_at=datetime(2024, 1, 1, 12, 0, 0),
    )
    assert result.status == "success"
    assert result.note_id == "note_001"


def test_workflow_state_fields():
    """测试 WorkflowState 模型"""
    state = WorkflowState(workflow_id="wf_001", status="pending")
    assert state.workflow_id == "wf_001"
    assert state.status == "pending"
    assert state.current_node == ""
    assert state.results == {}
    assert state.error is None


def test_workflow_state_running():
    """测试 WorkflowState 运行状态"""
    state = WorkflowState(
        workflow_id="wf_001",
        status="running",
        current_node="analyze",
        results={"scrape": {"count": 10}},
    )
    assert state.status == "running"
    assert state.current_node == "analyze"
    assert "scrape" in state.results


def test_workflow_state_completed():
    """测试 WorkflowState 完成状态"""
    state = WorkflowState(
        workflow_id="wf_001",
        status="completed",
        current_node="publish",
        results={"final": "success"},
    )
    assert state.status == "completed"


def test_workflow_state_failed():
    """测试 WorkflowState 失败状态"""
    state = WorkflowState(
        workflow_id="wf_001",
        status="failed",
        error="采集失败：网络错误",
    )
    assert state.status == "failed"
    assert state.error == "采集失败：网络错误"


def test_workflow_config_structure():
    """测试 WorkflowConfig 模型"""
    config = WorkflowConfig(
        name="测试工作流",
        scrape={"source": "test", "limit": 10},
        analyze={"threshold": 0.8},
        generate={"style": "简洁"},
        image={"model": "dall-e"},
        publish={"platform": "xiaohongshu"},
    )
    assert config.name == "测试工作流"
    assert config.scrape["source"] == "test"
    assert config.analyze["threshold"] == 0.8


def test_workflow_config_default_values():
    """测试 WorkflowConfig 模型的默认值"""
    config = WorkflowConfig(name="简单工作流")
    assert config.scrape == {}
    assert config.analyze == {}
    assert config.generate == {}
    assert config.image == {}
    assert config.publish == {}


def test_workflow_state_timestamps():
    """测试 WorkflowState 的时间戳"""
    state = WorkflowState(workflow_id="wf_001")
    assert isinstance(state.created_at, datetime)
    assert isinstance(state.updated_at, datetime)