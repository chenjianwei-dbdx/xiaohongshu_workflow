"""节点1：爆款获取 - 基于 XHS-Downloader 和 xiaohongshu-mcp"""

import asyncio
import httpx
from typing import Any

from .base import BaseNode, NodeResult


class ScraperNode(BaseNode):
    """爆款获取节点

    使用 xiaohongshu-mcp 的 API 或 XHS-Downloader 采集爆款笔记
    """

    def __init__(self, mcp_url: str = "http://127.0.0.1:8080", cookie: str = ""):
        super().__init__(name="scraper")
        self.mcp_url = mcp_url.rstrip("/")
        self.cookie = cookie
        self.client = httpx.AsyncClient(timeout=30.0)

    async def execute(self, input_data: dict) -> NodeResult:
        """执行爆款获取

        Args:
            input_data: {
                "mode": "search" | "account" | "topic",
                "query": "搜索关键词" | "账号ID",
                "limit": 采集数量
            }
        """
        mode = input_data.get("mode", "search")
        query = input_data.get("query", "")
        limit = input_data.get("limit", 20)

        if not query:
            return NodeResult.failure(error="Query is required")

        try:
            if mode == "search":
                notes = await self._search_notes(query, limit)
            elif mode == "account":
                notes = await self._get_account_notes(query, limit)
            elif mode == "topic":
                notes = await self._get_topic_notes(query, limit)
            else:
                return NodeResult.failure(error=f"Unknown mode: {mode}")

            return NodeResult.success(
                data={
                    "notes": notes,
                    "metadata": {
                        "total": len(notes),
                        "mode": mode,
                        "query": query
                    }
                }
            )

        except Exception as e:
            return NodeResult.failure(error=str(e))

    async def _search_notes(self, query: str, limit: int) -> list[dict]:
        """搜索笔记"""
        # 调用 xiaohongshu-mcp 的搜索 API
        try:
            response = await self.client.post(
                f"{self.mcp_url}/api/search",
                json={"keyword": query, "limit": limit}
            )
            if response.status_code == 200:
                return response.json().get("notes", [])
        except Exception:
            pass

        # 如果 MCP 不可用，返回模拟数据用于测试
        return self._get_mock_notes(query, limit)

    async def _get_account_notes(self, account_id: str, limit: int) -> list[dict]:
        """获取账号笔记"""
        try:
            response = await self.client.get(
                f"{self.mcp_url}/api/user/{account_id}/notes",
                params={"limit": limit}
            )
            if response.status_code == 200:
                return response.json().get("notes", [])
        except Exception:
            pass

        return self._get_mock_notes(f"账号{account_id}", limit)

    async def _get_topic_notes(self, topic: str, limit: int) -> list[dict]:
        """获取话题笔记"""
        # 话题搜索使用搜索模式
        return await self._search_notes(f"#{topic}", limit)

    def _get_mock_notes(self, query: str, limit: int) -> list[dict]:
        """返回模拟笔记数据用于测试"""
        mock_notes = []
        for i in range(min(limit, 5)):
            mock_notes.append({
                "id": f"note_{query}_{i}",
                "title": f"【{query}】爆款标题 {i+1}",
                "content": f"这是关于{query}的爆款内容，包含详细的学习方法和技巧...",
                "images": [f"https://example.com/img{i}.jpg"],
                "likes": 1000 * (i + 1),
                "collects": 500 * (i + 1),
                "comments": 100 * (i + 1),
                "shares": 50 * (i + 1),
                "tags": [query, "学习", "技巧"],
                "author": {"id": f"user_{i}", "name": f"博主{i}"},
                "created_at": "2026-05-20",
                "url": f"https://xiaohongshu.com/item/note_{query}_{i}"
            })
        return mock_notes