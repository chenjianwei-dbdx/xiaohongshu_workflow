import pytest
from src.nodes.base import BaseNode, NodeResult


def test_node_result_success():
    result = NodeResult.success(data={"key": "value"})
    assert result.success is True
    assert result.data == {"key": "value"}
    assert result.error is None


def test_node_result_failure():
    result = NodeResult.failure(error="Something went wrong")
    assert result.success is False
    assert result.error == "Something went wrong"


def test_base_node_abstract():
    """BaseNode 是抽象类，不能直接实例化"""
    with pytest.raises(TypeError):
        node = BaseNode(name="test")


def test_base_node_interface():
    """测试 BaseNode 子类实现"""

    class TestNode(BaseNode):
        async def execute(self, input_data: dict) -> NodeResult:
            return NodeResult.success(data={"executed": True})

    node = TestNode(name="test_node")
    assert node.name == "test_node"
    assert node.status == "idle"