# HackScout MCP — Architecture Review (Round 13)

## 1. Long-Term Structural Improvements

### 1. Replace manual MCP/tool wiring with a composition root and capability catalog

**Current pattern and break point**

`app/main.py` creates global infrastructure and calls `app/tools/__init__.py:register_all(mcp)`, which manually imports and registers seven modules. Each tool module creates its own `Repository()` through a local `_repo()` helper—for example `app/tools/fit_scoring.py`, `app/tools/discovery.py`, and `app/tools/monitoring.py`.

This is workable at 26 tools, but 50+ tools will create duplicated setup, inconsistent auth/tenant enforcement, inconsistent caching, and duplicated domain logic between MCP tools and `app/agents/toolkit.py`.

**Recommended pattern**

Adopt a composition root plus a capability/use-case layer:

```text
FastMCP adapter / agent adapter
          ↓
Application use cases (ScoreProject, RefreshGallery, RankTargets)
          ↓
Ports (repositories, extractor, clock, event publisher)
          ↓
Adapters (SQLite, Postgres, TinyFish, Agno, etc.)
```

Treat each tool as a thin adapter over a named application use case. Add a `ToolSpec`/capability catalog for metadata, authorization requirements, input/output models, and registration.

**Implementation path**

- Introduce `app/application/`:
  - `scoring.py`: `ScoreProjectUseCase`, `RankTargetsUseCase`
  - `gallery.py`: `RefreshGalleryUseCase`, `DiffLandscapeUseCase`
  - `projects.py`, `discovery.py`, `agents.py`
- Introduce `app/bootstrap.py`:
  - `build_container(settings) -> AppContainer`
  - Owns repositories, clients, clock, scoring engine, event publisher.
- Refactor `app/tools/*.py` into adapter-only code that accepts a container/use case.
- Refactor `app/agents/toolkit.py` to call the same use cases rather than duplicate ranking, repository, and gallery logic.
- Replace `register_all()` with a tool catalog, initially still explicit:

```python
ToolSpec(
    name="score_project_fit",
    handler=register_score_project_fit,
    capability="scoring.fit",
    required_scopes=("projects:read", "scores:write"),
)
```

**Do not do**

- Do not create one giant `HackScoutService` with every method.
- Do not let MCP tools call other MCP tools internally.
- Do not make FastMCP decorators the domain API; they are transport bindings.

---

### 2. Replace the SQLite JSON-blob repository with tenant-aware ports and queryable storage

**Current pattern and break point**

`app/storage/repositories.py:Repository` is both the persistence abstraction and SQLite implementation. Tables in `app/storage/db.py` store complete Pydantic objects in `data TEXT`, keyed globally by IDs such as `projects.id`, `hackathons.id`, and `watches.hackathon_id`.

This blocks multi-tenancy: a project, fit score, watch, and scout run have no owner/workspace boundary. JSON blobs also make event-scale filtering, history queries, analytics, retention, and cross-event mining expensive. `Repository()` construction scattered through tools will make backend selection difficult.

**Recommended pattern**

Use ports-and-adapters with an explicit request scope:

```python
@dataclass(frozen=True)
class RequestScope:
    tenant_id: str
    actor_id: str
    roles: frozenset[str]
    correlation_id: str
```

Split repositories by aggregate and query need:

```python
class ProjectRepository(Protocol): ...
class HackathonRepository(Protocol): ...
class SubmissionRepository(Protocol): ...
class ScoreRunRepository(Protocol): ...
class WatchRepository(Protocol): ...
```

Public event data can be shared; user projects, watches, score runs, subscriptions, and agent runs must be tenant-scoped.

**Implementation path**

- Add `app/domain/` for models that are independent of Pydantic transport concerns.
- Add `app/ports/repositories.py` with protocols.
- Move the present implementation to `app/adapters/storage/sqlite/`.
- Add `tenant_id`, `workspace_id`, and ownership fields to private records immediately.
- Normalize query-critical fields in the next schema:
  - `hackathon`, `track`, `submission`, `submission_observation`
  - `score_run`, `metric_result`, `watch_subscription`, `scout_run`
- Retain JSON as an `attributes_json`/raw-source column, not the sole data model.
- Add `PostgresRepository` without changing use cases. Row-level security is a strong eventual fit for remote multi-tenant deployment.
- Pass `RequestScope` into every private repository operation.

**Do not do**

- Do not put `tenant_id` only inside `metadata`.
- Do not rely on client-supplied project IDs as authorization.
- Do not fork the whole `Repository` class per backend.
- Do not make one global cache serve private project or score data.

---

### 3. Decouple scoring contracts from hard-coded metric fields and duplicate policy definitions

**Current pattern and break point**

`app/services/innovation_metrics.py` has a global dict registry populated at import time. `app/services/ranking.py` separately owns `INNOVATION_SUB_WEIGHTS`, while `register(name, weight, fn)` records weights that are currently all `0.0` and are not used by `compute_innovation_scores()`.

Further, `FitScore` in `app/models/scores.py` hard-codes one field per current metric. Every new metric changes the persistence schema, response schema, ranking code, prompt resource, and tests. There is already contract drift: `app/tools/fit_scoring.py` documents an older six-dimension formula while `ranking.py:WEIGHTS` has seven dimensions, including `innovation_index`.

**Recommended pattern**

Make scoring policy a versioned first-class object, and make metric results a keyed collection rather than fixed model fields.

```python
class ScoreCard(BaseModel):
    policy_id: str
    policy_version: str
    metric_results: dict[str, MetricResult]
    dimensions: dict[str, float]
    overall_score: float
    provenance: ScoreProvenance
```

**Implementation path**

- Introduce `app/scoring/policies.py` with `ScoringPolicy`.
- Move `WEIGHTS` and innovation sub-weights into one policy record, e.g. `fit-v1.0.0`.
- Replace hard-coded innovation fields with `metric_results`.
- Preserve existing `FitScore` fields temporarily as a compatibility projection at the MCP boundary.
- Generate `hackscout://scoring-framework` and `hackscout://innovation-metrics` from active policy/metric metadata, rather than maintaining static Markdown independently.
- Add contract tests asserting that:
  - policy weights sum correctly;
  - documented metric IDs and runtime metric IDs match;
  - every score output identifies its policy version.

**Do not do**

- Do not let each metric define a competing default weight.
- Do not silently change a policy in place.
- Do not infer a missing metric as zero without reporting `unavailable` or `not_applicable`.

---

### 4. Introduce an agent-runtime abstraction and workflow definitions

**Current pattern and break point**

The current Agno implementation is well isolated in `app/agents/factory.py`, but it is still coupled to Agno classes (`Agent`, `Team`, `RunContext`) and to a second deterministic implementation. Agent identity is defined in `app/agents/registry.py`, Agno builders in `factory.py`, fallback mappings in `runtime.py:_DETERMINISTIC_RUNNERS`, and tool capabilities in `toolkit.py`.

Adding a second framework means duplicating these four maps and risking different behavior, citations, authorization, or tool access by runtime.

**Recommended pattern**

Define framework-neutral workflow specifications and runtime adapters:

```python
class AgentRuntime(Protocol):
    async def run(self, workflow: WorkflowSpec, request: AgentRequest) -> AgentRun: ...

class WorkflowSpec(BaseModel):
    id: str
    stages: list[StageSpec]
    required_capabilities: set[str]
    output_schema: type[BaseModel]
```

Agno becomes one `AgentRuntime`; deterministic runners become another. A future framework adapter translates the same workflow and capability grants.

**Implementation path**

- Create `app/agents/contracts.py`:
  - `AgentRequest`, `AgentRun`, `WorkflowSpec`, `ToolCapability`, `Citation`.
- Move `AGENT_SPECS` from `registry.py` into declarative workflow definitions.
- Replace `_DETERMINISTIC_RUNNERS` with a deterministic runtime that executes workflow stages/use cases.
- Move Agno-specific construction to `app/adapters/agents/agno_runtime.py`.
- Pass `RequestScope`, capability grants, and an immutable tool facade to every run.
- Store replayable run metadata: workflow version, runtime, model/provider, policy version, input IDs, evidence IDs, and timestamps.

**Do not do**

- Do not make fallback behavior merely “best effort” if it can alter a scored recommendation.
- Do not expose raw repository access to arbitrary third-party agent runtimes.
- Do not tie user-visible agent IDs to a vendor class or model provider.

---

### 5. Evolve monitoring into an append-only observation and event pipeline

**Current pattern and break point**

`app/tools/monitoring.py` builds an in-memory snapshot from the currently stored submissions. `Repository.watches` stores one mutable `snapshot_json` per hackathon. `refresh_gallery_state()` replaces the snapshot; `diff_competitor_landscape()` compares against it but does not establish a durable observation history. It also does not perform live extraction itself.

This cannot support true real-time surveillance, reliable “since” queries, scheduled refreshes, event replay, per-tenant alerts, or historical trend analysis.

**Recommended pattern**

Use append-only observations plus derived events:

```text
gallery fetch → normalized observation → diff engine → domain events
                                           ↓
                                  alert/re-score subscribers
```

Store a gallery observation for each collection run, then derive `SubmissionAdded`, `SubmissionChanged`, `TopicEmerging`, `TrackSaturating`, and `OpportunityScoreChanged`.

**Implementation path**

- Add `app/domain/events.py` and `app/application/monitoring.py`.
- Replace mutable `watches.snapshot_json` with:
  - `gallery_observations`
  - `submission_versions`
  - `landscape_deltas`
  - `watch_subscriptions`
  - `notification_deliveries`
- Add a source fingerprint to `PublicSubmission` observations: normalized content hash, source URL, extraction time, confidence.
- Create an `EventPublisher` port; start with a database outbox and background worker.
- Define refresh jobs independently from MCP requests; MCP should configure a subscription and read state.
- Use score policies to recompute only affected project/watch combinations.
- Preserve the current tools as compatibility wrappers over the new APIs.

**Do not do**

- Do not treat “current database contents” as a live gallery.
- Do not overwrite the only historical baseline.
- Do not send alerts before source provenance, deduplication, and retry/idempotency are in place.

---

## 2. Innovation Metrics Framework Evolution

### Strengths to preserve

The current design has a strong foundation:

- Each metric is independently callable as a pure-ish function:
  `fn(project, hackathon, submissions) -> {score, components, rationale}`.
- Metrics return both a score and explanation. This is essential for credible recommendations.
- Metric logic is composable through `compute_innovation_scores()` in `app/services/innovation_metrics.py`.
- Gallery-aware metrics can use public-submission context, while other metrics remain useful without it.

Those properties should remain mandatory in the next design.

### Gaps to address

- No metric or policy version is attached to a `FitScore`.
- Metric weights are split between `INNOVATION_SUB_WEIGHTS` and the registry’s unused `weight` field.
- `ranking.py` recomputes the composite independently of `compute_innovation_scores()`.
- There is no lineage: no input snapshot IDs, source timestamps, code/plugin version, or evidence IDs.
- `FitScore` assumes exactly ten innovation metrics.
- No benchmark corpus, calibration report, backtest, policy rollout, or A/B framework exists.
- Metrics requiring gallery evidence do not distinguish unavailable evidence from a genuine zero score.
- Static prompt documentation can drift from runtime scoring behavior.

### Concrete `MetricPlugin` evolution

Use an ABC or protocol with immutable metadata, evaluation, calibration metadata, and explicit dependencies.

```python
# app/scoring/metrics/contracts.py

class MetricPlugin(Protocol):
    descriptor: MetricDescriptor

    def evaluate(
        self,
        context: MetricContext,
        dependencies: Mapping[str, MetricResult],
    ) -> MetricResult: ...

    def validate_context(self, context: MetricContext) -> list[ValidationIssue]: ...

    def calibration_status(self, as_of: datetime) -> CalibrationStatus: ...
```

```python
class MetricDescriptor(BaseModel):
    id: str                       # "judge_attention"
    version: str                  # "1.0.0"
    display_name: str
    description: str
    dependencies: tuple[str, ...] = ()
    required_inputs: set[str]
    evidence_requirements: set[str]
    calibrated_at: datetime | None
    calibration_ttl_days: int | None
    plugin_package: str
    plugin_digest: str
```

```python
class MetricResult(BaseModel):
    metric_id: str
    metric_version: str
    score: float | None
    status: Literal["ok", "unavailable", "not_applicable", "stale"]
    components: dict[str, float | str | bool]
    rationale: str
    evidence: list[EvidenceRef]
    input_fingerprint: str
    calibrated_at: datetime | None
    freshness_decay: float = 1.0
```

`MetricContext` should contain the project, hackathon, selected track, gallery observation ID, public submissions, policy, `as_of`, and tenant-safe evidence references. It should not let a metric reach directly into a repository.

### Registry and policy

```python
class MetricRegistry:
    def register(self, plugin: MetricPlugin) -> None: ...
    def resolve(self, metric_id: str, version: str | None = None) -> MetricPlugin: ...
    def evaluation_order(self, metric_ids: Sequence[str]) -> list[MetricPlugin]: ...
```

```python
class ScoringPolicy(BaseModel):
    id: str                       # "fit"
    version: str                  # "1.0.0"
    dimension_weights: dict[str, float]
    metric_weights: dict[str, float]
    aggregation: Literal["weighted_mean", "ensemble"]
    metric_versions: dict[str, str]
```

`ScoringEngine.score(context, policy)` should resolve metric versions, topologically evaluate the dependency graph, and produce one `ScoreCard`. This eliminates `INNOVATION_SUB_WEIGHTS` and makes the policy the only source of weights.

### Migration path

1. Wrap the existing ten functions in `FunctionMetricPlugin` adapters; preserve their IDs and exact calculations.
2. Add `MetricResult` output alongside the current dict result.
3. Move `WEIGHTS` and `INNOVATION_SUB_WEIGHTS` into `fit-v1.0.0`.
4. Change `score_project_against_hackathon()` to accept a `ScoringPolicy` or policy ID and return a `ScoreCard`.
5. Project `ScoreCard` back into the existing `FitScore` response for compatibility.
6. Move static metric details from `app/prompts/innovation_metrics.md` into descriptors/generated resources.
7. Deprecate fixed `FitScore` metric fields after clients have migrated to `metric_results`.

### Plugins and dependency graphs

Third-party metrics can load through Python entry points such as `hackscout.metrics`. Require explicit allowlisting, version pinning, a plugin digest, and isolated execution for untrusted code. Metric plugins should declare dependencies, e.g. a “judge novelty confidence” metric can consume `gallery_saturation` and `competitive_moat`.

Do not allow arbitrary plugins to access database connections, environment secrets, or raw HTTP clients. Give them a constrained `MetricContext`.

### Calibration, validation, and tuning

Add a benchmark package:

```text
tests/fixtures/metric_bench/
  projects/
  hackathons/
  gallery_observations/
  expected_metric_results/
  outcome_labels/
```

Use three test layers:

- Unit fixtures: exact scores/components with tolerances.
- Invariant/property tests: scores in range; missing gallery data yields `unavailable`, not fabricated precision.
- Historical backtests: rank projects against known outcomes using only data available before judging.

Persist each calibration as `CalibrationRun` with dataset version, temporal cutoff, metric/plugin versions, policy version, metrics, and approval state.

For temporal decay, use `descriptor.calibrated_at` and `calibration_ttl_days`. A stale metric should expose reduced confidence/freshness, not silently alter its score.

For tuning:

- Start with grid/random search or Bayesian optimization on a held-out historical dataset.
- Use deterministic policy assignment for controlled A/B experiments, keyed by tenant/workspace and persisted in every score run.
- Promote policies only after predeclared quality, stability, and fairness thresholds.
- Treat RL as a later option only if HackScout has high-quality, non-gamed outcome feedback; it is not the first choice for sparse hackathon winner labels.

For ensemble scoring, keep weighted average as the transparent baseline. Add an `ensemble` aggregation strategy only when out-of-sample evidence shows it is better calibrated. The ensemble should still emit per-model contributions and a clear explanation.

---

## 3. Differentiation & Moat

### Current differentiators

HackScout already has several meaningful advantages:

- Transparent scoring resources: `hackscout://scoring-framework` and `hackscout://innovation-metrics`.
- Ten composable innovation metrics with rationale/component outputs.
- Public-gallery saturation, clustering, nearest-neighbor, and differentiation workflows.
- Specialized scout roles plus deterministic fallback runners in `app/agents/`.
- A winner-playbook flow rather than generic “hackathon search.”
- Trust boundaries around verified hackathons and public galleries.

The key weakness is that transparency is currently descriptive Markdown, not a reproducible score record.

### Missed opportunities

- **Explainable scoring:** expose the exact policy version, metric versions, inputs, evidence snapshots, and calculation trace for every score.
- **Agent-native scoring:** agents need metric-level inspection, but 50 dedicated tools would clutter the MCP catalog. Prefer `list_metrics`, `evaluate_metric(metric_id, ...)`, and `explain_score(score_run_id)`; generate individual aliases only for high-value stable metrics.
- **Live gallery surveillance:** current watch tooling is snapshot comparison, not scheduled collection plus delta/event processing.
- **Cross-event mining:** submissions and outcomes are not yet modeled as a longitudinal dataset with comparable event/sponsor/taxonomy dimensions.
- **Sponsor intelligence:** `Track.sponsor` is only a string. Sponsors need objectives, preferred technologies, evaluation criteria, historical outcomes, and campaign-level recommendations.

### Three concrete defensive patterns

### 1. Reproducible Score Evidence Ledger

Add:

- `score_project_fit(...) -> {score_run_id, scorecard, ...}`
- `explain_score(score_run_id, detail="audit")`
- Resource: `hackscout://score-runs/{score_run_id}/evidence`

Every score run stores the policy/plugin versions, input fingerprints, gallery observation ID, source timestamps, metric components, and rationale. A user can answer: “Why did the score change by 0.12 yesterday?”

This is defensible because competitors can copy a formula quickly, but not the accumulated evidence history, calibration records, source provenance, and trustworthy audit experience.

### 2. Event Intelligence Timeline and Opportunity Delta Engine

Add:

- `watch_gallery(hackathon_id, cadence, project_ids=[])`
- `get_landscape_delta(hackathon_id, from_observation_id)`
- `get_opportunity_impact(project_id, hackathon_id, since_score_run_id)`

Back it with immutable observations, submission versions, cluster/topic trend detection, and policy-versioned re-scoring. Then build cross-event patterns: which sponsor tracks become crowded earliest, which artifact signals correlate with awards, and which positioning angles persist across events.

This turns HackScout from a point-in-time scorer into a longitudinal intelligence product.

### 3. Sponsor Workspace and Outcome Learning Loop

Model sponsors as first-class entities:

```text
Sponsor → campaign/challenge → tracks → stated objectives
        → historical submissions/outcomes → recommendation policy
```

Add:

- `create_sponsor_brief(...)`
- `recommend_projects_for_sponsor(sponsor_id, campaign_id)`
- `explain_sponsor_match(project_id, campaign_id)`
- `analyze_campaign_outcomes(campaign_id)`

Sponsor-specific policies can weight adoption potential, integration depth, developer ecosystem impact, or market relevance differently from a builder’s “win probability” policy. With tenant isolation, this supports private sponsor criteria alongside shared public event intelligence.

The structural moat is a two-sided feedback loop: builders receive explainable guidance, sponsors receive outcome-aware recommendations, and observed outcomes improve calibrated policies. That data and workflow integration are much harder to replicate than a generic scoring UI.