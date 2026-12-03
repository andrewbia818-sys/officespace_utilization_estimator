# officespace_utilization_estimator
A Python-based backend application that estimates office space utilization using indirect indicators such as hybrid work policies, employee absences, travel patterns, VPN usage, and meeting behavior.

The project uses simple math on organizational data and produce utilization estimates, and confidence scores, that can support workplace planning and real estate decision-making.

This project was developed as part of my Backend Development studies through Boot.dev and serves as the first building block of a larger AI-assisted Facilities and Real Estate Advisory platform.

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

Examples include:

* Employee leave statistics
* Business travel data
* Hybrid work policies
* VPN usage patterns
* Office login activity
* Meeting schedules

The output is intended to be directional and decision-supportive rather than a substitute for detailed occupancy measurement.

Normalization of Client Data

A further complication in this sort of analysis is that the required proxy will likely have to be derived from client input. Also client input may be biased and incomplete requiring the data to be normalized. A further refinement of this project will be to refine the normalization process that converts input data from the client to the set of proxy data. This will be an additional layer in the overall architecture of the solution but is out of scope of this project.

---

## Features

* Validates organizational input data
* Calculates basic workplace metrics
* Uses simple math to estimate workspace utilization
* Produces:

  * Low-case utilization estimate
  * Most-likely utilization estimate
  * High-case utilization estimate
  * Confidence score
  * Key utilization patterns
* Outputs structured JSON results
* Generates an executive interpretation using an LLM, with a deterministic fallback
* Configurable LLM provider (defaults to the DeepSeek API)
* Command-line interface

---

## Example Input

```json
{
  "organization_name": "Dewey Cheatem & Howe LLP",
  "employees": 960,
  "sqft": 120000,
  "vacation_days": 18,
  "sick_days": 6,
  "travel_percentage": 10,
  "vpn_usage_percentage": 35,
  "peak_login_percentage": 55,
  "meeting_hours": 3.5,
  "hybrid_days": 2,
  "assumptions": {
    "working_days_per_year": 260,
    "hours_per_workday": 8,
    "workdays_per_week": 5,
    "target_sqft_per_employee": 100
  }
}
```

The `assumptions` block is optional. Any subset of the values below may be
supplied per client; unspecified values come from the global defaults. Unknown
keys are rejected so typos do not silently change the analysis.

---

## Example Output

```json
{
  "organization_name": "Dewey Cheatem & Howe LLP",
  "sqft_per_employee": 125.0,
  "estimated_min_sqft_per_employee": 154.76,
  "estimated_max_sqft_per_employee": 306.6,
  "confidence_measure_1": "Medium",
  "confidence_measure_2": "Medium",
  "executive_interpretation": "Based on the analysis, Dewey Cheatem & Howe LLP allocates 125.00 sqft per employee. However, because of systemic absences the effective sqft per employee is between 154.76 and 306.60 sqft. ...",
  "assumptions": {
    "working_days_per_year": 260,
    "hours_per_workday": 8,
    "workdays_per_week": 5,
    "target_sqft_per_employee": 100,
    "meeting_density_cap": 100,
    "high_confidence_office_average": 60,
    "medium_confidence_office_average": 70,
    "high_confidence_meeting_density": 30
  }
}
```
## Units
```
| Field | Meaning | Units |
| --- | --- | --- |
| ``organization_name`` | Name of the organization | string |
| ``employees`` | Total number of employees | count |
| ``sqft`` | Total usable office square footage | square feet |
| ``vacation_days`` | Paid vacation days per employee per year | days/year |
| ``sick_days`` | Sick days per employee per year | days/year |
| ``travel_percentage`` | Percent of employees traveling on a typical day | % (0–100) |
| ``vpn_usage_percentage`` | Percent of employees working remotely via VPN | % (0–100) |
| ``peak_login_percentage`` | Percent of employees logged in during peak hours | % (0–100) |
| ``meeting_hours`` | Average meeting hours per employee per workday | hours/day |
| ``hybrid_days`` | Number of days per week employees may work remotely | days/week (0–workdays_per_week) |

### Analysis Assumptions

These can be set globally (defaults below) or overridden per client in the
input JSON's `assumptions` block.

| Field | Default | Meaning |
| --- | --- | --- |
| ``working_days_per_year`` | 260 | Working days used to convert leave into a working percentage |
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
| ``peak_login_percentage`` | Client supplied | Sanity check on in-office estimates |
| ``vpn_usage_percentage`` | Client supplied | Sanity check on remote activity |


---

## Technology Stack

* Python 3 (standard library for the core estimator)
* DeepSeek API (OpenAI-compatible chat completions)
* Layered architecture (domain / application / infrastructure / presentation)
* JSON
* Object-Oriented Programming
* pytest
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

Install dependencies (runtime + test tooling):

```bash
pip install -r requirements-dev.txt
```

Alternatively install the project as a package:

```bash
pip install -e ".[dev]"
```

Copy the environment template and add your API key:

```bash
cp .env.example .env
# then edit .env and set LLM_API_KEY
```

Run the application:

```bash
python3 main.py data/sample_client.json
```

To run without any LLM calls, use the deterministic template:

```bash
python3 main.py --no-llm
```

Use `-v` for debug logging. When installed as a package, the same CLI is
available as `officespace-estimator`.

Run the tests:

```bash
python3 -m pytest
```

---

## LLM Configuration

The LLM is optional. When it is disabled, has no API key, or cannot be
reached, the application falls back to a deterministic interpretation, so
the core results are always produced.

All settings are environment variables (a local `.env` file is loaded
automatically if `python-dotenv` is installed):

| Variable | Default | Purpose |
| --- | --- | --- |
| `LLM_BASE_URL` | `https://api.deepseek.com` | OpenAI-compatible base URL |
| `LLM_MODEL` | `deepseek-flash` | Model name sent to the endpoint |
| `LLM_API_KEY` | _(none)_ | API key; `DEEPSEEK_API_KEY` is also accepted |
| `LLM_ENABLED` | `true` | Set to `false` to force the template |
| `LLM_TIMEOUT` | `30` | Request timeout in seconds |
| `LLM_MAX_RETRIES` | `2` | Retries for rate limits and server errors |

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
├── data/
│   └── sample_client.json
├── domain/                  # pure logic, no I/O
│   ├── assumptions.py
│   ├── models.py
│   ├── proxies.py
│   ├── analysis.py
│   ├── validation.py
│   └── errors.py
├── application/             # use cases
│   ├── estimate.py          # run_estimation(data) -> EstimationResult
│   └── narrative.py         # LLM or deterministic interpretation
├── infrastructure/          # adapters
│   ├── config.py
│   ├── parser.py
│   └── llm_client.py
├── presentation/            # CLI and serialization
│   ├── cli.py
│   └── output.py
└── tests/
```

## Architecture

The code is split into four layers:

* **`domain/`** — immutable models, analysis assumptions, validation, proxy
  calculations, and confidence scoring. It performs no I/O and is reused by
  every entry point.
* **`application/`** — use cases. `run_estimation()` is the single pipeline
  entry point, so a future API, report generator, or batch job runs exactly the
  same calculations.
* **`infrastructure/`** — adapters for operational configuration, JSON input,
  and the OpenAI-compatible LLM endpoint.
* **`presentation/`** — the CLI and pure JSON serialization. Logging goes to
  stderr; stdout contains only the result JSON.

This boundary is intentional: business assumptions and calculations stay
independent of the provider, the command line, and any future web framework.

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
* Automated testing
* Git and GitHub workflows

---

## Future Enhancements

Planned improvements include:

### Phase 2

* Client input data normalization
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

## Author

Andrew Nye

Former Chief of Facilities Management, United Nations Headquarters

BSc Electrical & Electronic Engineer (University of Nottingham)

MBA (Open University)
