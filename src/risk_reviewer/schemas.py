from enum import Enum
from pydantic import Field, BaseModel


class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"

class RiskCategory(str, Enum):
    MGMT_PLANE = "management_plane_exposure"
    ROUTING = "routing_protocol_change"
    ROUTE_FILTER = "route_filtering_loosened"
    INTERFACE = "interface_change"
    AAA = "authentication_change"
    HYGIENE = "security_hygiene"
    L2 = "layer2_change"
    BENIGN = "benign"
    INFRA_SERVICES = "infrastructure_services_change"

class Action(str, Enum):
    APPROVE = "approve"
    REVIEW = "review"
    BLOCK = "block"

class ConfigDiff(BaseModel):
    device: str
    diff: str = Field(description="Unified diff: lines start with + or -")

class Finding(BaseModel):
    category: RiskCategory
    risk: RiskLevel
    cited_lines: list[str] = Field(description="Exact diff lines that support this finding")
    explanation: str

class ReviewResult(BaseModel):
    risk: RiskLevel
    findings: list[Finding]
    action: Action

class DatasetEntry(BaseModel):
    id: str
    device: str
    diff: str
    expected_risk: RiskLevel
    expected_categories: list[RiskCategory]
    expected_action: Action
    notes: str

class VerificationResult(BaseModel):
    passed: bool
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)