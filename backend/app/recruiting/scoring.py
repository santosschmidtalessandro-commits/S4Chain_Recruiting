"""Candidate assessment: eight weighted criteria rated 1 to 5. Mandatory requirements are checked separately."""

from app.core.schemas import ScoreOut
from app.core.scoring import Criterion, Scorecard
from app.recruiting.models import Application

SCORECARD = Scorecard(
    criteria=(
        Criterion("sap_it_expertise", "SAP and IT expertise", 25),
        Criterion("project_experience", "Project experience", 20),
        Criterion("methodology", "Methodological expertise", 10),
        Criterion("communication", "Communication", 10),
        Criterion("teamwork", "Teamwork", 10),
        Criterion("languages", "Language skills", 10),
        Criterion("motivation", "Motivation and potential", 10),
        Criterion("certifications", "Certifications", 5),
    ),
    minimum=1,
    maximum=5,
)


def evaluate(application: Application) -> ScoreOut:
    points = SCORECARD.points(application.scores or {})
    if application.mandatory_requirements_met is False:
        label, reason = "Not suitable", "Mandatory requirements not met"
    elif not points.complete:
        label, reason = "Needs input", f"{len(points.open_criteria)} of {len(SCORECARD.criteria)} criteria open"
    else:
        label, reason = "Scored", f"{points.low:g} points"
    return ScoreOut(
        low=points.low, high=points.high, open_criteria=list(points.open_criteria), label=label, reason=reason
    )
