import pytest

from mozg_outreach.pipelines.seeker.eligibility import EligibilityChecker, places_in
from mozg_outreach.pipelines.seeker.models import SeekerStrategy
from mozg_outreach.pipelines.seeker.screening import ListingScreener, ScreenRules, StackGate
from mozg_outreach.pipelines.seeker.skills import SkillMatcher, _pattern

from .conftest import TODAY, judgment, listing, scouted


@pytest.fixture
def checker(strategy: SeekerStrategy) -> EligibilityChecker:
    return EligibilityChecker(strategy.cv, strategy.preferences, strategy.work_auth_blockers)


class TestEligibility:
    @pytest.mark.parametrize(
        ("location", "remote", "summary", "verdict"),
        [
            ("Remote (EU)", "Remote", "", "yes"),
            ("Remote", "Remote", "Work from anywhere.", "yes"),
            ("Remote - US", "Remote", "", "no"),
            ("Remote", "Remote", "", "unknown"),
            ("Remote", "Remote", "Must be located in the United Kingdom.", "no"),
            ("Remote", "Remote", "Must be based in Germany.", "yes"),
            ("Berlin, Germany", None, "", "no"),
            ("Amsterdam, Netherlands", None, "", "no"),
            ("Moscow", "Hybrid, Moscow office", "", "no"),
            ("Remote", "Remote", "Must be authorized and based in the United States.", "no"),
            ("Remote", "Remote", "Authorized to work and based in Germany.", "yes"),
            ("London, UK", None, "Hybrid, 3 days in office.", "no"),
            ("Remote", "Remote", "US citizens only.", "no"),
            ("Remote", "Remote", "We serve a global customer base.", "unknown"),
            ("Remote", "Remote", "Remote, global team.", "yes"),
            (
                "Bordeaux",
                None,
                "Mirakl helps a global ecosystem. 1 day of remote work a week.",
                "unknown",
            ),
            ("Germany", None, "A globally distributed company and remote-friendly.", "unknown"),
            ("Paris", None, "Work from anywhere. Remote within France.", "no"),
        ],
    )
    def test_verdicts(
        self,
        checker: EligibilityChecker,
        location: str,
        remote: str | None,
        summary: str,
        verdict: str,
    ) -> None:
        item = listing(location_string=location, remote_status_raw=remote, summary=summary)
        assert checker.check(item).verdict == verdict

    def test_lowercase_us_is_not_the_country(self) -> None:
        assert places_in("join us remotely") == frozenset()
        assert places_in("Remote, US only") == frozenset({"US"})


class TestSkills:
    @pytest.mark.parametrize(
        ("term", "text", "found"),
        [
            ("Go", "We use Go and Rust", True),
            ("Go", "go to market", False),
            ("Go", "Golang", False),
            ("C++", "Modern C++17", True),
            ("C", "C++ developer", False),
            ("K8s", "EKS/K8s clusters", True),
            ("Rust", "rusty pipes", False),
            ("Python", "Senior Python-разработчик", True),
            ("Go", "Go-разработчик, удалённо", True),
            ("C", "C-suite leadership", False),
        ],
    )
    def test_term_boundaries(self, term: str, text: str, found: bool) -> None:
        assert bool(_pattern(term).search(text)) is found

    def test_synonym_satisfies_an_or_group(self, strategy: SeekerStrategy) -> None:
        match = SkillMatcher(strategy).match("Python on Postgres")
        assert match.gate_passed
        assert match.or_groups[0].term == "Postgres"
        assert not match.or_groups[0].canonical

    def test_partial_match_passes_the_gate(self, strategy: SeekerStrategy) -> None:
        match = SkillMatcher(strategy).match("Java and MySQL")
        assert match.missing_must_haves == ["Python"]
        assert match.gate_passed
        assert not match.complete

    def test_no_required_skill_fails_the_gate(self, strategy: SeekerStrategy) -> None:
        assert not SkillMatcher(strategy).match("Java and Oracle").gate_passed

    def test_a_must_have_inside_an_or_group_is_not_also_required_alone(
        self, strategy: SeekerStrategy
    ) -> None:
        either = strategy.model_copy(
            update={
                "must_have_skills": ["Python", "C++"],
                "must_have_or_groups": [["Python", "C++"]],
            }
        )

        match = SkillMatcher(either).match("Python services")

        assert match.complete
        assert match.missing_must_haves == []


JAVA_POSTING = "We build our services in Java and Oracle. " * 12


class TestScreener:
    def test_kept_listings_come_newest_first(self, strategy: SeekerStrategy) -> None:
        screening = ListingScreener(ScreenRules.for_seeker(strategy, 7, []), TODAY).screen(
            [
                scouted("telegram", url="https://t.me/a/1", title="Old", posted_date="2026-11-09"),
                scouted(url="https://a.example/2", title="New", posted_date="2026-11-14"),
                scouted(url="https://a.example/3", title="Undated", posted_date=None),
            ]
        )
        assert [item.title for item in screening.kept] == ["New", "Old", "Undated"]

    def test_a_short_post_naming_no_required_skill_is_excluded(
        self, strategy: SeekerStrategy
    ) -> None:
        snippet = scouted(
            url="https://a.example/5", title="Backend", summary_snippet="Remote role."
        )

        screening = ListingScreener(ScreenRules.for_seeker(strategy, 7, []), TODAY).screen(
            [snippet]
        )

        assert [e.reason for e in screening.excluded] == ["missing_must_have"]
        assert screening.kept == []

    def test_a_short_post_naming_a_required_skill_is_kept(self, strategy: SeekerStrategy) -> None:
        snippet = scouted(
            url="https://a.example/6", title="Backend", summary_snippet="Python, remote EU."
        )

        screening = ListingScreener(ScreenRules.for_seeker(strategy, 7, []), TODAY).screen(
            [snippet]
        )

        assert [item.key for item in screening.kept] == ["https://a.example/6"]

    def test_a_listing_applying_on_a_refused_site_is_excluded(
        self, strategy: SeekerStrategy
    ) -> None:
        hh = "https://hh.ru/vacancy/139418184"
        rules = ScreenRules.for_seeker(strategy, 7, ["https://www.HH.ru/", " "])
        screening = ListingScreener(rules, TODAY).screen(
            [
                scouted("telegram", url="https://t.me/jobs/1", title="A", apply_url=hh),
                scouted(
                    "telegram",
                    url="https://t.me/jobs/2",
                    title="B",
                    apply_url="https://spb.hh.ru/v/1",
                ),
                scouted(
                    "telegram",
                    url="https://t.me/jobs/3",
                    title="C",
                    apply_url="https://hh.ru/vacancy/3",
                    telegram_contact={
                        "handle": "recruiter",
                        "name": None,
                        "quote": "write @recruiter",
                    },
                ),
                scouted(url="https://a.example/4", title="D", apply_url="https://ohh.ru/jobs/4"),
            ]
        )

        assert [(e.reason, e.detail) for e in screening.excluded] == [
            ("apply_site", "applies on hh.ru"),
            ("apply_site", "applies on hh.ru"),
        ]
        assert sorted(item.key for item in screening.kept) == [
            "https://a.example/4",
            "https://t.me/jobs/3",
        ]

    def test_each_gate_names_its_reason(self, strategy: SeekerStrategy) -> None:
        screening = ListingScreener(ScreenRules.for_seeker(strategy, 7, []), TODAY).screen(
            [
                scouted(),
                scouted(url="https://a.example/1", title="Old", posted_date="2026-10-01"),
                scouted(url="https://a.example/2", company="BetCo", summary_snippet="gambling"),
                scouted(url="https://a.example/3", title="QA", location_string="Remote - US"),
                scouted(url="https://a.example/4", title="Java", summary_snippet=JAVA_POSTING),
            ]
        )
        assert [item.key for item in screening.kept] == ["https://jobs.acme.example/backend"]
        assert screening.kept[0].eligibility == "yes"
        reasons = {e.listing.url: (e.reason, e.detail) for e in screening.excluded}
        assert reasons == {
            "https://a.example/1": ("stale", "posted 2026-10-01"),
            "https://a.example/2": ("industry_blocklist", "gambling"),
            "https://a.example/3": ("location_mismatch", "Remote - US"),
            "https://a.example/4": (
                "missing_must_have",
                "names none of: Python, PostgreSQL or MySQL",
            ),
        }


class TestStackGate:
    @pytest.mark.parametrize(
        ("main", "kept"),
        [
            (["Python", "Django"], True),
            (["Go", "Postgres"], True),
            (["Go", "Kubernetes"], False),
            ([], True),
        ],
        ids=["required-skill", "synonym-of-or-group", "mention-only", "judge-unsure"],
    )
    def test_a_required_skill_must_be_among_the_main_ones(
        self, strategy: SeekerStrategy, main: list[str], kept: bool
    ) -> None:
        job = listing()

        excluded = StackGate(strategy).check(job, judgment(job.key, primary_stack=main))

        assert (excluded is None) is kept
        if excluded:
            assert (excluded.reason, excluded.detail) == (
                "secondary_stack",
                "mainly Go, Kubernetes",
            )

    def test_an_unjudged_listing_is_kept(self, strategy: SeekerStrategy) -> None:
        assert StackGate(strategy).check(listing(), None) is None
