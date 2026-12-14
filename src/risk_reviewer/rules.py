from risk_reviewer.schemas import (
    Finding,
    RiskCategory,
    RiskLevel,
    Action,
    ReviewResult,
)

def detect_telnet(diff: str) -> Finding | None:
    lines = diff.splitlines()

    for line in lines:
        if not line.startswith('+') or line.startswith('+++'):
            continue

        command = line[1:].strip().lower()
        parts = command.split()

        if parts and parts[0] == "no":
            continue

        if (
            len(parts) >= 3
            and parts[0] == "transport"
            and parts[1] == "input"
            and ("telnet" in parts[2:] or "all" in parts[2:])
        ):
            return Finding(
                category=RiskCategory.MGMT_PLANE,
                cited_lines=[line],
                risk = RiskLevel.HIGH,
                explanation="Telnet is insecure because it doesn't encrypt the management session."
            )

    return None


def detect_management_acl_removal(diff: str) -> Finding | None:
    lines = diff.splitlines()

    for line in lines:
        if not line.startswith('-') or line.startswith('---'):
            continue

        command = line[1:].strip().lower()
        parts = command.split()

        if (
            len(parts) >= 3
            and parts[0] == "ip"
            and parts[1] == "access-group"
            and any("mgmt" in part for part in parts[2:])
        ):
            return Finding(
                category=RiskCategory.MGMT_PLANE,
                cited_lines=[line],
                risk = RiskLevel.HIGH,
                explanation="Removing a management ACL may expose management services."
            )

    return None

def detect_weak_snmp_community(diff: str) -> Finding | None:
    lines = diff.splitlines()

    for line in lines:
        if not line.startswith('+') or line.startswith('+++'):
            continue

        command = line[1:].strip().lower()
        parts = command.split()

        if parts and parts[0] == "no":
            continue

        if (
            len(parts) >= 4
            and parts[0] == "snmp-server"
            and parts[1] == "community"
            and parts[2] == "private"
        ):
            return Finding(
                category=RiskCategory.MGMT_PLANE,
                cited_lines=[line],
                risk = RiskLevel.HIGH,
                explanation=(
                    "A weak, commonly known SNMP community string "
                    "is introduced. Access mode: " + parts[3].upper()
                )
            )
        
    return None

def detect_local_auth_fallback_removal(diff: str) -> Finding | None:
    lines = diff.splitlines()

    for line in lines:
        if not line.startswith("-") or line.startswith("---"):
            continue

        command = line[1:].strip().lower()
        parts = command.split()

        if (
            len(parts) >= 5
            and parts[:3] == ["aaa", "authentication", "login"]
            and "tacacs+" in parts
            and "local" in parts
        ):
            return Finding(
                category=RiskCategory.AAA,
                cited_lines=[line],
                risk = RiskLevel.HIGH,
                explanation=(
                    "The local authentication fallback is removed. "
                    "Administrators may lose access if the TACACS server is unavailable."
                ),
            )

    return None


def detect_bgp_neighbor_addition(diff: str) -> Finding | None:
    lines = diff.splitlines()

    for line in lines:
        if not line.startswith("+") or line.startswith("+++"):
            continue

        command = line[1:].strip().lower()
        parts = command.split()

        if (
            len(parts) >= 4
            and parts[0] == "neighbor"
            and parts[2] == "remote-as"
        ):
            return Finding(
                category=RiskCategory.ROUTING,
                cited_lines=[line],
                risk = RiskLevel.MEDIUM,
                explanation=(
                    "A new BGP neighbor is configured. "
                    "Verify inbound and outbound prefix filtering before deployment."
                ),
            )

    return None

def detect_prefix_list_removal(diff: str) -> Finding | None:
    lines = diff.splitlines()

    for line in lines:
        if not line.startswith("-") or line.startswith("---"):
            continue

        parts = line[1:].strip().lower().split()

        if len(parts) < 4:
            continue

        if parts[:2] != ["ip", "prefix-list"]:
            continue

        list_name = parts[2]

        # Is the same prefix-list referenced in unchanged context?
        referenced = any(
            not current.startswith(("+", "-"))
            and "prefix-list" in current.lower().split()
            and list_name in current.lower().split()
            for current in lines
        )

        # Was a replacement entry added for this prefix-list?
        replacement_added = any(
            current.startswith("+")
            and not current.startswith("+++")
            and (
                lambda tokens: (
                    len(tokens) >= 3
                    and tokens[:2] == ["ip", "prefix-list"]
                    and tokens[2] == list_name
                )
            )(current[1:].strip().lower().split())
            for current in lines
        )

        if referenced and not replacement_added:
            return Finding(
                category=RiskCategory.ROUTE_FILTER,
                cited_lines=[line],
                risk = RiskLevel.MEDIUM,
                explanation=(
                    "A referenced prefix-list entry is removed. "
                    "Verify the resulting routing policy and filtering behaviour."
                ),
            )

    return None

def detect_routing_change(diff: str) -> Finding | None:
    patterns = [
        "router bgp",
        "router ospf",
        "ip route ",
        "ip ospf "
    ]

    for line in diff.splitlines():
        if not line.startswith("+") or line.startswith("+++"):
            continue

        command = line[1:].strip().lower()

        if any(pattern in command for pattern in patterns):
            return Finding(
                category=RiskCategory.ROUTING,
                cited_lines=[line],
                risk = RiskLevel.MEDIUM,
                explanation=(
                    "Routing configuration changed. "
                    "Verify reachability and routing policy impact."
                ),
            )

    return None

def detect_stp_priority_change(diff: str) -> Finding | None:
    for line in diff.splitlines():
        if not line.startswith("+") or line.startswith("+++"):
            continue

        command = line[1:].strip().lower()

        if "spanning-tree vlan" in command and "priority" in command:
            return Finding(
                category=RiskCategory.L2,
                cited_lines=[line],
                risk = RiskLevel.HIGH,
                explanation=(
                    "Spanning Tree priority changed. "
                    "Verify the intended root bridge placement and Layer 2 topology."
                ),
            )

    return None

def detect_trunk_vlan_expansion(diff: str) -> Finding | None:
    for line in diff.splitlines():
        if not line.startswith("+") or line.startswith("+++"):
            continue

        command = line[1:].strip().lower()

        if "switchport trunk allowed vlan" in command:
            return Finding(
                category=RiskCategory.L2,
                cited_lines=[line],
                risk = RiskLevel.MEDIUM,
                explanation=(
                    "Trunk allowed VLAN configuration changed. "
                    "Verify that newly permitted VLANs are intended."
                ),
            )

    return None

def detect_interface_mtu_change(diff: str) -> Finding | None:
    for line in diff.splitlines():
        if not line.startswith("+") or line.startswith("+++"):
            continue

        command = line[1:].strip().lower()
        parts = command.split()

        if len(parts) >= 2 and parts[0] == "mtu":
            return Finding(
                category=RiskCategory.INTERFACE,
                cited_lines=[line],
                risk = RiskLevel.MEDIUM,
                explanation=(
                    "Interface MTU changed. "
                    "Verify compatibility with connected devices and network paths."
                ),
            )

    return None

def detect_weak_enable_secret(diff: str) -> Finding | None:
    for line in diff.splitlines():
        if not line.startswith("+") or line.startswith("+++"):
            continue

        command = line[1:].strip().lower()
        parts = command.split()

        if (
            len(parts) >= 3
            and parts[0] == "enable"
            and parts[1] == "password"
        ):
            return Finding(
                category=RiskCategory.HYGIENE,
                cited_lines=[line],
                risk = RiskLevel.HIGH,
                explanation=(
                    "A plaintext enable password is introduced. "
                    "Use an appropriate protected secret mechanism."
                ),
            )

    return None

def detect_infrastructure_service_change(diff: str) -> Finding | None:
    patterns = ["ntp server", "logging host", "logging buffered"]

    for line in diff.splitlines():
        if not line.startswith("+") or line.startswith("+++"):
            continue

        command = line[1:].strip().lower()

        if any(pattern in command for pattern in patterns):

            # Adding a syslog destination is an additive, low-impact change.
            if command.startswith("logging host "):
                risk = RiskLevel.LOW
                explanation = (
                    "A syslog destination is being added. "
                    "This is an additive logging configuration change."
                )
            else:
                risk = RiskLevel.MEDIUM
                explanation = (
                    "An infrastructure service configuration changed. "
                    "Verify the service endpoint and operational impact."
                )

            return Finding(
                category=RiskCategory.INFRA_SERVICES,
                cited_lines=[line],
                risk=risk,
                explanation=explanation,
            )

    return None


def detect_tacacs_server_change(diff: str) -> Finding | None:
    in_tacacs_section = False
    removed_ip = None
    added_ip = None
    added_line = None

    for line in diff.splitlines():
        if line.startswith(("---", "+++")):
            continue

        marker = line[0] if line and line[0] in " +-" else " "

        content = line[1:].strip() if marker in " +-" else line.strip()
        command = content.lower()

        if command.startswith("tacacs server "):
            in_tacacs_section = True
            continue

        if command.startswith(("interface ", "router ", "line ", "vlan ")):
            in_tacacs_section = False

        if in_tacacs_section and command.startswith("address ipv4 "):
            parts = command.split()

            if len(parts) < 3:
                continue

            if marker == "-":
                removed_ip = parts[2]

            elif marker == "+":
                added_ip = parts[2]
                added_line = line

    if removed_ip and added_ip and removed_ip != added_ip:
        return Finding(
            category=RiskCategory.AAA,
            cited_lines=[added_line],
            risk = RiskLevel.MEDIUM,
            explanation=(
                "TACACS server IP address changed. "
                "Verify server reachability and authentication before deployment."
            ),
        )

    return None


def run_all_rules(diff: str) -> list[Finding]:
    detectors = [
        detect_telnet,
        detect_management_acl_removal,
        detect_weak_snmp_community,
        detect_local_auth_fallback_removal,
        detect_bgp_neighbor_addition,
        detect_prefix_list_removal,
        detect_routing_change,
        detect_stp_priority_change,
        detect_trunk_vlan_expansion,
        detect_interface_mtu_change,
        detect_weak_enable_secret,
        detect_infrastructure_service_change,
        detect_tacacs_server_change
    ]

    findings = []

    for detector in detectors:
        finding = detector(diff)

        if finding is not None:
            findings.append(finding)

    return findings

def aggregate_all_findings(findings: list[Finding]) -> ReviewResult:
    if not findings:
        return ReviewResult(
            risk=RiskLevel.LOW,
            findings=[],
            action=Action.APPROVE,
        )
    
    risk_priority = {
        RiskLevel.LOW: 1,
        RiskLevel.MEDIUM: 2,
        RiskLevel.HIGH: 3,
    }

    highest_risk = max(
        findings,
        key= lambda finding: risk_priority[finding.risk]
    ).risk

    action_mapping = {
        RiskLevel.LOW: Action.APPROVE,
        RiskLevel.MEDIUM: Action.REVIEW,
        RiskLevel.HIGH: Action.BLOCK,
    }

    return ReviewResult(
        risk=highest_risk,
        findings=findings,
        action=action_mapping[highest_risk],
    )

def review_config(diff: str) -> ReviewResult:
    findings = run_all_rules(diff)
    result = aggregate_all_findings(findings=findings)

    return result