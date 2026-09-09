from datetime import datetime, timezone
from typing import Literal
from pydantic import BaseModel, Field

class Candidate(BaseModel):
    title: str
    snippet: str = ""
    url: str
    source: str = "unknown"
    author: str = ""
    location: str = ""
    query: str = ""
    discovered_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    published_date: str = ""
    page_text: str = ""
    evidence_text: str = ""
    fetch_status: str = "not_checked"
    filter_status: str = "possible_buyer"
    filter_reason: str = ""

class Qualification(BaseModel):
    buying_intent: int = 0
    evidence_strength: int = 0
    problem_intent: int = 0
    product_relevance: int = 0
    recency: int = 0
    location_relevance: int = 0
    buyer_fit: int = 0
    contactability: int = 0
    score: int = 0
    verdict: Literal["qualified", "review", "reject"] = "review"
    buyer_type: str = ""
    need: str = ""
    estimated_quantity: str = "unknown"
    reason: str = ""
    evidence: str = ""
    contact_name: str = ""
    contact_email: str = ""
    contact_phone: str = ""

class Lead(Candidate):
    lead_id: str
    qualification: Qualification
    status: str = "New"
    sales_owner: str = ""
    first_contact: str = ""
    last_contact: str = ""
    response: str = ""
    next_follow_up: str = ""
    outcome: str = ""
    rejection_reason: str = ""

class DiscoverRequest(BaseModel):
    queries: list[str] = Field(default_factory=list)
    location: str = "India"
    limit: int = Field(default=40, ge=1, le=100)
    inspect_sources: bool = True

class QualifyRequest(BaseModel):
    candidates: list[Candidate] = Field(default_factory=list)

class LeadStatusUpdate(BaseModel):
    status: Literal["New", "Contacted", "Responded", "Follow-up", "Converted", "Rejected"]
    note: str = ""
    next_follow_up: str = ""
