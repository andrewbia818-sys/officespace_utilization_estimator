"""Utilization analysis and confidence scoring."""
from domain.assumptions import AnalysisAssumptions
from domain.errors import AnalysisError
from domain.models import ClientData, ProxyData, UtilData

VPN_REMOTE_TOLERANCE = 10.0
PEAK_LOGIN_TOLERANCE = 10.0


def check_proxy_consistency(proxy: ProxyData) -> tuple[str, ...]:
    """Warn when network proxies conflict with the occupancy estimate.

    VPN usage is an informational remote-activity signal rather than an input
    to the confidence score. It should still be roughly compatible with the
    remote share implied by the in-office estimate. Peak office-network usage
    should likewise not fall below the estimated minimum in-office occupancy.
    """
    warnings: list[str] = []

    expected_remote_share = max(0.0, 100.0 - proxy.in_office_min)
    if proxy.vpn_usage_percentage > expected_remote_share + VPN_REMOTE_TOLERANCE:
        warnings.append(
            "vpn_usage_percentage is higher than the remote share implied by "
            "the in-office estimate; verify that VPN counts exclude office "
            "connections."
        )

    if proxy.peak_login_percentage < proxy.in_office_min - PEAK_LOGIN_TOLERANCE:
        warnings.append(
            "peak_login_percentage is below the estimated minimum in-office "
            "occupancy; verify the office-network count or hybrid assumptions."
        )

    return tuple(warnings)


def analyze_proxy_features(
    client: ClientData,
    proxy: ProxyData,
    assumptions: AnalysisAssumptions,
) -> UtilData:
    # Guard against division by zero / negative occupancy, which would make the
    # sqft-per-employee estimates meaningless.
    if proxy.in_office_max <= 0:
        raise AnalysisError(
            "In-office maximum must be greater than 0; check travel, vacation, "
            "sick, and working-day assumptions."
        )
    if proxy.in_office_min <= 0:
        raise AnalysisError(
            "In-office minimum must be greater than 0; check hybrid-day and "
            "workday assumptions."
        )

    sqft_per_employee = round(client.sqft / client.employees, 2)

    estimated_min_sqft_per_employee = round(
        sqft_per_employee / (proxy.in_office_max / 100), 2
    )
    estimated_max_sqft_per_employee = round(
        sqft_per_employee / (proxy.in_office_min / 100), 2
    )

    in_office_average = (proxy.in_office_max + proxy.in_office_min) / 2
    peak_below_max = (
        proxy.peak_login_percentage < proxy.in_office_max
    )

    if (
        in_office_average < assumptions.high_confidence_office_average
        and peak_below_max
    ):
        confidence_measure_1 = "High"
    elif (
        in_office_average < assumptions.medium_confidence_office_average
        and peak_below_max
    ):
        confidence_measure_1 = "Medium"
    else:
        confidence_measure_1 = "Low"

    if (
        proxy.meeting_density > assumptions.high_confidence_meeting_density
        and confidence_measure_1 == "High"
    ):
        confidence_measure_2 = "High"
    elif (
        proxy.meeting_density > assumptions.high_confidence_meeting_density
        and confidence_measure_1 == "Medium"
    ):
        confidence_measure_2 = "Medium"
    else:
        confidence_measure_2 = "Low"

    return UtilData(
        sqft_per_employee=sqft_per_employee,
        estimated_min_sqft_per_employee=estimated_min_sqft_per_employee,
        estimated_max_sqft_per_employee=estimated_max_sqft_per_employee,
        confidence_measure_1=confidence_measure_1,
        confidence_measure_2=confidence_measure_2,
    )
