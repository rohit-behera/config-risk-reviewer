
from risk_reviewer.tools import network_tools


def test_only_approved_read_only_tools_are_exposed():
    expected_tools = {
        "check_prefix_list_reference_tool",
        "get_bgp_neighbor_tool",
        "get_interface_config_tool",
        "get_aaa_config_tool",
    }

    actual_tools = {tool.name for tool in network_tools}

    assert actual_tools == expected_tools


def test_all_exposed_tools_are_read_only_lookups():
    for tool in network_tools:
        assert any(
            keyword in tool.description.lower()
            for keyword in ["check", "get"]
        )

import risk_reviewer.tools as tools_module


def test_prefix_tool_preserves_successful_negative_lookup(monkeypatch):
    monkeypatch.setattr(
        tools_module,
        "check_prefix_list_reference",
        lambda device, prefix_list: {
            "referenced": False,
            "references": [],
        },
    )

    result = tools_module.check_prefix_list_reference_tool.invoke({
        "device": "R1",
        "prefix_list": "UNUSED-LIST",
    })

    assert result == {
        "referenced": False,
        "references": [],
    }


def test_prefix_tool_preserves_lookup_error(monkeypatch):
    monkeypatch.setattr(
        tools_module,
        "check_prefix_list_reference",
        lambda device, prefix_list: {
            "error": f"Device {device} not found",
        },
    )

    result = tools_module.check_prefix_list_reference_tool.invoke({
        "device": "UNKNOWN",
        "prefix_list": "UNUSED-LIST",
    })

    assert "error" in result
    assert "Device UNKNOWN not found" in result["error"]
