"""Pure serialization of an estimation result for external consumers."""
from domain.models import EstimationResult

OUTPUT_SCHEMA_VERSION = "1.0"


def build_output(
    result: EstimationResult,
    include_provenance: bool = False,
) -> dict:
    util = result.util_data
    proxy = result.proxy_data

    output = {
        "schema_version": OUTPUT_SCHEMA_VERSION,
        "organization_name": result.client_data.organization_name,
        "sqft_per_employee": util.sqft_per_employee,
        "estimated_min_sqft_per_employee": util.estimated_min_sqft_per_employee,
        "estimated_max_sqft_per_employee": util.estimated_max_sqft_per_employee,
        "confidence_measure_1": util.confidence_measure_1,
        "confidence_measure_2": util.confidence_measure_2,
        "proxy_metrics": {
            "baseline_working": proxy.baseline_working,
            "in_office_max": proxy.in_office_max,
            "in_office_min": proxy.in_office_min,
            "meeting_density": proxy.meeting_density,
            "peak_login_percentage": proxy.peak_login_percentage,
            "vpn_usage_percentage": proxy.vpn_usage_percentage,
        },
        "executive_interpretation": result.executive_interpretation,
        "assumptions": result.assumptions.to_dict(),
        "warnings": list(result.warnings),
    }

    if include_provenance:
        output["provenance"] = dict(result.provenance)

    return output
