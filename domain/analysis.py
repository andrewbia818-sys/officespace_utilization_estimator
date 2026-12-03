"""Utilization analysis and confidence scoring."""
from domain.assumptions import AnalysisAssumptions
from domain.errors import AnalysisError
from domain.models import ClientData, ProxyData, UtilData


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
