
from risk_reviewer.network_context import (
    get_bgp_neighbor,
    check_prefix_list_reference,
    get_interface_config,
    get_aaa_config,
)

import json
from pathlib import Path

def test_get_bgp_neighbor():
    result = get_bgp_neighbor("R1", "10.0.0.2")

    assert result["remote_as"] == 65002
    assert result["prefix_list_out"] == "ALLOW-CUST"



def test_get_bgp_neighbor_not_found():
    result = get_bgp_neighbor("R1", "192.0.2.1")

    assert "error" in result
    assert "not found" in result["error"]


def test_get_bgp_neighbor_device_not_found():
    result = get_bgp_neighbor("UNKNOWN", "10.0.0.2")

    assert "error" in result
    assert "not found" in result["error"]

def test_prefix_list_reference_found():
    result = check_prefix_list_reference("R1", "ALLOW-CUST")

    assert result["referenced"] is True
    assert len(result["references"]) == 1
    assert result["references"][0]["neighbor"] == "10.0.0.2"
    assert result["references"][0]["direction"] == "out"

def test_prefix_list_reference_not_found():
    result = check_prefix_list_reference("R1", "ALLOW-ADMIN")

    assert result['referenced'] is False
    assert len(result["references"]) == 0

def test_prefix_list_reference_device_not_found():
    result = check_prefix_list_reference("UNKNOWN", "ALLOW-CUST")

    assert "error" in result
    assert "not found" in result['error']

def test_get_interface_config():
    result = get_interface_config("SW2", "GigabitEthernet0/5")

    assert result["description"] == "Unused guest port"
    assert result["shutdown"] is True

def test_get_interface_config_not_found():
    result = get_interface_config("SW2", "TenGigabitEthernet0/6")

    assert 'error' in result
    assert 'not found' in result['error']

def test_get_interface_config_device_not_found():
    result = get_interface_config("UNKNOWN", "TenGigabitEthernet0/6")

    assert 'error' in result
    assert 'not found' in result['error']

def test_get_aaa_config():
    result = get_aaa_config("R2")

    assert "group tacacs+" in result["default_login_method_list"]
    assert "local" in result["default_login_method_list"]

def test_get_aaa_config_empty():
    result = get_aaa_config("R1")

    assert result == {}

def test_get_aaa_config_device_not_found():
    result = get_aaa_config("UNKNOWN")

    assert 'error' in result
    assert 'not found' in result['error'] 


def test_network_tools_do_not_modify_snapshot():
    data_path = (
        Path(__file__).resolve().parents[1]
        / "data"
        / "network_state.json"
    )

    with open(data_path,'r') as file:
        original_state = json.load(file)
    
    get_bgp_neighbor("R1", "10.0.0.2")
    check_prefix_list_reference("R1", "ALLOW-CUST")
    get_interface_config("SW2", "GigabitEthernet0/5")
    get_aaa_config("R2")

    with open(data_path, "r") as file:
        updated_state = json.load(file)

    assert original_state == updated_state

