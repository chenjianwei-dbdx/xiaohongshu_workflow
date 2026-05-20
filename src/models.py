"""工作流数据模型"""
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class Author(BaseModel):
    """作者信息"""
    id: str
    name: str
    avatar: str = ""
    followers: int = 0


class Note(BaseModel):
    """爆款笔记"""
    id: str
    title: str
    content: str
    images: list[str] = Field(default_factory=list)
    likes: int = 0
    collects: int = 0
    comments: int = 0
    shares: int = 0
    tags: list[str] = Field(default_factory=list)
    author: Author
    created_at: str
    url: str = ""


class ScrapeResult(BaseModel):
    """爆款获取结果"""
    notes: list[Note] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class Patterns(BaseModel):
    """爆款规律"""
    title_templates: list[str] = Field(default_factory=list)
    content_structure: str = ""
    tags_frequency: dict[str, int] = Field(default_factory=dict)
    image_style: str = ""


class Insights(BaseModel):
    """爆款洞察"""
    hot_topics: list[str] = Field(default_factory=list)
    best_post_time: str = ""
    optimal_length: str = ""


class Recommendations(BaseModel):
    """推荐策略"""
    target_tags: list[str] = Field(default_factory=list)
    style_guide: str = ""


class AnalysisReport(BaseModel):
    """爆款分析报告"""
    patterns: Patterns
    insights: Insights
    recommendations: Recommendations
    source_notes_count: int = 0


class GeneratedContent(BaseModel):
    """生成的文案"""
    title: str
    content: str
    tags: list[str] = Field(default_factory=list)
    image_prompts: list[str] = Field(default_factory=list)
    style: str = ""
    source_analysis: str = ""


class GeneratedImages(BaseModel):
    """生成的图片"""
    cover: str = ""
    content_images: list[str] = Field(default_factory=list)


class PublishResult(BaseModel):
    """发布结果"""
    status: str
    note_id: str = ""
    url: str = ""
    published_at: datetime = Field(default_factory=datetime.now)


class WorkflowState(BaseModel):
    """工作流状态"""
    workflow_id: str
    status: Literal["pending", "running", "completed", "failed"] = "pending"
    current_node: str = ""
    results: dict[str, Any] = Field(default_factory=dict)
    error: str | None = None
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)


class WorkflowConfig(BaseModel):
    """工作流配置"""
    name: str
    scrape: dict[str, Any] = Field(default_factory=dict)
    analyze: dict[str, Any] = Field(default_factory=dict)
    generate: dict[str, Any] = Field(default_factory=dict)
    image: dict[str, Any] = Field(default_factory=dict)
    publish: dict[str, Any] = Field(default_factory=dict)