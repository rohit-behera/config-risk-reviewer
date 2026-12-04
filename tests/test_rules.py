from risk_reviewer.rules import detect_telnet, detect_management_acl_removal, detect_weak_snmp_community, detect_tacacs_server_change
from risk_reviewer.schemas import RiskCategory


def test_detect_telnet_enabled():
    diff = "+ transport input telnet ssh"

    result = detect_telnet(diff)

    assert result is not None
    assert result.cited_lines == ["+ transport input telnet ssh"]


def test_ssh_only_is_not_flagged():
    diff = "+ transport input ssh"

    result = detect_telnet(diff)

    assert result is None


def test_transport_all_is_flagged():
    diff = "+ transport input all"

    result = detect_telnet(diff)

    assert result is not None


def test_telnet_disabled_is_not_flagged():
    diff = "+ no transport input telnet"

    result = detect_telnet(diff)

    assert result is None


def test_description_containing_telnet_is_not_flagged():
    diff = "+ description telnet access"

    result = detect_telnet(diff)

    assert result is None


def test_removed_telnet_is_not_flagged():
    diff = "- transport input telnet ssh"

    result = detect_telnet(diff)

    assert result is None


def test_detect_management_acl_removal():
    diff = "- ip access-group MGMT-ACL in"

    result = detect_management_acl_removal(diff)

    assert result is not None
    assert result.cited_lines == ["- ip access-group MGMT-ACL in"]


def test_user_acl_removal_not_flagged():
    diff = "- ip access-group USER-ACL in"

    result = detect_management_acl_removal(diff)

    assert result is None


def test_management_acl_addition_not_flagged():
    diff = "+ ip access-group MGMT-ACL in"

    result = detect_management_acl_removal(diff)

    assert result is None


def test_unrelated_command_not_flagged():
    diff = "- description management interface"

    result = detect_management_acl_removal(diff)

    assert result is None

def test_detect_private_snmp_rw():
    result = detect_weak_snmp_community(
        "+ snmp-server community private RW"
    )
    assert result is not None


def test_detect_private_snmp_ro():
    result = detect_weak_snmp_community(
        "+ snmp-server community private RO"
    )
    assert result is not None


def test_secure_community_not_flagged():
    result = detect_weak_snmp_community(
        "+ snmp-server community secureCommunity RW"
    )
    assert result is None


def test_removed_private_community_not_flagged():
    result = detect_weak_snmp_community(
        "- snmp-server community private RW"
    )
    assert result is None


def test_private123_not_flagged():
    result = detect_weak_snmp_community(
        "+ snmp-server community private123 RW"
    )
    assert result is None

def test_tacacs_server_address_change():
    diff = """ tacacs server TAC1
- address ipv4 10.50.0.10
+ address ipv4 10.50.0.20
"""
    finding = detect_tacacs_server_change(diff)

    assert finding is not None
    assert finding.category == RiskCategory.AAA
    assert finding.cited_lines == ["+ address ipv4 10.50.0.20"]


def test_tacacs_detector_ignores_interface_address():
    diff = """ interface GigabitEthernet0/1
- ip address 192.168.1.1 255.255.255.0
+ ip address 192.168.1.2 255.255.255.0
"""
    finding = detect_tacacs_server_change(diff)

    assert finding is None