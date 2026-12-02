"""The claims kit: done for you. Don't change this file.

Kestrel Mutual, a made-up insurer, covers people against theft, fire,
travel mishaps and injury. Claims reach its claims desk as PDFs: typed
forms, letters, and phone notes scanned from paper. This kit reads them
with docling, and has the policies, each claimant's past claims, the
schemas your graph asks the model for, and the decision your graph hands
back for each claim.

    batch = load_batch()                  # the claims, read earlier from the PDFs
    batch = read_pdfs()                   # read the PDFs now, with docling
    policy = find_policy('P-1001')
    past = claims_history('Ada Brennan')

Reading PDFs needs docling, in the course's challenges group.
To read the PDFs again and save what docling makes of them, from the
challenge's folder:

    uv run --group challenges starter/kit.py read
"""

import json
import sys
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

DATA = Path(__file__).resolve().parent.parent / 'data'
PDF_FOLDER = DATA / 'claims'
READ_FOLDER = DATA / 'claims_read'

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


def load_batch(folder: Path = READ_FOLDER) -> list[ClaimDocument]:
    """Today's batch, as docling read it from the PDFs and saved it: the
    same text every time, and quick. The tests and the evals use it."""
    return [
        ClaimDocument(claim_id=path.stem, text=path.read_text())
        for path in sorted(Path(folder).glob('CL-*.md'))
    ]


def read_pdfs(folder: Path = PDF_FOLDER, save_to: Path | None = None) -> list[ClaimDocument]:
    """Today's batch, read from the PDFs now with docling: text where the
    PDF has text, and OCR where it's a scanned image. Slow the first time,
    while docling downloads its models. Pass save_to a folder to keep
    what it read, for load_batch()."""
    from docling.document_converter import DocumentConverter

    converter = DocumentConverter()
    batch = []
    for path in sorted(Path(folder).glob('CL-*.pdf')):
        text = converter.convert(path).document.export_to_markdown()
        batch.append(ClaimDocument(claim_id=path.stem, text=text))
        if save_to:
            Path(save_to).mkdir(parents=True, exist_ok=True)
            (Path(save_to) / f'{path.stem}.md').write_text(text + '\n')

        print(f'Read {path.name}')

    return batch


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
    amount_claimed: float = Field(description='In euro, as a number, like 450')
    receipt_total: float | None = Field(
        description='The receipt total in euro, or null if no receipt'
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


if __name__ == '__main__':
    if sys.argv[1:] == ['read']:
        read_pdfs(save_to=READ_FOLDER)
    else:
        print(__doc__)
