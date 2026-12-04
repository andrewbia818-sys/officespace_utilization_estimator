"""Domain data models.

All models are immutable so a completed estimate cannot be altered accidentally
on its way to a report, API response, or database record.
"""
from dataclasses import dataclass, field

from domain.assumptions import AnalysisAssumptions


@dataclass(frozen=True)
class ClientData:
    organization_name: str
    employees: int
    sqft: float
    vacation_days: float
    sick_days: float
    travel_percentage: float
    vpn_usage_percentage: float
    peak_login_percentage: float
    meeting_hours: float
    hybrid_days: float


@dataclass(frozen=True)
class ProxyData:
    baseline_working: float
    in_office_max: float
    in_office_min: float
    meeting_density: float
    peak_login_percentage: float
    vpn_usage_percentage: float


@dataclass(frozen=True)
class UtilData:
    sqft_per_employee: float
    estimated_min_sqft_per_employee: float
    estimated_max_sqft_per_employee: float
    confidence_measure_1: str
    confidence_measure_2: str


@dataclass(frozen=True)
class NormalizationResult:
    client_data: ClientData
    warnings: tuple[str, ...] = ()
    provenance: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class EstimationResult:
    client_data: ClientData
    proxy_data: ProxyData
    util_data: UtilData
    assumptions: AnalysisAssumptions
    executive_interpretation: str
    warnings: tuple[str, ...] = ()
    provenance: dict[str, str] = field(default_factory=dict)
