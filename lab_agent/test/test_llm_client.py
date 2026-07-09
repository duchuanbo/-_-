from __future__ import annotations
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from lab_agent.llm_client import _jsonable
from lab_agent.tool_manifest import model_visible_tools


def test_jsonable_basic_types():
    assert _jsonable(42) == 42
    assert _jsonable("hello") == "hello"
    assert _jsonable(True) is True
    assert _jsonable(None) is None
    assert _jsonable(3.14) == 3.14


def test_jsonable_list():
    assert _jsonable([1, "a", True]) == [1, "a", True]


def test_jsonable_dict():
    assert _jsonable({"a": 1, "b": "x"}) == {"a": 1, "b": "x"}


def test_jsonable_tool_parameters():
    tools = model_visible_tools()
    for tool in tools:
        params = _jsonable(tool.parameters)
        assert isinstance(params, dict)
        assert "type" in params
        assert "properties" in params
        assert isinstance(params["properties"], dict)


def test_jsonable_nested():
    nested = {"a": {"b": {"c": 1}}}
    result = _jsonable(nested)
    assert result == nested
    assert isinstance(result["a"]["b"], dict)


def test_jsonable_frozenset():
    fs = frozenset({1, 2, 3})
    result = _jsonable(fs)
    assert isinstance(result, list)
    assert sorted(result) == [1, 2, 3]


def test_jsonable_custom_object():
    class Foo:
        def __str__(self):
            return "FooBar"
    result = _jsonable(Foo())
    assert isinstance(result, str)
    assert "FooBar" in result
