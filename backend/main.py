"""REST API for the SAP tender radar. Start: python -m uvicorn main:app --reload"""
from fastapi import FastAPI, HTTPException

import db
from models import ReviewUpdate, Tender

app = FastAPI(title="SAP tender radar API")


@app.get("/api/tenders")
def get_tenders() -> list[Tender]:
    return db.get_tenders()


@app.get("/api/reviews")
def get_reviews() -> dict[str, dict]:
    """All reviews, by tender id."""
    return db.get_reviews()


@app.put("/api/tenders/{tender_id}/review")
def put_review(tender_id: str, update: ReviewUpdate) -> dict:
    """Changes only the fields that are sent, so concurrent edits of different fields are preserved."""
    review = db.save_review(tender_id, update.model_dump(exclude_unset=True))
    if review is None:
        raise HTTPException(404, "Unknown tender")
    return review
