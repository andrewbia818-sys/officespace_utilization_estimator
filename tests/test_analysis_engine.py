# test utilization analysis and confidence scoring
import pytest

from domain.analysis import analyze_proxy_features, check_proxy_consistency
from domain.assumptions import AnalysisAssumptions
from domain.errors import AnalysisError
from domain.models import ClientData, ProxyData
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


def test_analyze_proxy_features(sample_data):
    assumptions = AnalysisAssumptions.from_dict(sample_data.get("assumptions"))
    client = _client(sample_data)
    proxy = calculate_proxy_features(client, assumptions)

    util = analyze_proxy_features(client, proxy, assumptions)

    assert util.sqft_per_employee == pytest.approx(125.0)
    assert util.estimated_min_sqft_per_employee == pytest.approx(154.76)
    assert util.estimated_max_sqft_per_employee == pytest.approx(306.6)
    assert util.confidence_measure_1 == "Medium"
    assert util.confidence_measure_2 == "Medium"


def test_zero_occupancy_is_rejected(sample_data):
    assumptions = AnalysisAssumptions.from_dict(None)
    client = _client(sample_data)
    proxy = ProxyData(
        baseline_working=90.0,
        in_office_max=50.0,
        in_office_min=0.0,
        meeting_density=40.0,
        peak_login_percentage=55,
        vpn_usage_percentage=35,
    )

    with pytest.raises(AnalysisError, match="In-office minimum"):
        analyze_proxy_features(client, proxy, assumptions)


def test_consistent_network_proxies_produce_no_warnings(sample_data):
    assumptions = AnalysisAssumptions.from_dict(sample_data.get("assumptions"))
    client = _client(sample_data)
    proxy = calculate_proxy_features(client, assumptions)

    assert check_proxy_consistency(proxy) == ()


def test_vpn_above_expected_remote_share_warns(sample_data):
    assumptions = AnalysisAssumptions.from_dict(sample_data.get("assumptions"))
    client = _client(sample_data)
    proxy = calculate_proxy_features(client, assumptions)
    inconsistent = ProxyData(
        baseline_working=proxy.baseline_working,
        in_office_max=proxy.in_office_max,
        in_office_min=proxy.in_office_min,
        meeting_density=proxy.meeting_density,
        peak_login_percentage=proxy.peak_login_percentage,
        vpn_usage_percentage=80,
    )

    warnings = check_proxy_consistency(inconsistent)

    assert any("vpn_usage_percentage" in warning for warning in warnings)


def test_peak_login_below_minimum_occupancy_warns(sample_data):
    assumptions = AnalysisAssumptions.from_dict(sample_data.get("assumptions"))
    client = _client(sample_data)
    proxy = calculate_proxy_features(client, assumptions)
    inconsistent = ProxyData(
        baseline_working=proxy.baseline_working,
        in_office_max=proxy.in_office_max,
        in_office_min=proxy.in_office_min,
        meeting_density=proxy.meeting_density,
        peak_login_percentage=10,
        vpn_usage_percentage=proxy.vpn_usage_percentage,
    )

    warnings = check_proxy_consistency(inconsistent)

    assert any("peak_login_percentage" in warning for warning in warnings)
