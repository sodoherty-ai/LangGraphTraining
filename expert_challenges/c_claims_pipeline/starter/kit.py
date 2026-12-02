"""The claims kit: done for you. Don't change this file.

Grafholt Mutual insures the town's adventurers, against theft, fire,
travel mishaps and injury. This kit has the day's batch of claims, the
policies, each claimant's past claims, the schemas your graph asks the
model for, and the decision your graph hands back for each claim.

    batch = load_batch()
    policy = find_policy('P-1001')
    past = claims_history('Ada Brightwater')
"""

import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

DATA = Path(__file__).resolve().parent.parent / 'data'

# A claim this sure or less goes to a person to review.
REVIEW_BELOW = 0.7

# How many times the model may try again after a claim fails validation.
MAX_RETRIES = 2

CATEGORIES = ['theft', 'fire', 'travel', 'injury']


# ---------- The batch, the policies and the history ----------


class ClaimDocument(BaseModel):
    claim_id: str
    text: str


class Policy(BaseModel):
    number: str
    holder: str
    cover_from: str
    cover_to: str
    covers: list[str]
    limit: float


class PastClaim(BaseModel):
    claim_id: str
    date: str
    category: str
    amount: float


def load_batch() -> list[ClaimDocument]:
    """Today's batch: thirty claims, as letters, forms and clerks' notes."""
    return [
        ClaimDocument(claim_id=path.stem, text=path.read_text())
        for path in sorted((DATA / 'claims').glob('*.txt'))
    ]


def find_policy(number: str) -> Policy | None:
    """The policy with this number, or None if there isn't one."""
    policies = json.loads((DATA / 'policies.json').read_text())
    found = policies.get(number.strip().upper())
    return Policy(number=number.strip().upper(), **found) if found else None


def claims_history(claimant: str) -> list[PastClaim]:
    """Every claim this person made before today, oldest first."""
    history = json.loads((DATA / 'history.json').read_text())
    return [PastClaim(**past) for past in history.get(claimant.strip(), [])]


# ---------- What you ask the model for ----------
#
# Ask for these with model.with_structured_output(ClaimFields), and so on.
# The tests answer by the schema you ask for, so use these, as they are.


class ClaimFields(BaseModel):
    """What one claim document says."""

    claim_id: str = Field(description='The claim reference, like CL-001')
    policy_number: str = Field(description='Like P-1001')
    claimant: str = Field(description="The claimant's full name")
    incident_date: str = Field(description='When it happened, as YYYY-MM-DD')
    category: Literal['theft', 'fire', 'travel', 'injury']
    amount_claimed: float = Field(description='In gold')
    receipt_total: float | None = Field(
        description='The receipt total in gold, or null if no receipt'
    )
    confidence: float = Field(
        description='From 0 to 1: how sure you are you read every field right'
    )


class FraudCheck(BaseModel):
    """A fraud investigator's view of one claim."""

    signals: list[str] = Field(description='Anything suspicious, each in one sentence')
    risk: Literal['low', 'medium', 'high']


# ---------- What your graph hands back ----------


class AuditEntry(BaseModel):
    """One step in deciding a claim. step is one of: extract, validate,
    fraud, decide, review."""

    step: str
    detail: str


class Decision(BaseModel):
    """What happened to one claim. outcome is approve, reject or review
    (waiting for a person). payout is 0 unless it's approved."""

    claim_id: str
    outcome: Literal['approve', 'reject', 'review']
    payout: float = 0
    reasons: list[str] = []
    fraud_risk: str = 'unknown'
    audit: list[AuditEntry] = []
