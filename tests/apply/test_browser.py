import asyncio
import tempfile
import threading
import time
from collections.abc import Iterator
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import ClassVar

import pytest

from mozg_outreach.apply import browser as apply_browser
from mozg_outreach.apply.browser import ApplyBrowser
from tests.apply.conftest import PAGE_DIR, ScriptedFinder, agents, application
from tests.browser.conftest import requires_chrome

pytestmark = requires_chrome


class QuietHandler(SimpleHTTPRequestHandler):
    posts: ClassVar[list[str]] = []

    def log_message(self, format: str, *args: object) -> None:
        pass

    def do_POST(self) -> None:
        QuietHandler.posts.append(self.path)
        self.send_response(204)
        self.end_headers()

    def do_GET(self) -> None:
        if self.path == "/never-loads.png":
            time.sleep(20)  # an ad or tracker that keeps the page's load event from firing
            return
        super().do_GET()


@pytest.fixture(autouse=True)
def quick_form_wait(monkeypatch: pytest.MonkeyPatch) -> None:
    # Pages without a form wait this long before the finder runs; late_form.html needs 1.2 s.
    monkeypatch.setattr(apply_browser, "FORM_SECONDS", 3.0)


@pytest.fixture(scope="module")
def pages() -> Iterator[str]:
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=str(PAGE_DIR)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()


async def test_fills_in_the_profile_and_reports_the_confirmation(
    pages: str, tmp_path: Path
) -> None:
    browser = ApplyBrowser(tmp_path / "profile", headless=True)
    sent: asyncio.Queue[str] = asyncio.Queue()
    try:
        report = await browser.prepare(
            7, f"{pages}/spa_form.html", application(), agents(), sent.put_nowait
        )
        assert [f.label for f in report.filled] == ["Full name", "Email"]

        confirmed = await asyncio.wait_for(sent.get(), timeout=10)

        assert confirmed == f"{pages}/spa_form.html"
        assert (tmp_path / "profile").is_dir()
    finally:
        await browser.stop()


async def test_a_page_that_never_finishes_loading_is_filled_anyway(
    pages: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(apply_browser, "SETTLE_MS", 300)
    browser = ApplyBrowser(tmp_path / "profile", headless=True)
    try:
        report = await asyncio.wait_for(
            browser.prepare(8, f"{pages}/slow_assets.html", application(), agents(), print),
            timeout=10,
        )

        assert [f.label for f in report.filled] == ["Full name", "Email"]
    finally:
        await browser.stop()


async def test_a_job_page_opens_its_apply_link_before_filling(pages: str, tmp_path: Path) -> None:
    browser = ApplyBrowser(tmp_path / "profile", headless=True)
    try:
        report = await browser.prepare(9, f"{pages}/job_page.html", application(), agents(), print)

        assert report.url == f"{pages}/spa_form.html"
        assert [f.label for f in report.filled] == ["Full name", "Email"]
    finally:
        await browser.stop()


async def test_a_board_page_opens_its_apply_link_instead_of_its_alert_box(
    pages: str, tmp_path: Path
) -> None:
    browser = ApplyBrowser(tmp_path / "profile", headless=True)
    try:
        report = await browser.prepare(
            10, f"{pages}/board_page.html", application(), agents(), print
        )

        assert report.url == f"{pages}/spa_form.html"
        assert [f.label for f in report.filled] == ["Full name", "Email"]
    finally:
        await browser.stop()


async def test_uploads_stay_on_disk_until_the_application_closes(
    pages: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    temp = tmp_path / "tmp"
    temp.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(temp))
    browser = ApplyBrowser(tmp_path / "profile", headless=True)
    try:
        report = await browser.prepare(
            12, f"{pages}/upload_form.html", application(), agents(), print
        )
        assert "Resume/CV" in {f.label for f in report.filled}
        [files] = temp.iterdir()
        assert (files / "Max Example CV.pdf").read_bytes() == application().cv_pdf

        await browser.close(12)

        assert not files.exists()
    finally:
        await browser.stop()


async def test_a_form_the_page_fetches_after_loading_is_waited_for(
    pages: str, tmp_path: Path
) -> None:
    finder = ScriptedFinder(None)
    browser = ApplyBrowser(tmp_path / "profile", headless=True)
    try:
        report = await browser.prepare(
            13, f"{pages}/late_form.html", application(), agents(finder=finder), print
        )

        assert [f.label for f in report.filled] == ["Full name", "Email"]
        assert finder.asked == [], "a form still loading is not a page without one"
    finally:
        await browser.stop()


class TestFormFinder:
    async def test_a_tab_the_finder_picks_opens_the_form_and_nothing_is_posted(
        self, pages: str, tmp_path: Path
    ) -> None:
        finder = ScriptedFinder("Application")
        browser = ApplyBrowser(tmp_path / "profile", headless=True)
        try:
            report = await browser.prepare(
                10, f"{pages}/tab_page.html", application(), agents(finder=finder), print
            )

            assert [f.label for f in report.filled] == ["Full name", "Email"]
            assert report.concerns[0] == "Opened the form through 'Application' on the job page."
            [(asked, shot)] = finder.asked
            assert shot.startswith(b"\x89PNG")
            assert ("tab", "Application") in {(c.kind, c.text) for c in asked.controls}
            assert QuietHandler.posts == [], "the page's background post was blocked"
        finally:
            await browser.stop()

    async def test_when_the_finder_sees_no_way_in_nothing_is_filled(
        self, pages: str, tmp_path: Path
    ) -> None:
        browser = ApplyBrowser(tmp_path / "profile", headless=True)
        try:
            report = await browser.prepare(
                11, f"{pages}/tab_page.html", application(), agents(), print
            )

            assert report.filled == []
            assert report.concerns[0] == "No application form found: scripted"
        finally:
            await browser.stop()
