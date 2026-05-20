from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional


@dataclass
class NodeResult:
    """节点执行结果"""

    success: bool
    data: dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None
    metadata: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def success(cls, data: dict[str, Any] = None, metadata: dict[str, Any] = None) -> "NodeResult":
        return cls(success=True, data=data or {}, metadata=metadata or {})

    @classmethod
    def failure(cls, error: str, metadata: dict[str, Any] = None) -> "NodeResult":
        return cls(success=False, error=error, metadata=metadata or {})


class BaseNode(ABC):
    """节点基类"""

    def __init__(self, name: str):
        self.name = name
        self.status = "idle"
        self.last_run: Optional[datetime] = None
        self.last_result: Optional[NodeResult] = None

    @abstractmethod
    async def execute(self, input_data: dict) -> NodeResult:
        """执行节点逻辑"""
        pass

    async def run(self, input_data: dict) -> NodeResult:
        """运行节点"""
        self.status = "running"
        self.last_run = datetime.now()
        try:
            result = await self.execute(input_data)
            self.last_result = result
            self.status = "completed" if result.success else "failed"
            return result
        except Exception as e:
            self.status = "failed"
            self.last_result = NodeResult.failure(error=str(e))
            raise

    def reset(self):
        """重置节点状态"""
        self.status = "idle"
        self.last_run = None
        self.last_result = None