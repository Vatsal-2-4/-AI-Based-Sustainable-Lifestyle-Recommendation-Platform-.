# Project datasets

## `actions.csv`

The catalogue contains curated actions based on public guidance from India's Mission LiFE initiative, with an energy-efficiency action linked to the Bureau of Energy Efficiency. It is a content dataset, not a set of measured user preferences. It intentionally does not contain fabricated kg CO2e savings.

| Field | Meaning |
|---|---|
| `action_id` | Stable ID used by the app, evaluation labels, and database |
| `category` | One of six lifestyle categories |
| `title`, `description` | Text displayed to the user and included in the item document |
| `match_terms` | Related words and habits that help TF-IDF match a profile to an action |
| `eligibility` | Rule key for removing actions that cannot apply to a profile |
| `impact_tier` | Qualitative catalogue priority (low/medium/high), not a numeric saving |
| `cost_tier` | Approximate implementation-cost tier used for tie-breaking |
| `difficulty` | Relative effort, 1 (easiest) to 5 (hardest) |
| `source_name`, `source_url` | Guidance reference for the action |

## `emission_factors.csv` and `food_emission_factors.csv`

These files contain factor values and source/version/scope metadata used by the calculator. Electricity uses CEA FY 2023-24. Transport uses IPCC default combustion factors with default net calorific values and fuel densities. Food uses global mean product factors from Poore and Nemecek, processed by Our World in Data. These factors have different boundaries and food is not India-specific. Water and waste currently have no CO2e factors in the calculator; their annual physical quantities are shown separately. The recommendation model does not use these emission factors.

## `evaluation_profiles.csv`

Small, manually labeled test scenarios. `expected_action_ids` lists catalogue actions considered relevant by the project team for that scenario. These labels are useful for a reproducible classroom evaluation, but they are not user-study ground truth. Add scenarios and review labels with evaluators before drawing broad conclusions.

The expanded set contains 20 profiles. In 12 profiles, `unsuitable_action_ids` marks explicit mismatches. Empty labels indicate that the suitability audit has no label for that profile. Empty availability fields represent unknown prerequisites. The `scenario_notes` field documents additional context used to judge actions, such as already having LED lighting. The rankers receive only the structured profile fields. The evaluator separately reports unknown prerequisites and repeated action themes.

The two explicit transit scenarios use the same scoring pipeline as the app. They label carpooling, errand planning, and efficient driving as relevant to private vehicle users. The short-trip scenario also labels walking or cycling as relevant. The scenario without practical public transport excludes the bus/metro suggestion.

## Validate an update before replacing the bundled CSVs

Run `python -m backend.services.factor_catalogue --energy path/to/emission_factors.csv --food path/to/food_emission_factors.csv`. The command rejects files with missing fields or IDs, invalid values or units, or missing source metadata. It prints the version for a valid pair. The app applies the same validation before calculating from the bundled files.

Changing a factor or its documented metadata creates a new version. Reordering rows leaves the version stable. Saving an estimate archives that full version in SQLite. Dashboard → Estimate history shows the versions recorded on this installation. Older estimates retain their original version labels and saved factor details.

## Candidate data for future categories

| Category | Candidate source | Inputs and decision |
|---|---|---|
| Public transport | [India GHG Program transport factors](https://indiaghgp.org/transport-emission-factors) | Collect passenger distance by mode. Review the age, mode definitions, occupancy assumptions, and boundary of each factor before use. Keep passenger travel separate from direct private fuel combustion. |
| Household fuel | [IPCC energy inventory guidance](https://www.ipcc-nggip.iges.or.jp/guidelines/2006gl/vol2) | Collect fuel type and consumed mass or energy, with a clear household allocation. Select the residential combustion method and document which gases are included before adding a result. |
| Water and wastewater | [IPCC waste guidance](https://www.ipcc-nggip.iges.or.jp/guidelines/2006gl/vol5) | The IPCC wastewater methodology addresses treatment and discharge. Household water volume alone does not identify the utility energy or the treatment pathway. Retain the volume indicator until local data is available. |
| Solid waste | [IPCC waste guidance](https://www.ipcc-nggip.iges.or.jp/guidelines/2006gl/vol5) | Require waste material and locally supported treatment route. Retain the mass indicator while those inputs and factors are unavailable. |
| Regional electricity | [CEA baseline database](https://cea.nic.in/cdm-co2-baseline-database/) | Keep the bundled national factor until an applicable regional consumption factor with documented geography, year, and boundary has been reviewed. Adding a regional factor requires a new version for history comparisons. |
