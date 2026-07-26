# Innovation Metrics Framework

10 novel, never-before-used metrics for hackathon project scouting.
Each metric scores a project's positioning along a distinct dimension
that traditional thematic/stack/feasibility scoring misses entirely.
The composite `innovation_index` (weight: 0.18 in the overall fit
formula) is a weighted average of all 10 sub-scores.

---

## Metric Registry

### 1. Judge Attention Capture (JAC) — weight: 0.18
**What it measures:** Likelihood that judges will remember this
project among hundreds of submissions.

**Formula:**
- 0.40 × tag_uniqueness (novel tags outside event vocabulary)
- 0.30 × title_contrast (project terms not in event title/themes)
- 0.20 × pitch_sharpness (outcome-focused sentences / total sentences)
- 0.10 × demo_signal (has demo URL or video artifact)

**Rationale:** Judges scan 50+ submissions in one session. A
project that leads with a differentiated premise and ends with a
working demo survives the filter. Novel tags outside the event's
own vocabulary signal "remembered differently."

---

### 2. Innovation Density (ID) — weight: 0.10
**What it measures:** Novel ideas per word of description.

**Formula:** novel_tag_count / description_word_count × 10 (normalized)

**Rationale:** Hackathon judges spend 30-90 seconds per submission.
A project packing 5 novel signals in 200 words outshines one that
buries 1 signal in 2000 words of fluff. This rewards conciseness
with high information density.

---

### 3. Technical Leverage Index (TLI) — weight: 0.12
**What it measures:** Capability delivered per unit of complexity.

**Formula:** artifact_bonus × platform_score × (1 + eco_multiplier)

**Rationale:** "Build a platform" with 3 files and a demo is more
impressive than "build a platform" that's 50k lines and half-done.
MCP/tool/API patterns indicate ecosystem reach beyond the hackathon.

---

### 4. Sponsor Resonance Score (SRS) — weight: 0.12
**What it measures:** Depth of brand alignment beyond keyword matching.

**Formula:**
- 0.50 × keyword_resonance (sponsor-product mentions in project)
- 0.30 × mission_alignment (project problem maps to sponsor's target)
- 0.20 × artifact_relevance (demo/repo show sponsor-use-case)

**Rationale:** Sponsors bet on projects that will use their tech
long-term, not just mention it in a pitch deck. Mission alignment
predicts adoption; artifact_relevance proves the team actually
integrated the sponsor's tooling.

---

### 5. Competitive Moat Depth — weight: 0.10
**What it measures:** Structural defensibility of differentiation.

**Formula:**
- 0.40 × novelty_uniqueness_vs_gallery
- 0.35 × technical_complexity (infrastructure-level tokens)
- 0.25 × barrier_signals (MCP tools, API integration, data moat)

**Rationale:** Hackathon winners get replicated within weeks. Projects
with real moats (custom data, tool integrations, protocol-level
innovation) persist beyond the demo day. This rewards building
something hard to replicate, not just novel in name.

---

### 6. Delivery Velocity (DV) — weight: 0.12
**What it measures:** Predicted probability of shipping by deadline.

**Formula:**
- 0.40 × maturity_score (idea→production-ready map)
- 0.30 × demo_readiness
- 0.20 × artifact_coverage (artifacts available vs required)
- 0.10 × time_budget_factor (days until deadline × maturity adjustment)

**Rationale:** Judges at every hackathon weight shipping over
ideation. A high DV score means the team can confidently demo on
stage — which is what wins prizes.

---

### 7. Gallery Saturation Index (GSI) — weight: 0.08
**What it measures:** White space remaining in the project's idea-space.

**Formula:** 1 - crowding_coefficient (nearest-neighbor similarity ×
gallery density)

**Rationale:** A project in an uncrowded niche has higher winning
probability because judges compare it against fewer near-duplicates.
Low GSI = reposition away from the crowded cluster.

---

### 8. Track Opportunism Ratio (TOR) — weight: 0.06
**What it measures:** Alignment with under-served tracks.

**Formula:** max_over_tracks(track_fit × (1 - track_saturation))

**Rationale:** In crowded mega-events, the best positioning isn't
always in the most obvious track. Under-served tracks give projects
outsized visibility. TOR surfaces this opportunity — strategic track
selection over brute-force thematic matching.

---

### 9. Sponsor Mission Alignment (SMA) — weight: 0.07
**What it measures:** Post-hackathon value to sponsors beyond the demo.

**Formula:**
- 0.50 × sponsor_keyword_depth (how deeply the project uses sponsor tech)
- 0.30 × problem_sponsor_overlap (problem space → sponsor's target)
- 0.20 × adoption_signal (demo + repo + target_users evidence)

**Rationale:** Sponsors care about adoption and long-term value.
Projects demonstrating how the sponsor's tech would be used in a
real product earn higher scores. This is the "post-hackathon
trajectory" signal that sponsors weight most heavily.

---

### 10. Polish-to-Promise Ratio (PPR) — weight: 0.05
**What it measures:** Delivery quality vs stated claims.

**Formula:**
(demo_quality + repo_quality + artifact_completeness) / 3 × coherence

**Rationale:** Hackathon submissions overpromise and underdeliver.
A pitch deck full of grand claims but a non-functional demo is a
disqualifier. PPR rewards teams that match ambitions to what they
actually shipped. High ambition + high delivery = winner.

---

## Composite Innovation Index

```
innovation_index = Σ (sub_weight_i × sub_score_i)
```

The innovation_index is inserted as a 7th dimension in the overall
fit formula with weight 0.18, replacing the old competitive_pressure
adjustment weight. This means innovation metrics now account for 18%
of the total fit score, reflecting the strategic importance of
differentiation and execution quality in competitive hackathon
environments.

## Integration with FitScore model

Each sub-score is stored as a dedicated field on the `FitScore`
Pydantic model:
- `judge_attention_capture`
- `innovation_density`
- `technical_leverage_index`
- `sponsor_resonance_score`
- `competitive_moat_depth`
- `delivery_velocity`
- `gallery_saturation_index`
- `track_opportunism_ratio`
- `sponsor_mission_alignment`
- `polish_to_promise_ratio`
- `innovation_index` (composite)

All fields are `float` with `[ge=0.0, le=1.0]` constraints and
default to `0.0`, ensuring backward compatibility where the
innovation metrics are not computed (e.g., no submissions data).
