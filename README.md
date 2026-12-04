# officespace_utilization_estimator
A Python-based backend application that estimates office space utilization using indirect indicators such as hybrid work policies, employee absences, travel patterns, VPN usage, and meeting behavior.

The project uses simple math on organizational data and produce utilization estimates, and confidence scores, that can support workplace planning and real estate decision-making.

This project was developed as part of my Backend Development studies through Boot.dev.

---

## Background

Organizations often know which workspaces are assigned to employees, but frequently lack reliable information about how those spaces are actually used throughout the day.

Traditional utilization studies typically require:

* Physical occupancy sensors
* Manual observation studies
* Badge access monitoring
* Dedicated consulting engagements

These approaches can be costly, intrusive, and difficult to implement.

The goal of this project is to explore whether useful occupancy estimates can be generated using non-intrusive proxy data that many organizations already possess.

Examples of non-intrusive proxy data include:

* Employee leave statistics
* Business travel data
* Hybrid work policies
* VPN usage patterns
* Office login activity
* Meeting schedules

The output is intended to be directional and decision-supportive rather than a substitute for detailed occupancy measurement.

### Normalization of Client Data

A complication in this sort of analysis is that client input may be biased, inaccurate or incomplete. The application includes a structural normalization layer that canonicalizes field names, applies percentage formats, handles NYC rented square footage where a loss factor has been applied, and derives proxies only when an unambiguous source field is available. Values that cannot be derived unambiguously cause a clear validation error rather than a silent guess. Statistical bias correction and benchmark imputation remain future work.

---

## Features

* Normalizes raw client input into canonical, analysis-ready data
* Handles NYC rented square footage with a loss factor
* Validates organizational input data
* Calculates basic workplace metrics
* Uses simple math to estimate workspace utilization
* Produces:

  * Low-case utilization estimate
  * Most-likely utilization estimate
  * High-case utilization estimate
  * Confidence score
  * Key utilization patterns
* Outputs structured JSON results, including normalization warnings and derived proxy metrics
* Optionally includes input provenance for audit purposes
* Generates an executive interpretation using an LLM, with a deterministic fallback
* Configurable LLM provider (defaults to the DeepSeek API)
* Command-line interface with `--version`, `--output`, and `--audit`
* GitHub Actions CI with Ruff, Mypy, and coverage across Python 3.10–3.12

---

## Example Input

The client-facing contract is `data/sample_client_anonymized.json`:

```json
{
  "schema_version": "2.0",
  "organization_name": "Anonymized Client LLC",
  "percentage_format": "percent",
  "employees": 960,
  "area": {
    "basis": "rented",
    "rented_sqft": 152400,
    "loss_factor": 27
  },
  "vacation_days": 18,
  "sick_days": 6,
  "travel_days_per_year": 26,
  "avg_daily_vpn_users": 336,
  "peak_office_network_users": 528,
  "meeting_hours_per_week": 17.5,
  "remote_days_per_week": 2,
  "assumptions": {
    "working_days_per_year": 260,
    "hours_per_workday": 8,
    "workdays_per_week": 5,
    "target_sqft_per_employee": 100
  }
}
```

In this example, the rented area normalizes to `152,400 / 1.27 = 120,000`
usable sqft; travel days are converted to a travel percentage; average daily
VPN users and peak concurrent office-network users are converted to percentages
of headcount; and weekly meeting hours and remote days are converted to daily
hours and hybrid days.

The `assumptions` block is optional. Any subset of the values below may be
supplied per client; unspecified values come from the global defaults. Unknown
assumption keys are rejected so typos do not silently change the analysis.

---

## Example Output

```json
{
  "schema_version": "1.0",
  "organization_name": "Anonymized Client LLC",
  "sqft_per_employee": 125.0,
  "estimated_min_sqft_per_employee": 154.76,
  "estimated_max_sqft_per_employee": 306.6,
  "confidence_measure_1": "Medium",
  "confidence_measure_2": "Medium",
  "proxy_metrics": {
    "baseline_working": 90.77,
    "in_office_max": 80.77,
    "in_office_min": 40.77,
    "meeting_density": 43.75,
    "peak_login_percentage": 55,
    "vpn_usage_percentage": 35
  },
  "executive_interpretation": "Based on the analysis, Anonymized Client LLC allocates 125.00 sqft per employee. ...",
  "assumptions": {
    "working_days_per_year": 260,
    "hours_per_workday": 8,
    "workdays_per_week": 5,
    "target_sqft_per_employee": 100,
    "meeting_density_cap": 100,
    "high_confidence_office_average": 60,
    "medium_confidence_office_average": 70,
    "high_confidence_meeting_density": 30
  },
  "warnings": [
    "sqft derived from rented_sqft and loss_factor (152400 / 1.27 = 120000).",
    "travel_percentage derived from travel_days_per_year.",
    "vpn_usage_percentage derived from avg_daily_vpn_users.",
    "peak_login_percentage derived from peak_office_network_users.",
    "meeting_hours derived from meeting_hours_per_week.",
    "hybrid_days derived from remote_days_per_week."
  ]
}
```

The `proxy_metrics` block exposes the intermediate values used by the analysis.
Run with `--audit` to add a `provenance` object showing whether each canonical
field was provided or derived:

```bash
python3 main.py --no-llm --audit data/sample_client_anonymized.json
```

## Client Input Normalization

Normalization runs inside `run_estimation`, before semantic validation, so the
CLI, a future API, and any batch job all follow the same rules.

### Input fields

The primary client-facing fields use units that HR and IT teams already typically track:
days per employee per year, headcounts, and weekly hours. Direct percentages
remain available as advanced alternatives.

| Field | Meaning |
| --- | --- |
| `schema_version` | Required; currently `"2.0"` |
| `organization_name` | Organization name |
| `percentage_format` | `"percent"` (0–100) or `"fraction"` (0–1) for direct percentages and `area.loss_factor` |
| `employees` | Total headcount |
| `area` | Area block (see below); alternative to `sqft` |
| `sqft` | Usable square feet, if supplied directly |
| `vacation_days` / `sick_days` | Average days taken per employee per year |
| `travel_days_per_year` | Average travel days per employee per year; converted using `working_days_per_year` |
| `travel_percentage` | Advanced alternative to `travel_days_per_year` |
| `avg_daily_vpn_users` | Average daily unique employees using remote-access VPN from outside the office; converted using `employees` |
| `vpn_usage_percentage` | Advanced alternative to `avg_daily_vpn_users` |
| `peak_office_network_users` | Peak concurrent unique employees on office LAN or WiFi, de-duplicated across both; converted using `employees` |
| `peak_login_percentage` | Advanced alternative to `peak_office_network_users` |
| `meeting_hours_per_week` | Average meeting hours per employee per week; converted using `workdays_per_week` |
| `meeting_hours` | Advanced alternative to `meeting_hours_per_week` |
| `remote_days_per_week` | Average days per week actually worked remotely per employee |
| `hybrid_days` | Advanced alternative to `remote_days_per_week` |
| `assumptions` | Optional per-client assumption overrides |

Supplying both the direct and derived form of the same field is rejected as
ambiguous.

Count-based network inputs must represent **unique employees**, not devices,
sessions, visitors, or contractors. VPN counts should exclude connections that
originate inside the office. Office-network counts should not add LAN and WiFi
separately; use one de-duplicated figure. Each count must be less than or equal
to `employees`.

### Contract versioning

The input contract requires `schema_version`; the current version is `"2.0"`.
The result JSON carries its own output schema version, currently `"1.0"`.
Breaking input changes increment the input schema version.

### NYC area input

Use the `area` block instead of `sqft`.

If the client knows the usable area directly:

```json
{
  "area": { "basis": "usable", "usable_sqft": 120000 }
}
```

If the client has a rented (leased) square footage, set `basis` to `"rented"`
and provide the landlord's loss factor. In NYC commercial leases the loss
factor is commonly between `0` and `27` percent; a value of `0` means no loss
factor was applied.

```json
{
  "area": {
    "basis": "rented",
    "rented_sqft": 152400,
    "loss_factor": 27
  }
}
```

The normalizer computes:

```text
usable_sqft = rented_sqft / (1 + loss_factor)
```

With `percentage_format: "percent"`, `27` means 27%. With `"fraction"`, `0.27`
means 27%. A loss factor above the conventional NYC maximum of 27% is accepted
but emits a warning.

If the client already knows the actual usable area, they can provide
`actual_usable_sqft` instead of the loss factor:

```json
{
  "area": {
    "basis": "rented",
    "rented_sqft": 152400,
    "actual_usable_sqft": 120000
  }
}
```

If both the loss factor and actual sqft are provided, the actual value is used
and a warning is emitted when the two differ by more than 1%.

### Percentage format

`percentage_format` applies to `travel_percentage`, `vpn_usage_percentage`,
`peak_login_percentage`, and `area.loss_factor`. With `"percent"`, `10` means
10%. With `"fraction"`, `0.10` means 10%. Values are validated against the
selected format; a fraction value above `1` is rejected. Derived percentages
are always calculated internally as 0–100.

### Warnings and failures

The result JSON includes a `warnings` array for information such as derived
fields, applied loss factors, ignored unknown fields, and network-proxy
consistency checks. VPN usage is an informational remote-activity signal, not a
direct input to the confidence score, but it should be roughly compatible with
the remote share implied by the in-office estimate. Missing required fields,
ambiguous inputs, and malformed values raise an error and exit with a non-zero
status. Vacation, sick, and travel days must not exceed
`working_days_per_year`; that combination is rejected. The normalizer does not
impute missing values from benchmarks or silently clamp suspicious data.

## Canonical Fields

| Field | Meaning | Units |
| --- | --- | --- |
| ``organization_name`` | Name of the organization | string |
| ``employees`` | Total number of employees | count |
| ``sqft`` | Total usable office square footage | square feet |
| ``vacation_days`` | Average vacation days taken per employee per year | days/year |
| ``sick_days`` | Average sick days taken per employee per year | days/year |
| ``travel_percentage`` | Share of working days spent traveling, derived from average travel days | % (0–100) |
| ``vpn_usage_percentage`` | Share of employees using remote-access VPN, derived from average daily users | % (0–100) |
| ``peak_login_percentage`` | Share of employees on the office network at peak, derived from peak concurrent users | % (0–100) |
| ``meeting_hours`` | Average meeting hours per employee per workday | hours/day |
| ``hybrid_days`` | Average days per week actually worked remotely | days/week (0–workdays_per_week) |

### Analysis Assumptions

These can be set globally (defaults below) or overridden per client in the
input JSON's `assumptions` block.

| Field | Default | Meaning |
| --- | --- | --- |
| ``working_days_per_year`` | 260 | Working days used to convert leave into a working percentage; this should be net of holidays and other non-working days |
| ``hours_per_workday`` | 8 | Length of a workday used for meeting density |
| ``workdays_per_week`` | 5 | Denominator for hybrid remote days |
| ``target_sqft_per_employee`` | 100 | Threshold referenced in the narrative |
| ``meeting_density_cap`` | 100 | Maximum meeting density percentage |
| ``high_confidence_office_average`` | 60 | In-office average below which confidence can be High |
| ``medium_confidence_office_average`` | 70 | In-office average below which confidence can be Medium |
| ``high_confidence_meeting_density`` | 30 | Meeting density above which confidence can improve |

## Proxy Formulas

| Proxy Feature | Formula | Meaning |
| --- | --- | --- |
| ``baseline_working`` | ``100 × (1 − (vacation + sick) / working_days_per_year)`` | Employees working, percent |
| ``in_office_max`` | ``baseline_working − travel_percentage`` | Maximum employees physically present on a typical day, percent |
| ``in_office_min`` | ``in_office_max − 100 × (hybrid_days / workdays_per_week)`` | Minimum employees physically present on a typical day, percent |
| ``meeting_density`` | ``min(100 × meeting_hours / hours_per_workday, meeting_density_cap)`` | Meeting load relative to a workday, percent |
| ``peak_login_percentage`` | Client supplied | Sanity check on in-office estimates; also used in confidence scoring |
| ``vpn_usage_percentage`` | Client supplied | Informational remote-activity consistency check; not used in confidence scoring |


---

## Technology Stack

* Python 3 (standard library for the core estimator)
* DeepSeek API (OpenAI-compatible chat completions)
* Layered architecture (domain / application / infrastructure / presentation)
* JSON
* Object-Oriented Programming
* pytest, pytest-cov
* Ruff, Mypy
* GitHub Actions and pre-commit
* Git and GitHub

Planned future technologies include:

* FastAPI
* PostgreSQL
* ReportLab
* python-pptx
* Streamlit

---

## Installation

Clone the repository:

```bash
git clone https://github.com/YOUR_USERNAME/officespace-utilization-estimator.git
```

Navigate to the project directory:

```bash
cd officespace-utilization-estimator
```

The core estimator has no runtime dependencies beyond the Python standard
library. Install the project with development tooling:

```bash
pip install -e ".[dev]"
```

Alternatively install the same tooling from the requirements files:

```bash
pip install -r requirements-dev.txt
```

The optional `.env` loader is available as an extra:

```bash
pip install -e ".[dotenv]"
```

Copy the environment template and add your API key:

```bash
cp .env.example .env
# then edit .env and set LLM_API_KEY
```

Run the application against the client-facing anonymized sample:

```bash
python3 main.py data/sample_client_anonymized.json
```

The canonical regression fixture is kept with the tests:

```bash
python3 main.py tests/fixtures/sample_client.json
```

To run without any LLM calls, use the deterministic template:

```bash
python3 main.py --no-llm
```

When installed as a package, the same CLI is available as
`officespace-estimator`.

### CLI options

| Option | Meaning |
| --- | --- |
| `input_file` | Path to the client JSON file; defaults to the packaged anonymized sample |
| `--no-llm` | Skip the LLM and use the deterministic interpretation template |
| `-o`, `--output PATH` | Write the JSON result to a file instead of stdout |
| `--audit` | Include normalization provenance in the JSON output |
| `-v`, `--verbose` | Enable debug logging |
| `--version` | Print the installed version and exit |

Run the tests with coverage:

```bash
python3 -m pytest --cov --cov-report=term-missing
```

---

## LLM Configuration

The LLM is optional. When it is disabled, has no API key, or cannot be
reached, the application falls back to a deterministic interpretation, so
the core results are always produced. Invalid LLM environment values fall back
to safe defaults rather than preventing the estimator from running.

When the LLM is enabled, the organization name and the already-computed metrics
are sent to the configured provider to generate the narrative. Review that
provider's data-handling terms before using client data. Tests never make live
API calls.

All settings are environment variables (a local `.env` file is loaded
automatically if the optional `python-dotenv` package is installed):

| Variable | Default | Purpose |
| --- | --- | --- |
| `LLM_BASE_URL` | `https://api.deepseek.com` | OpenAI-compatible base URL |
| `LLM_MODEL` | `deepseek-flash` | Model name sent to the endpoint |
| `LLM_API_KEY` | _(none)_ | API key; `DEEPSEEK_API_KEY` is also accepted |
| `LLM_ENABLED` | `true` | Set to `false` to force the template |
| `LLM_TIMEOUT` | `30` | Request timeout in seconds |
| `LLM_MAX_RETRIES` | `2` | Retries for rate limits and server errors, from 0 to 10 |
| `LLM_MAX_TOKENS` | `300` | Maximum tokens in the generated interpretation, up to 4096 |

The defaults target the DeepSeek API. To use the paid OpenCode gateway
instead, set:

```bash
LLM_BASE_URL=https://opencode.ai/inference/openai/v1
LLM_MODEL=deepseek-v4.1-flash
```

The free OpenCode model (`deepseek-v4.1-flash-free`) is only usable inside
the OpenCode app and is not available to this standalone application.

---

## Project Structure

```text
officespace_utilization_estimator/

├── main.py
├── pyproject.toml
├── requirements.txt
├── requirements-dev.txt
├── .env.example
├── .pre-commit-config.yaml
├── LICENSE
├── .github/
│   └── workflows/
│       └── ci.yml
├── data/                    # packaged client-facing sample
│   ├── __init__.py
│   └── sample_client_anonymized.json
├── domain/                  # pure logic, no I/O
│   ├── assumptions.py
│   ├── models.py
│   ├── normalization.py     # raw input -> canonical ClientData
│   ├── proxies.py
│   ├── analysis.py
│   ├── validation.py
│   └── errors.py
├── application/             # use cases
│   ├── estimate.py          # run_estimation(data) -> EstimationResult
│   ├── narrative.py         # prompts and deterministic fallback
│   └── ports.py             # NarrativeGenerator protocol
├── infrastructure/          # adapters
│   ├── config.py
│   ├── parser.py
│   ├── llm_client.py
│   └── narrative.py         # LLM adapter and factory
├── presentation/            # CLI and serialization
│   ├── cli.py
│   └── output.py
└── tests/
    ├── fixtures/
    │   └── sample_client.json
    └── ...
```

## Architecture

The code is split into four layers:

* **`domain/`** — immutable models, analysis assumptions, input normalization,
  validation, proxy calculations, and confidence scoring. It performs no I/O
  and is reused by every entry point.
* **`application/`** — use cases. `run_estimation()` is the single pipeline
  entry point; it resolves assumptions, normalizes raw input, validates the
  result, and runs the analysis, so a future API, report generator, or batch
  job runs exactly the same calculations. Narrative generation is expressed as
  a `NarrativeGenerator` port so the application layer does not import a
  provider client.
* **`infrastructure/`** — adapters for operational configuration, JSON input,
  and the OpenAI-compatible LLM endpoint. `infrastructure/narrative.py`
  implements the application port, and the CLI composition root decides whether
  to inject it.
* **`presentation/`** — the CLI and pure JSON serialization. Logging goes to
  stderr; stdout contains only the result JSON.

This boundary is intentional: business assumptions and calculations stay
independent of the provider, the command line, and any future web framework.

---

## Development and CI

Run the same checks locally that CI runs:

```bash
ruff check .
mypy
python3 -m pytest --cov --cov-report=term-missing
```

Optional local hooks can be installed with:

```bash
pre-commit install
```

The GitHub Actions workflow in `.github/workflows/ci.yml` runs:

* Ruff and Mypy on Python 3.12
* Tests with coverage on Python 3.10, 3.11, and 3.12
* A minimum coverage threshold of 80%

---

## Learning Objectives

This project was built to practice:

* Backend software design
* Layered architecture and separation of concerns
* Object-oriented programming and immutable data models
* Data validation and configurable business assumptions
* JSON processing
* Error handling and logging
* LLM integration with a deterministic fallback
* Automated testing, linting, type checking, and coverage
* Continuous integration with GitHub Actions
* Git and GitHub workflows

---

## Future Enhancements

Planned improvements include:

### Phase 2

* Statistical bias correction and benchmark imputation for client input
* Financial impact modeling
* Scenario analysis
* Savings estimates

### Phase 3

* Automated report generation
* PowerPoint slide generation
* PDF export

### Phase 4

* Web-based interface
* Multi-client support
* Historical trend analysis

### Phase 5

* Complete AI-assisted Facilities Advisory Platform

---

## Disclaimer

The utilization estimates produced by this software are based on indirect indicators and AI-assisted inference. Results should be considered decision-support information rather than precise occupancy measurements.

Where major real estate or workplace transformation decisions are contemplated, additional analysis and validation may be appropriate.

---

## License

Released under the MIT License. See [`LICENSE`](LICENSE).

---

## Contributing

You are welcome to contribute. Feel free to fork the repository on GitHub and submit pull requests for any bug fixes, enhancements, or documentation improvements.
