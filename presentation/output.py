"""Pure serialization of an estimation result for external consumers."""
from domain.models import EstimationResult

OUTPUT_SCHEMA_VERSION = "1.0"


def build_output(result: EstimationResult) -> dict:
    util = result.util_data
    return {
        "schema_version": OUTPUT_SCHEMA_VERSION,
        "organization_name": result.client_data.organization_name,
        "sqft_per_employee": util.sqft_per_employee,
        "estimated_min_sqft_per_employee": util.estimated_min_sqft_per_employee,
        "estimated_max_sqft_per_employee": util.estimated_max_sqft_per_employee,
        "confidence_measure_1": util.confidence_measure_1,
        "confidence_measure_2": util.confidence_measure_2,
        "executive_interpretation": result.executive_interpretation,
        "assumptions": result.assumptions.to_dict(),
        "warnings": list(result.warnings),
    }
