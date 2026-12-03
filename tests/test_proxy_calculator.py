# test proxy feature calculations
import pytest

from domain.assumptions import AnalysisAssumptions
from domain.models import ClientData
from domain.proxies import calculate_proxy_features


def _client(sample_data):
    return ClientData(
        organization_name=sample_data["organization_name"],
        employees=sample_data["employees"],
        sqft=sample_data["sqft"],
        vacation_days=sample_data["vacation_days"],
        sick_days=sample_data["sick_days"],
        travel_percentage=sample_data["travel_percentage"],
        vpn_usage_percentage=sample_data["vpn_usage_percentage"],
        peak_login_percentage=sample_data["peak_login_percentage"],
        meeting_hours=sample_data["meeting_hours"],
        hybrid_days=sample_data["hybrid_days"],
    )


def test_calculate_proxy_features(sample_data):
    assumptions = AnalysisAssumptions.from_dict(sample_data.get("assumptions"))

    proxy = calculate_proxy_features(_client(sample_data), assumptions)

    assert proxy.baseline_working == pytest.approx(90.77)
    assert proxy.in_office_max == pytest.approx(80.77)
    assert proxy.in_office_min == pytest.approx(40.77)
    assert proxy.meeting_density == pytest.approx(43.75)
    assert proxy.vpn_usage_percentage == 35
    assert proxy.peak_login_percentage == 55


def test_meeting_density_is_capped(sample_data):
    assumptions = AnalysisAssumptions.from_dict({"hours_per_workday": 8})
    client = _client({**sample_data, "meeting_hours": 40})

    proxy = calculate_proxy_features(client, assumptions)

    assert proxy.meeting_density == 100
