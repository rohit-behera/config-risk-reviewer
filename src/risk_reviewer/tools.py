from langchain.tools import tool

from risk_reviewer.network_context import (
    check_prefix_list_reference,
    get_bgp_neighbor,
    get_interface_config,
    get_aaa_config,
)

@tool
def check_prefix_list_reference_tool(
        device: str,
        prefix_list: str
) -> dict:
    """
Check whether a prefix-list is referenced by any BGP neighbor
on a network device.

A result of referenced=False means no BGP neighbor references
were found. It does NOT prove that the prefix-list is unused
elsewhere in the device configuration.

Use this when reviewing a prefix-list removal or modification.
"""

    return check_prefix_list_reference(device, prefix_list)

@tool
def get_bgp_neighbor_tool(device: str, neighbor_ip: str) -> dict:
    """Get the configuration of a specific BGP neighbor.
    Use when reviewing BGP peer changes or investigating
    a neighbor's configuration.
    """
    return get_bgp_neighbor(device, neighbor_ip)


@tool
def get_interface_config_tool(device: str, interface: str) -> dict:
    """Get the current configuration of a network interface.
    Use when reviewing interface changes or checking
    whether an interface is shut down.
    """
    return get_interface_config(device, interface)


@tool
def get_aaa_config_tool(device: str) -> dict:
    """Get the AAA authentication configuration of a device.
    Use when reviewing authentication changes, especially
    TACACS and local authentication fallback.
    """
    return get_aaa_config(device)

network_tools = [
    check_prefix_list_reference_tool,
    get_bgp_neighbor_tool,
    get_interface_config_tool,
    get_aaa_config_tool,
]