# Product Requirements Document

## AI-Based Sustainable Lifestyle Recommendation Platform

**Document purpose:** A practical improvement plan based on the current repository, not a description of features that are already complete.

**Product:** Evergreen, a local Streamlit prototype for exploring selected lifestyle emissions, practical sustainability actions, and personal goal tracking.

**Primary audience:** Indian college students and households interested in understanding everyday sustainability choices. Project evaluators and maintainers are secondary users.

**Delivery constraint:** Keep the near-term work achievable for a B.Tech mini-project. Prioritize a coherent, well-evaluated core before adding categories, integrations, or generative AI.

## 1. Product summary

Evergreen connects a lifestyle profile with a partial annualized footprint estimate, a transparent list of suggested actions, and saved goals. It uses a Streamlit interface, Python services, CSV factor and action catalogues, and a local SQLite database.

The next version should make the journey from profile to estimate to action feel connected, help users understand what an estimate does and does not cover, and make saved goals easier to follow. It should strengthen the quality and evaluation of recommendations without claiming that profile relevance proves environmental impact.

## 2. Current product state

This baseline was reviewed against the application code and README. It separates existing functionality from work that remains.

| Area | Already implemented | Improvement opportunity |
|---|---|---|
| Navigation and onboarding | Streamlit pages for Home, account access, Questionnaire, Dashboard, Carbon footprint, Recommendations, Progress, and Profile; Home offers a context-aware next step | Confirm that first-time users understand the order and can resume after leaving a step; review layouts on narrow screens and with a keyboard |
| Accounts and privacy controls | Local SQLite accounts, password hashing, sign-out, account deletion, JSON export, account-only SQLite backup, previewable restores, and confirmed demo reset | Account recovery remains unavailable. Explain local storage before collecting real study data. |
| Lifestyle profile | Saves commute, diet, housing, budget, energy, waste, shopping, water-use preferences, and availability constraints | Make unknown answers and optional fields clear; avoid asking users for the same information twice |
| Footprint estimate | Calculates annualized fuel-combustion CO₂, grid-electricity CO₂, and food life-cycle CO₂e; shows water and waste as physical indicators; saves input snapshots and a factor version | The result is intentionally partial and combines different factor boundaries; better communicate coverage, input freshness, and uncertainty |
| Profile-to-calculator handoff | Saved monthly electricity is prefilled; other activity amounts are not inferred from qualitative answers | Explain which value was prefilled and how to update it; decide whether a small number of additional activity quantities belong in onboarding or only the calculator |
| Recommendations | Curated action catalogue, eligibility filtering, TF-IDF/cosine similarity, documented reranking, match explanations, source links, cost/effort tiers, and goal saving | The evaluation set is small and manually labeled; users cannot give structured relevance feedback or easily narrow results |
| Goals and progress | Goals can be updated, paused, completed, and removed; dashboard and progress pages use saved records; estimate trends require compatible records | Add lightweight planning and check-ins; distinguish a user's reported activity from verified environmental outcomes |
| Data and evaluation | SQLite schema with additive migrations; smoke and data/recommender tests; offline ranking metrics on a small scenario set | Improve catalogue/factor data validation and evaluation coverage; document reproducible results and limitations for the project presentation |

### Existing capabilities to preserve

- Keep the footprint clearly labeled as a partial estimate. Keep water and waste outside the CO₂e total until defensible, locally relevant factors and inputs are available.
- Continue labeling recommendation scores as profile relevance, not confidence, quality, or emissions savings.
- Keep user data scoped to the signed-in account. Preserve JSON export, SQLite backup, account deletion, and the demo reset confirmation.
- Continue comparing only compatible saved estimates and explaining that snapshots are estimates, not measured annual emissions.
- Keep deterministic explanations and the local-first architecture as the default for the academic demo.

## 3. Problem and opportunity

The app already has the main building blocks, but a user may still experience them as separate tasks: entering a lifestyle profile, re-entering activity data, interpreting a mixed-scope estimate, choosing from ranked actions, and remembering to revisit a goal. The product opportunity is to reduce this friction and make the evidence behind each screen easier to understand.

The academic opportunity is to show a complete, responsible AI/ML workflow: curated data with sources, transparent ranking, meaningful evaluation limits, validated calculations, persistent user flows, and a small usability review.

## 4. Product goals

1. Help a first-time user move from the Home page to a saved estimate and a relevant action without developer guidance.
2. Make each estimate's inputs, included categories, factor version, and limitations understandable at the point of use.
3. Reduce repeated entry without making unsupported assumptions about a user's activity.
4. Help users choose and revisit achievable goals while keeping reported progress separate from verified impact.
5. Make the recommender and its catalogue more useful through better evaluation and optional user feedback.
6. Keep the next release small enough to implement, explain, and demonstrate reliably.

## 5. Users and key journeys

### Primary user: student or individual

Wants to explore practical changes that fit their commute, home, budget, and local options. They may not know exact activity amounts and need clear units, optional answers, and honest limitations.

### Secondary user: project evaluator

Wants to understand the current architecture, calculation boundaries, recommendation method, evaluation evidence, and what is intentionally out of scope.

### Secondary user: project maintainer

Needs to update action and factor data without losing source traceability or breaking existing database records.

### Target journey

1. The user opens Home and understands that the app provides a partial estimate and stores data locally.
2. The user completes or edits a short lifestyle profile, with unknown or skipped answers where practical.
3. The calculator shows any prefilled value and its source, accepts activity quantities with clear time units, and saves a dated estimate.
4. The result explains included categories, separately reported indicators, factor sources, and important exclusions.
5. Recommendations show why an action may fit, what constraints apply, and where it came from. The user can save or dismiss an action.
6. The user adds a goal, records a simple check-in, and sees the saved state on the dashboard.

## 6. Product principles

- **Show the boundary:** identify included and excluded categories beside the result.
- **Make no hidden assumptions:** distinguish entered, prefilled, missing, and estimated values.
- **Keep relevance distinct from impact:** a well-matched action is not proof of a particular emissions reduction.
- **Respect uncertainty:** let users skip what they do not know and avoid false precision.
- **Give users control:** make editing, exporting, and deleting their local data understandable.
- **Prefer evidence over feature count:** add data or model complexity only when it can be sourced and evaluated.

## 7. Prioritized improvement roadmap

### P0 — Improve the core journey and trust

1. **Clarify estimate coverage.** On the saved result and dashboard, display which emissions categories were included, which indicators are reported separately, the estimate date, and the factor-set version. Use a concise scope note near the total.
2. **Improve calculator handoff.** Label the prefilled electricity value as coming from the saved profile, show when that profile was last saved where available, and make editing straightforward. Keep fuel and food quantities blank unless the user entered them; do not infer them from commute or diet selections.
3. **Make missing data understandable.** Let users tell the difference between zero activity, an unanswered input, and an optional category they chose not to enter. Ensure saved snapshots preserve enough information to interpret those cases.
4. **Polish the primary journey.** Review Home, questionnaire, calculator, recommendations, and goal saving at laptop, tablet, and phone widths. Check keyboard access, focus visibility, contrast, chart alternatives, form labels, and clear empty/error/success states.
5. **Strengthen the demo and project evidence.** Add a concise architecture and data-flow view, document how to reproduce calculation and recommender results, and prepare a seeded demo path that clearly identifies demo data.

### P1 — Improve recommendations and goal follow-through

1. **Add useful catalogue controls.** Let users filter by category and optionally sort by effort or cost while retaining the current relevance order as the default.
2. **Capture lightweight action feedback.** Allow “useful,” “not relevant,” or “already doing this.” Persist the response and offer a dismiss/hide action. Treat feedback as user preference data, not ground-truth labels or automatic model training.
3. **Improve the evaluation set.** Add diverse, clearly documented profile scenarios; review expected action labels; report scenario count and per-scenario results with aggregate metrics. Consider a small consented usability review to learn whether users understand and value the ranked actions.
4. **Add simple goal planning.** Support an optional target date and short check-in note, and make pause/resume easy. Show user-reported progress only; do not convert completion into avoided emissions.
5. **Add action alternatives.** When the user says an action is unavailable, too costly, or too difficult, surface another catalogue action in the same category that better fits the stated constraint.
6. **Improve profile flexibility.** Allow unknown answers for nonessential questionnaire fields and clearly separate preference questions from quantities used in calculations.

### P2 — Expand only with evidence and time

1. **Add a portable summary.** Offer an optional CSV or PDF report with the saved inputs, result scope, factor set, sources, and saved goals.
2. **Research regional factors.** Add city/state-specific values only when authoritative data, geography, year, and system boundary are documented and maintainable.
3. **Investigate more categories.** Assess public transit, household fuels, water, and waste pathways separately. Add a category only when useful user inputs and defensible factors are available.
4. **Consider localization.** Translate the onboarding and core action text after terminology review with intended users.
5. **Consider reminders or an admin editor** only if the project becomes a sustained deployment with a clear owner and maintenance plan.

## 8. Feature requirements

### 8.1 Profile and calculator handoff

- The calculator may prefill only values explicitly collected and saved in the lifestyle profile.
- Every prefilled value is visibly labeled and can be edited without changing the saved questionnaire answer unless the user edits that profile separately.
- Qualitative answers such as diet pattern or commute mode are not silently translated into quantitative emissions.
- Numeric inputs have clear units and time periods, bounds where justified, and a plain-language explanation.
- The user can save a new estimate without overwriting prior snapshots.
- The UI distinguishes zero, unanswered, and not-applicable states wherever the data model supports that distinction.

### 8.2 Estimate result and history

- Each result states that it is a partial annualized estimate and shows the emissions categories included.
- Water and waste remain separate physical indicators unless their calculation basis is extended with suitable factors.
- The result exposes factor version and links to factor sources and scope notes.
- Saved records preserve the input snapshot and the factor version needed to interpret a later comparison.
- A trend is shown only for compatible estimates; incompatible records remain individually viewable with an explanation.
- Any comparison describes changes between estimates, not verified real-world emissions reductions.

### 8.3 Recommendations and catalogue

- Each action has a stable ID, category, plain-language description, applicability/eligibility rule, effort and cost tier, source URL, and source name.
- Recommendations continue to show why they matched and label any score as profile relevance.
- Filters and feedback do not imply that scores are calibrated probabilities or that actions have quantified savings.
- Catalogue rows with missing IDs, malformed values, or missing sources are identified before publication or evaluation.
- Any future quantitative savings feature requires its own documented baseline, assumptions, factors, uncertainty, and validation.

### 8.4 Goals and personal data

- Users can add, update, pause/resume, complete, and remove their own goals.
- Optional dates and check-in notes are clearly user-entered and do not imply verified action.
- Saved goals remain associated with the correct account after app reruns and sign-in.
- Export, backup, deletion, and demo reset controls explain which records are affected before the action is taken.
- Restore JSON exports or SQLite account backups after showing a preview for the signed-in account. Skip duplicates and keep existing account credentials.

## 9. Non-functional requirements

- **Usability:** A first-time user can complete the target journey without help.
- **Accessibility:** Primary flows support keyboard navigation, visible focus, readable contrast, clear labels, and a non-chart text/table alternative.
- **Responsive layout:** Core content remains usable at phone, tablet, and laptop widths.
- **Privacy:** Explain local SQLite storage. Keep all account records user-scoped. Do not collect information that is unnecessary for the stated use.
- **Security:** Retain password hashing and parameterized, user-scoped data access. Do not present local prototype authentication as suitable for public deployment without additional security review.
- **Reliability:** Database schema changes remain additive and preserve existing user records. Errors shown to users do not expose SQL, stack traces, or sensitive file paths.
- **Reproducibility:** Document commands and data versions needed to repeat calculation and recommender evaluation.
- **Maintainability:** Factor and action records remain traceable to sources and are checked for required fields before use.

## 10. Success measures and acceptance criteria

Measure the next version with a small, documented project evaluation. Do not invent targets before a baseline is collected.

### Product measures

- Percentage of observed first-time users who reach a saved estimate and a saved goal without developer help.
- Whether users can correctly identify which emissions categories are included and which are excluded after seeing the result.
- Whether users can identify a prefilled input and change it before saving an estimate.
- Action usefulness feedback and the share of users who save at least one suggested action.
- Goal check-in activity, interpreted as engagement rather than environmental impact.

### Release acceptance criteria

- Profile-derived calculator values are visibly identified; unsupported activity quantities are never inferred.
- A saved estimate can be interpreted from its result page or saved record: input snapshot, included categories, factor version, and scope note are available.
- Water and waste are not silently added to the CO₂e total.
- Existing account isolation, export, backup, delete, and compatible-trend behavior remains intact.
- Recommender output continues to show source and match rationale, and does not present relevance as confidence or savings.
- Recommendation evaluation output includes the dataset size and known limits in the accompanying project documentation.
- A short responsive and keyboard review covers the target journey.
- At least a small usability review records participant/task count, observations, and the resulting product changes before user research is presented as representative.

## 11. Data and calculation policy

- Store stable factor IDs with values, units, sources, geography, reference year, and known limitations.
- Version factor sets and retain the version used by each saved estimate.
- Document transformations from source units to application units.
- Keep categories with materially different boundaries clearly separated or label the sum as partial and mixed-boundary.
- Do not treat water volume or waste mass as greenhouse gas emissions without a supported factor and pathway assumptions.
- Keep qualitative recommendation tiers separate from numeric savings estimates.
- State that the profile-based ranking and small hand-labeled evaluation set do not establish real-world population performance.

## 12. Delivery plan

**Implementation status.** The app now distinguishes blanks from reported zeroes, labels prefilled electricity, shows estimate coverage, and archives the factor details used for new estimates. The dashboard and calculator provide a table alternative for the category chart. Recommendation filters, saved feedback, alternatives, goal dates and notes, the CSV summary, and the seeded demo are implemented. The offline evaluation compares the TF-IDF and rules-only rankers across 20 scenarios, including audits of unsuitable and repetitive actions. Candidate factor sources and the inputs needed to use them are documented in [the dataset guide](dataset/README.md).

The live keyboard and responsive review and the consented participant study are open release checks. Regional and new activity factors depend on validating the calculation boundary and source data. Localization, reminders, and an admin editor depend on the review and ownership conditions listed in P2.

### Phase 1 — Trustworthy core

- Improve the profile-to-calculator handoff and input-state clarity.
- Make estimate coverage and factor provenance easy to find on saved results and history.
- Review the core journey for keyboard use, contrast, and narrow screens.
- Update the academic demo materials with current architecture, dataset limits, and reproducible evaluation instructions.

### Phase 2 — Follow-through and recommendation quality

- Add recommendation filters and lightweight feedback.
- Expand and review scenario-based recommender evaluation.
- Add optional goal dates and user-entered check-in notes.
- Conduct a small usability review and prioritize changes from observed friction.

### Phase 3 — Evidence-led expansion

- Research a report export and additional regional/activity data.
- Add new categories only after documenting data quality, inputs, and calculation scope.
- Revisit deployment, localization, and reminders only if there is a clear ongoing owner.

## 13. Out of scope for the next release

- Public multi-user hosting without separate security, privacy, and operations work.
- Automated offsets, purchasing, carbon-neutral claims, or verified reduction claims.
- Social leaderboards or public sharing enabled by default.
- Integrations with utility, transport, banking, or shopping accounts.
- LLM-generated recommendations or explanations as a substitute for sourced catalogue content.
- New footprint categories added solely to increase the headline total's apparent completeness.

## 14. Risks and mitigations

| Risk | Mitigation |
|---|---|
| Users interpret a partial estimate as a complete personal footprint | Keep scope and exclusions next to the headline estimate and in exports |
| Prefilled or inferred values create false precision | Prefill only directly collected values, label their origin, and allow editing |
| Relevance feedback is mistaken for model ground truth | Store feedback as preference data and describe evaluation separately |
| A completed goal is interpreted as measured climate impact | Label progress as user-reported activity and avoid automatic savings claims |
| New factors become stale or cannot be compared with historical estimates | Version factor sets and surface version changes in comparisons |
| Feature scope exceeds project time | Deliver Phase 1 first and defer evidence-dependent extensions |
| Local account data is mistaken for a production-secure service | State the local prototype boundary and require a separate deployment review |

## 15. Open decisions

1. What devices and screen widths will project evaluators use for the demonstration?
2. Should the next academic deliverable emphasize improving the product journey, recommender evaluation, or both?
3. Which profile fields should be optional or support “not sure” without weakening recommendation eligibility?
4. Is a PDF/CSV summary required by the evaluation rubric, or should that remain a later enhancement?
5. Is there a planned consented usability review, and who will maintain the factor and action sources afterward?
