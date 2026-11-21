"""The hard gates every listing passes before any agent sees it."""

import logging
import re
from datetime import date, timedelta
from urllib.parse import urlsplit

from pydantic import BaseModel

from mozg_outreach.pipelines.seeker.eligibility import EligibilityChecker
from mozg_outreach.pipelines.seeker.listings import ListingNormalizer, SourcedListing
from mozg_outreach.pipelines.seeker.models import (
    CvProfile,
    Excluded,
    ExcludedReason,
    Listing,
    ListingJudgment,
    PlacePreferences,
    SeekerStrategy,
    SkillRules,
)
from mozg_outreach.pipelines.seeker.skills import SkillMatcher

logger = logging.getLogger(__name__)


class Screening(BaseModel):
    kept: list[Listing]
    excluded: list[Excluded]


class ScreenRules(BaseModel):
    """The hard gates, shared by job listings and freelance gigs."""

    cv: CvProfile
    places: PlacePreferences
    work_auth_blockers: list[str]
    skills: SkillRules
    blocklist: dict[ExcludedReason, list[str]]
    recency_days: int
    refused_apply_sites: list[str] = []

    @classmethod
    def for_seeker(
        cls, strategy: SeekerStrategy, recency_days: int, refused_apply_sites: list[str]
    ) -> "ScreenRules":
        prefs = strategy.preferences
        return cls(
            cv=strategy.cv,
            places=prefs,
            work_auth_blockers=strategy.work_auth_blockers,
            skills=strategy,
            blocklist={
                "industry_blocklist": prefs.excluded_industries,
                "attribute_blocklist": [
                    *prefs.excluded_company_attributes,
                    *prefs.excluded_companies,
                ],
            },
            recency_days=recency_days,
            refused_apply_sites=refused_apply_sites,
        )


class ListingScreener:
    def __init__(self, rules: ScreenRules, today: date) -> None:
        self._today = today
        self._oldest = today - timedelta(days=rules.recency_days)
        self._eligibility = EligibilityChecker(rules.cv, rules.places, rules.work_auth_blockers)
        self._skills = SkillMatcher(rules.skills)
        self._blocklist = rules.blocklist
        self._refused_sites = [s for s in map(site_host, rules.refused_apply_sites) if s]

    def screen(self, scouted: list[SourcedListing]) -> Screening:
        """Recency, blocklists, location, then must-have skills; kept listings come newest first."""
        screening = Screening(kept=[], excluded=[])
        for listing in ListingNormalizer(self._today).normalize(scouted):
            outcome = self._check(listing)
            if isinstance(outcome, Excluded):
                screening.excluded.append(outcome)
            else:
                screening.kept.append(outcome)
        # A brief's limit then keeps the freshest listings, whichever source was collected first.
        screening.kept.sort(key=lambda listing: listing.posted_on or date.min, reverse=True)
        logger.info(
            "screening kept %d listings, excluded %d",
            len(screening.kept),
            len(screening.excluded),
        )
        return screening

    def _check(self, listing: Listing) -> Listing | Excluded:
        text = listing_text(listing)
        if listing.posted_on and listing.posted_on < self._oldest:
            return Excluded(listing=listing, reason="stale", detail=f"posted {listing.posted_on}")
        refused = self._refused_site(listing)
        if refused:
            return Excluded(listing=listing, reason="apply_site", detail=f"applies on {refused}")
        for reason, terms in self._blocklist.items():
            term = next((t for t in terms if t.strip() and _mentions(text, t)), None)
            if term:
                return Excluded(listing=listing, reason=reason, detail=term)
        eligibility = self._eligibility.check(listing)
        listing = listing.model_copy(
            update={
                "eligibility": eligibility.verdict,
                "eligibility_evidence": eligibility.evidence,
            }
        )
        if eligibility.verdict == "no":
            return Excluded(
                listing=listing, reason="location_mismatch", detail=eligibility.evidence
            )
        match = self._skills.match(text)
        if not match.gate_passed:
            missing = [
                *match.missing_must_haves,
                *(" or ".join(g) for g in match.missing_or_groups),
            ]
            detail = f"names none of: {', '.join(missing)}"
            return Excluded(listing=listing, reason="missing_must_have", detail=detail)
        return listing

    def _refused_site(self, listing: Listing) -> str | None:
        """A site the user doesn't apply through, when the listing offers no other way in."""
        if listing.telegram_contact:
            return None
        host = site_host(listing.apply_url or "")
        return next((s for s in self._refused_sites if host == s or host.endswith(f".{s}")), None)


class StackGate:
    """After judging: a required skill must be among the work's main technologies, not a mention."""

    def __init__(self, skills: SkillRules) -> None:
        self._skills = SkillMatcher(skills)

    def check(self, listing: Listing, judgment: ListingJudgment | None) -> Excluded | None:
        # Without a judgment, or when the judge couldn't tell, the screening's verdict stands.
        if judgment is None or not judgment.primary_stack:
            return None
        main = ", ".join(judgment.primary_stack)
        if self._skills.match(main).gate_passed:
            return None
        return Excluded(listing=listing, reason="secondary_stack", detail=f"mainly {main}")


def site_host(raw: str) -> str:
    """The host of a URL or bare site name, lowercase and without "www."."""
    raw = raw.strip().lower()
    host = urlsplit(raw if "//" in raw else f"//{raw}").hostname or ""
    return host.removeprefix("www.")


def listing_text(listing: Listing) -> str:
    parts = (listing.title, listing.company, listing.remote_status_raw, listing.summary)
    return " ".join(p for p in parts if p)


def _mentions(text: str, term: str) -> bool:
    return re.search(rf"\b{re.escape(term)}\b", text, re.IGNORECASE) is not None
