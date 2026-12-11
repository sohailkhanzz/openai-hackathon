from typing import Any, Literal

from pydantic import BaseModel, Field

class Excerpt(BaseModel):
    doc_id: str
    quote: str
    field: str
    date: str | None

class Criterion(BaseModel):
    category: Literal["chart","visit","administrative"] = "chart"
    id: str
    type: str
    scope: str
    quote: str
    status: Literal["MET", "NOT_MET", "UNKNOWN"]
    method: str
    reason: str
    evidence: list[Excerpt]
    missing_fields: list[str]
    verified: bool
    rejected: bool

class RankScore(BaseModel):
    tier: int
    key_fit_met: int
    blocking_facts: list[str]
    resolved: int
    total: int

class Explanation(BaseModel):
    text: str
    source_ids: list[str]

class Fit(BaseModel):
    field: str
    required: str
    actual: str
    registry_quote: str
    result: str
    evidence: list[Excerpt]

class Document(BaseModel):
    type: str = "medical record"
    id: str
    date: str
    title: str
    text: str

class Trial(BaseModel):
    ranking_reason: str
    score: RankScore
    summary: Explanation
    key_fit: list[Fit]
    registry_text: str
    id: str
    title: str
    url: str
    status: str
    verdict: str
    phase: list[str]
    conditions: list[str]
    criteria: list[Criterion]
    errors: list[str]

class Fact(BaseModel):
    field: str
    value: str | int | float | bool
    unit: str
    quote: str
    source: str
    date: str

class Patient(BaseModel):
    id: str
    condition: str
    as_of: str
    facts: list[Fact]
    documents: list[Document]
    synthetic: bool

class PatientOption(BaseModel):
    story: str
    age: int | None = None
    sex: str
    tags: list[str]
    id: str
    condition: str

class Provider(BaseModel):
    name: str
    model: str
    embeddings: str
    temporary: bool

class LookupItem(BaseModel):
    field: str
    trials: list[str]
    only_recorded_gap: list[str]

class Workspace(BaseModel):
    worklist: list[LookupItem]
    ai_available: bool
    patients: list[PatientOption]
    patient: Patient
    provider: Provider
    snapshot_id: str
    captured_at: str
    trials: list[Trial]
    preview: bool

class ScreenRequest(BaseModel):
    patient_id: str
    mode: Literal["frozen", "live"]
    provider: Literal["configured", "fixture"]
    count: int = Field(default=8, ge=1, le=1000)

class Started(BaseModel):
    job_id: str

class ScreeningEvent(BaseModel):
    sequence: int
    type: str
    recorded_at: str
    run_id: str
    payload: dict[str, Any]

class RegistrySource(BaseModel):
    mode: Literal["live","frozen"]
    retrieved_at: str | None = None
    snapshot_id: str | None = None

class SavedReplay(BaseModel):
    registry_source: RegistrySource | None = None
    run_id: str
    created_at: str
    label: str
    events: list[ScreeningEvent]
    trials: list[Trial]
    worklist: list[LookupItem]

class ObservationIssue(BaseModel):
    kind: Literal["conflict","stale","unit"]
    field: str
    entity: str
    document_ids: list[str]
    reason: str

class PatientSummary(BaseModel):
    patient: Patient
    issues: list[ObservationIssue]
    trial_count: int
    story: str

class Job(BaseModel):
    registry_source: RegistrySource | None = None
    created_at: str | None = None
    events: list[ScreeningEvent] = Field(default_factory=list)

    state: Literal["running", "complete", "error"]
    step: str
    current: int
    total: int
    error: str | None = None
    run_id: str | None = None
    elapsed: float | None = None
    provider: Provider | None = None
    trials: list[Trial] = Field(default_factory=list)
    worklist: list[LookupItem] = Field(default_factory=list)

class ReviewRequest(BaseModel):
    run_id: str | None = None
    patient_id: str
    trial_id: str
    action: Literal["accept for review", "reject", "flag for clinician", "comment"]
    comment: str = Field(max_length=2000, default="")

class Review(BaseModel):
    id: str
    patient_id: str
    trial_id: str
    action: str
    comment: str
    created_at: str

class ReplayRequest(BaseModel):
    revealed: list[str] = Field(default_factory=list, max_length=2)
    confirmed: bool = False

class ReplayDocument(BaseModel):
    id: str
    name: str
    text: str | None

class ReplayTrial(BaseModel):
    id: str
    url: str
    quotes: list[str]

class Branch(BaseModel):
    setting: str
    next_lookup: str | None
    checks: dict[str, list[str]]

class PlanNode(BaseModel):
    lookup: str | None
    settled: dict[str,str]
    branches: dict[str, "PlanNode"]

class Replay(BaseModel):
    tree: PlanNode
    observed: dict[str,str]
    explanation: str
    available: bool
    conflict: list[Excerpt]
    documents: list[ReplayDocument]
    sources: list[ReplayTrial]
    branches: list[Branch]
    next_lookup: str | None
    settled: dict[str, str]
    verified: bool
    guaranteed: int

class Score(BaseModel):
    name: str
    value: float | None
    n: int
    unit: str

class RetrievalScore(BaseModel):
    name: str
    recall: float | None
    n: int
    fallback: bool

class PlannerScore(BaseModel):
    name: str
    resolved: int
    open: int

class Disagreement(BaseModel):
    patient_id: str
    nct_id: str
    expected: str
    actual: str
    category: str

class Metrics(BaseModel):
    errors: list[Disagreement]
    recall_numerator: int
    scores: list[Score]
    retrieval: list[RetrievalScore]
    planner: list[PlannerScore]
    provider: str
    manual_seconds: float | None = None
    assisted_seconds: float | None = None
    reduction: float | None = None
    confusion: dict[str, dict[str, int]] = Field(default_factory=dict)

class Recheck(BaseModel):
    trial_id: str
    eligibility_changed: bool
    status_changed: bool
    affected_reviews: int
    diff: list[str]
