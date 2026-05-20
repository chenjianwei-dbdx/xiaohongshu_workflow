"""节点注册表 - 管理所有可用节点"""

from typing import Callable, Optional, Dict, Any

from .nodes.scraper import ScraperNode
from .nodes.analyzer import AnalyzerNode
from .nodes.generator import GeneratorNode
from .nodes.image_gen import ImageGenNode
from .nodes.publisher import PublisherNode


class NodeRegistry:
    """节点注册表"""

    def __init__(self):
        self._nodes: Dict[str, Callable] = {}
        self._default_configs: Dict[str, Dict] = {}

    def register(self, name: str, node_factory: Callable, config: Dict = None):
        """注册节点

        Args:
            name: 节点名称
            node_factory: 节点工厂函数
            config: 节点默认配置
        """
        self._nodes[name] = node_factory
        if config:
            self._default_configs[name] = config

    def get(self, name: str) -> Optional[Callable]:
        """获取节点工厂"""
        return self._nodes.get(name)

    def list_nodes(self) -> list[str]:
        """列出所有节点"""
        return list(self._nodes.keys())

    def get_config(self, name: str) -> Dict:
        """获取节点默认配置"""
        return self._default_configs.get(name, {})


# 全局注册表
_global_registry = NodeRegistry()


def get_registry() -> NodeRegistry:
    """获取全局注册表"""
    return _global_registry


def setup_default_nodes():
    """设置默认节点"""
    registry = get_registry()

    registry.register(
        "scraper",
        lambda config: ScraperNode(
            mcp_url=config.get("mcp_url", "http://127.0.0.1:8080"),
            cookie=config.get("cookie", "")
        ),
        config={"mcp_url": "http://127.0.0.1:8080"}
    )

    registry.register(
        "analyzer",
        lambda config: AnalyzerNode(
            minimax_api_key=config.get("minimax_api_key", "")
        ),
        config={"minimax_api_key": ""}
    )

    registry.register(
        "generator",
        lambda config: GeneratorNode(
            minimax_api_key=config.get("minimax_api_key", "")
        ),
        config={"minimax_api_key": ""}
    )

    registry.register(
        "image_generator",
        lambda config: ImageGenNode(
            minimax_api_key=config.get("minimax_api_key", ""),
            output_dir=config.get("output_dir")
        ),
        config={"output_dir": "data/images"}
    )

    registry.register(
        "publisher",
        lambda config: PublisherNode(
            sau_path=config.get("sau_path", "~/projects/social-auto-upload"),
            account=config.get("account", "default")
        ),
        config={"sau_path": "~/projects/social-auto-upload", "account": "default"}
    )


# 初始化默认节点
setup_default_nodes()
