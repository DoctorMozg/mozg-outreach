"""A visible Chrome on the app's own profile, where the applicant reviews and submits forms."""

import asyncio
import contextlib
import logging
import re
import shutil
import tempfile
from pathlib import Path
from urllib.parse import urldefrag

from playwright.async_api import BrowserContext, Page, Playwright, async_playwright
from playwright.async_api import Error as PlaywrightError
from playwright.async_api import TimeoutError as PlaywrightTimeoutError

from mozg_outreach.apply.ats import GENERIC, ats_for, form_url
from mozg_outreach.apply.desk import ApplyAgents, OnSent
from mozg_outreach.apply.filler import Application, FormFiller
from mozg_outreach.apply.finder import FormFinder
from mozg_outreach.apply.form import (
    ACTION_MS,
    FormError,
    apply_link,
    page_controls,
    press,
    wait_for_form,
)
from mozg_outreach.apply.models import FillReport, FormFinderInput

logger = logging.getLogger(__name__)

CONFIRMATION = re.compile(
    r"thank(s| you) for (applying|your application|submitting)|"
    r"application (was |has been )?(submitted|received|sent)|"
    r"we('ve| have) received your application",
    re.IGNORECASE,
)
WATCH_SECONDS = 2.0
OPEN_MS = 30_000
# Ads, trackers and lazy images can keep a page from ever finishing; the form is there long before.
SETTLE_MS = 10_000
# Single-page apps fetch the form after the page loads; Ashby's takes about two seconds.
FORM_SECONDS = 15.0


class ApplyBrowser:
    """One headed persistent context; each item gets its own tab, kept open for the applicant."""

    def __init__(self, profile: Path, channel: str = "chrome", *, headless: bool = False) -> None:
        self._profile = profile
        self._channel = channel
        self._headless = headless  # tests only; the applicant needs to see the form
        self._lock = asyncio.Lock()
        self._playwright: Playwright | None = None
        self._context: BrowserContext | None = None
        self._pages: dict[int, Page] = {}
        self._watchers: dict[int, asyncio.Task[None]] = {}
        # The browser reads an upload from disk when the form is sent, so files live with the tab.
        self._files: dict[int, Path] = {}

    async def prepare(
        self, item_id: int, url: str, application: Application, agents: ApplyAgents, on_sent: OnSent
    ) -> FillReport:
        await self.close(item_id)
        context = await self._started()
        page = await context.new_page()
        self._pages[item_id] = page
        files = self._files[item_id] = Path(tempfile.mkdtemp(prefix=f"mozg-apply-{item_id}-"))
        await _open(page, url)
        await _follow_apply_link(page)
        found = (
            []
            if await wait_for_form(page, FORM_SECONDS)
            else await _find_form(page, application, agents.finder)
        )
        report = await FormFiller(agents.answerer).fill(page, application, files)
        report = report.model_copy(update={"concerns": [*found, *report.concerns]})
        await page.bring_to_front()
        self._watchers[item_id] = asyncio.create_task(self._watch(item_id, page, on_sent))
        return report

    async def close(self, item_id: int) -> None:
        watcher = self._watchers.pop(item_id, None)
        if watcher is not None:
            watcher.cancel()
        page = self._pages.pop(item_id, None)
        if page is not None and not page.is_closed():
            await page.close()
        files = self._files.pop(item_id, None)
        if files is not None:
            shutil.rmtree(files)

    async def stop(self) -> None:
        # A closed window drops its pages, but their files still wait here.
        for item_id in self._pages.keys() | self._files.keys():
            await self.close(item_id)
        async with self._lock:
            if self._context is not None:
                with contextlib.suppress(PlaywrightError):
                    await self._context.close()
            if self._playwright is not None:
                await self._playwright.stop()
            self._context = self._playwright = None

    async def _started(self) -> BrowserContext:
        async with self._lock:
            if self._context is None:
                if self._playwright is None:
                    self._playwright = await async_playwright().start()
                self._profile.mkdir(parents=True, exist_ok=True)
                try:
                    context = await self._playwright.chromium.launch_persistent_context(
                        self._profile,
                        channel=self._channel,
                        headless=self._headless,
                        no_viewport=True,
                    )
                except PlaywrightError as exc:
                    raise FormError(
                        f"could not start {self._channel}: {str(exc).splitlines()[0]}"
                    ) from exc
                context.on("close", self._forget)
                self._context = context
                logger.info("opened the application browser on %s", self._profile)
            return self._context

    def _forget(self, _context: BrowserContext) -> None:
        # The applicant closed the window; the next application opens a new one.
        self._context = None
        self._pages.clear()

    async def _watch(self, item_id: int, page: Page, on_sent: OnSent) -> None:
        """Polls the tab for a confirmation, which also catches forms that never navigate."""
        while not page.is_closed():
            await asyncio.sleep(WATCH_SECONDS)
            if any(CONFIRMATION.search(text) for text in await _frame_texts(page)):
                logger.info("item %d: confirmation page at %s", item_id, page.url)
                on_sent(page.url)
                return


async def _follow_apply_link(page: Page) -> None:
    """Opens where a job page's Apply link goes, so a board's job-alert box isn't the form."""
    if ats_for(page.url) is not GENERIC:
        return
    link = await apply_link(page)
    if link is None or urldefrag(link).url == urldefrag(page.url).url:
        return
    logger.info("opening the apply link %s of %s", link, page.url)
    await _open(page, link)


async def _find_form(page: Page, application: Application, finder: FormFinder) -> list[str]:
    """Gets from a job page to its form; returns what the applicant should know about how."""
    controls = await page_controls(page)
    if not controls:
        return ["No form and nothing to open one was found on the page."]
    shot = await page.screenshot(type="png", timeout=ACTION_MS)
    finding = await finder.find(
        FormFinderInput(
            job_title=application.job_title,
            company=application.company,
            page_url=page.url,
            controls=controls,
        ),
        shot,
    )
    control = next((c for c in controls if c.id == finding.control_id), None)
    if control is None:
        logger.info("form finder found no way to the form at %s: %s", page.url, finding.reason)
        return [f"No application form found: {finding.reason}", *finding.concerns]
    logger.info("form finder picked %s %r at %s", control.kind, control.text, page.url)
    if control.kind == "link" and control.href:
        await _open(page, control.href)
    else:
        await press(page, control)
    await wait_for_form(page, FORM_SECONDS)
    note = f"Opened the form through {control.text!r} on the job page."
    return [note, *finding.concerns]


async def _open(page: Page, url: str) -> None:
    """Opens the form's own page; a known system's job page redirects there."""
    await _goto(page, form_url(url))
    # A link often lands on the system's job page after a redirect; the form is one page on.
    landed = form_url(page.url)
    if landed != page.url:
        await _goto(page, landed)


async def _goto(page: Page, url: str) -> None:
    try:
        await page.goto(url, wait_until="domcontentloaded", timeout=OPEN_MS)
    except PlaywrightError as exc:
        raise FormError(f"could not open {url}: {str(exc).splitlines()[0]}") from exc
    try:
        await page.wait_for_load_state("load", timeout=SETTLE_MS)
    except PlaywrightTimeoutError:
        logger.info("%s still loading after %d ms; filling anyway", url, SETTLE_MS)


async def _frame_texts(page: Page) -> list[str]:
    """Body text of every frame: an embedded form confirms inside its iframe."""
    texts: list[str] = []
    for frame in page.frames:
        try:
            texts.append(await frame.locator("body").inner_text(timeout=1_000))
        except PlaywrightError:
            continue  # mid-navigation or detached; the next poll reads it again
    return texts
