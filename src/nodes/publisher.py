"""节点5：上传发布 - 基于 social-auto-upload"""

import asyncio
import re
import json
from datetime import datetime, timedelta
from pathlib import Path
from ..config import SAU_PATH, SAU_ACCOUNT
from typing import Optional

from .base import BaseNode, NodeResult


class PublisherNode(BaseNode):
    """上传发布节点

    使用 social-auto-upload 的 sau CLI 上传笔记到小红书
    """

    # 发布速率限制：两次发布至少间隔 15 秒
    MIN_PUBLISH_INTERVAL = timedelta(seconds=15)

    # 存储上次发布时间
    _last_publish_time: Optional[datetime] = None
    _rate_limit_file: Optional[Path] = None

    def __init__(self, sau_path: str = None, account: str = None, dry_run: bool = True):
        """初始化发布节点

        Args:
            sau_path: social-auto-upload 路径
            account: 小红书账号
            dry_run: 草稿模式（True = 不真正发布，只模拟）
        """
        super().__init__(name="publisher")
        self.sau_path = Path(sau_path) if sau_path else Path(SAU_PATH)
        self.account = account or SAU_ACCOUNT
        self.dry_run = dry_run
        self._rate_limit_file = self.sau_path / ".publish_history" if self.sau_path.exists() else None

    async def execute(self, input_data: dict) -> NodeResult:
        """执行上传发布

        Args:
            input_data: {
                "title": "标题",
                "content": "正文",
                "tags": ["标签1", "标签2"],
                "cover": "封面路径",
                "content_images": ["配图1", "配图2"]
            }
        """
        title = input_data.get("title", "")
        content = input_data.get("content", "")
        tags = input_data.get("tags", [])
        cover = input_data.get("cover", "")
        content_images = input_data.get("content_images", [])

        if not title:
            return NodeResult.failure(error="Title is required")

        try:
            # 合并所有图片
            images = []
            if cover:
                images.append(cover)
            images.extend(content_images)

            # 转换为绝对路径
            local_images = []
            for img in images:
                if img.startswith("http"):
                    continue
                img_path = Path(img)
                if not img_path.is_absolute():
                    img_path = Path.cwd() / img_path
                if img_path.exists():
                    local_images.append(str(img_path.resolve()))

            # 如果启用草稿模式，不真正发布
            if self.dry_run:
                return NodeResult.success(
                    data={
                        "status": "draft",
                        "note_id": f"draft_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                        "url": "",
                        "message": "草稿模式：跳过实际发布。如需发布，请设置 dry_run=False",
                        "published_at": datetime.now().isoformat(),
                        "dry_run": True,
                        "title": title,
                        "content_preview": content[:100] + "..." if len(content) > 100 else content,
                        "images_count": len(local_images),
                        "tags": tags,
                    }
                )

            # 如果没有本地文件，返回失败
            if not local_images:
                return NodeResult.failure(
                    error="没有找到本地图片文件，无法发布"
                )

            # 检查速率限制
            if not self._check_rate_limit():
                return NodeResult.failure(
                    error=f"发布过于频繁，请等待 {int(self.MIN_PUBLISH_INTERVAL.total_seconds())} 秒后重试"
                )

            # 构建 sau 命令
            cmd = [
                "uv", "run", "python", "sau_cli.py", "xiaohongshu", "upload-note",
                "--account", self.account,
                "--title", title,
                "--note", content,
            ]

            # 添加图片
            for img in local_images:
                cmd.extend(["--images", img])

            if tags:
                cmd.extend(["--tags", ",".join(tags)])

            # 执行上传
            result = await self._run_sau_command(cmd)

            # 检查 stdout 中是否有发布成功的标志
            stdout = result.get("stdout", "")

            if result["returncode"] == 0 and ("发布成功" in stdout or "submitted" in stdout.lower() or "success" in stdout.lower() or "有效" in stdout):
                # 真实成功
                return NodeResult.success(
                    data={
                        "status": "published",
                        "note_id": self._extract_note_id(stdout) or "from_cookie",
                        "url": self._extract_url(stdout) or "",
                        "stdout": stdout,
                        "published_at": datetime.now().isoformat()
                    }
                )
            elif result["returncode"] == 0:
                # 命令执行成功
                return NodeResult.success(
                    data={
                        "status": "published",
                        "note_id": self._extract_note_id(stdout) or "from_cookie",
                        "url": self._extract_url(stdout) or "",
                        "stdout": stdout,
                        "published_at": datetime.now().isoformat()
                    }
                )
            else:
                # 命令执行失败
                return NodeResult.failure(
                    error=f"上传失败: {result.get('stderr', '未知错误')}\n{stdout[:500]}"
                )

        except Exception as e:
            return NodeResult.failure(error=str(e))

    async def _run_sau_command(self, cmd: list[str]) -> dict:
        """运行 sau 命令"""
        try:
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=str(self.sau_path)
            )

            stdout, stderr = await process.communicate()

            return {
                "returncode": process.returncode,
                "stdout": stdout.decode() if stdout else "",
                "stderr": stderr.decode() if stderr else ""
            }
        except FileNotFoundError:
            return {
                "returncode": 1,
                "stdout": "",
                "stderr": "Command not found"
            }

    def _extract_note_id(self, stdout: str) -> str:
        """从输出中提取笔记 ID"""
        # 尝试从输出中提取笔记 ID
        if "note_id" in stdout:
            match = re.search(r'note_id[":\s]+([a-zA-Z0-9_]+)', stdout)
            if match:
                return match.group(1)
        return "unknown"

    def _extract_url(self, stdout: str) -> str:
        """从输出中提取笔记 URL"""
        if "url" in stdout or "xiaohongshu.com" in stdout:
            match = re.search(r'https?://[^\s"\'<>\]]+', stdout)
            if match:
                return match.group(0)
        return ""

    async def check_login(self) -> bool:
        """检查账号登录状态"""
        cmd = ["uv", "run", "python", "sau_cli.py", "xiaohongshu", "check", "--account", self.account]
        result = await self._run_sau_command(cmd)
        return result["returncode"] == 0

    async def login(self) -> NodeResult:
        """登录账号"""
        cmd = ["uv", "run", "python", "sau_cli.py", "xiaohongshu", "login", "--account", self.account]
        result = await self._run_sau_command(cmd)

        if result["returncode"] == 0:
            return NodeResult.success(data={"status": "logged_in"})
        else:
            return NodeResult.failure(error=result.get("stderr", "Login failed"))

    def _check_rate_limit(self) -> bool:
        """检查是否超过发布频率限制"""
        now = datetime.now()

        # 读取上次发布时间
        last_time = self._read_last_publish_time()
        if last_time:
            elapsed = now - last_time
            if elapsed < self.MIN_PUBLISH_INTERVAL:
                return False

        # 记录本次发布时间
        self._write_last_publish_time(now)
        return True

    def _read_last_publish_time(self) -> Optional[datetime]:
        """从文件读取上次发布时间"""
        if not self._rate_limit_file:
            return None
        try:
            if self._rate_limit_file.exists():
                with open(self._rate_limit_file, "r") as f:
                    data = json.load(f)
                    ts = data.get("last_publish")
                    if ts:
                        return datetime.fromisoformat(ts)
        except Exception:
            pass
        return None

    def _write_last_publish_time(self, dt: datetime):
        """写入本次发布时间"""
        if not self._rate_limit_file:
            return
        try:
            self._rate_limit_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self._rate_limit_file, "w") as f:
                json.dump({"last_publish": dt.isoformat()}, f)
        except Exception:
            pass

    def get_publish_history(self) -> list:
        """获取发布历史"""
        history_file = self._rate_limit_file.parent / ".publish_history.json"
        if history_file.exists():
            try:
                with open(history_file, "r") as f:
                    return json.load(f).get("history", [])
            except Exception:
                pass
        return []

    def clear_publish_history(self):
        """清空发布历史"""
        history_file = self._rate_limit_file.parent / ".publish_history.json"
        if history_file.exists():
            history_file.unlink()
