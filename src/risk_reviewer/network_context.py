
import json
from pathlib import Path


DATA_PATH = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "network_state.json"
)


def load_network_state():
    with open(DATA_PATH, "r") as file:
        return json.load(file)


def get_bgp_neighbor(device: str, neighbor_ip: str):
    state = load_network_state()

    device_config = state["devices"].get(device)

    if device_config is None:
        return {"error": f"Device {device} not found"}

    neighbors = device_config["bgp"]["neighbors"]

    neighbor = neighbors.get(neighbor_ip)

    if neighbor is None:
        return {
            "error": f"BGP neighbor {neighbor_ip} not found on {device}"
        }

    return neighbor


def check_prefix_list_reference(device: str, prefix_list: str):
    state = load_network_state()

    # 1. Find the device. Handle missing device.
    device_config = state['devices'].get(device)

    if device_config is None:
        return {"error": f"Device {device} not found"}

    # 2. Get all BGP neighbors.
    neighbors = device_config["bgp"]["neighbors"]

    # 3. Create an empty list called references.
    references = []

    # 4. Iterate through all neighbors.
    #    Check prefix_list_in and prefix_list_out.
    #    If either matches, record the neighbor and direction.
    for neighbor_ip, neighbor_config in neighbors.items():
        if neighbor_config['prefix_list_in'] == prefix_list:
            references.append({'neighbor': neighbor_ip, 'direction':'in'})

        if neighbor_config['prefix_list_out'] == prefix_list:
            references.append({'neighbor': neighbor_ip, 'direction':'out'})

    # 5. Return whether it was referenced and the references.
    return {
        'referenced': len(references) > 0,
        'references': references
    }


def get_interface_config(device: str, interface: str):
    state = load_network_state()

    # 1. Find the device. Handle missing device.
    device_config = state['devices'].get(device)

    if device_config is None:
        return {"error": f"Device {device} not found"}

    # 2. Get the interfaces dictionary.
    interfaces = device_config['interfaces']

    # 3. Find the requested interface. Handle missing interface.
    interface_config = interfaces.get(interface)

    if interface_config is None:
        return {"error": f"Interface {interface} not found in device {device}"}

    # 4. Return its configuration.

    return interface_config


def get_aaa_config(device: str):

    state = load_network_state()

    device_config = state['devices'].get(device)

    if device_config is None:
        return {"error": f"Device {device} not found"}
    
    aaa_config = device_config.get("aaa")

    if aaa_config is None:
        return {"error": f"AAA configuration not found on {device}"}

    return aaa_config

