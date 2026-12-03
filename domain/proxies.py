"""Proxy feature calculations derived from client data."""
from domain.assumptions import AnalysisAssumptions
from domain.models import ClientData, ProxyData


def calculate_proxy_features(
    client: ClientData, assumptions: AnalysisAssumptions
) -> ProxyData:
    baseline_working = 100 * (
        1
        - (client.vacation_days + client.sick_days)
        / assumptions.working_days_per_year
    )

    in_office_max = baseline_working - client.travel_percentage
    in_office_min = in_office_max - 100 * (
        client.hybrid_days / assumptions.workdays_per_week
    )

    meeting_density = 100 * (
        client.meeting_hours / assumptions.hours_per_workday
    )
    meeting_density = min(meeting_density, assumptions.meeting_density_cap)

    return ProxyData(
        baseline_working=round(baseline_working, 2),
        in_office_max=round(in_office_max, 2),
        in_office_min=round(in_office_min, 2),
        meeting_density=round(meeting_density, 2),
        peak_login_percentage=client.peak_login_percentage,
        vpn_usage_percentage=client.vpn_usage_percentage,
    )
