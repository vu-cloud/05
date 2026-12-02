"""Initial input contracts for local development.

These are AI-layer input models, not replacements for the agreed CSV schemas.
Map approved CSV/API records into these structures after Backend's contract is ready.
"""
from typing import Optional
from pydantic import BaseModel, Field

class DraftContext(BaseModel):
    recipient_name: Optional[str] = None
    account_name: Optional[str] = None
    purpose: str
    language: str = "vi"
    channel: str = "email"
    event_summary: Optional[str] = None
    customer_request: Optional[str] = None
    approved_next_step: Optional[str] = None
    quote_no: Optional[str] = None
    quote_status: Optional[str] = None
    quote_valid_until: Optional[str] = None
    service_case_id: Optional[str] = None
    service_status: Optional[str] = None
    service_next_step: Optional[str] = None
    # Only include facts already approved for recipient disclosure.
    recipient_disclosable_facts: list[str] = Field(default_factory=list)
