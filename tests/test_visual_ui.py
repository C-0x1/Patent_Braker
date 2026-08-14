from __future__ import annotations

import os
import re
import threading
from pathlib import Path

import pytest

pytestmark = pytest.mark.visual

RUN_VISUAL = os.getenv("PATENT_BRAKER_RUN_VISUAL") == "1"
pytest.importorskip("playwright.sync_api")
from playwright.sync_api import Page, sync_playwright  # noqa: E402

from patent_braker.ai_service import AIService  # noqa: E402
from patent_braker.config import AppSettings  # noqa: E402
from patent_braker.project_logic import normalize_multi_proposal  # noqa: E402
from patent_braker import session_store, state as state_module  # noqa: E402
from patent_braker.state import _demo_multi_proposal_acoustic  # noqa: E402
from patent_braker.web_server import create_server  # noqa: E402

pytestmark = [pytest.mark.visual, pytest.mark.skipif(not RUN_VISUAL, reason="set PATENT_BRAKER_RUN_VISUAL=1")]


@pytest.fixture
def live_server():
    server, bootstrap = create_server(settings=AppSettings(autosave_sessions=False))
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
    thread.start()
    try:
        yield server, bootstrap
    finally:
        server.shutdown()
        server.server_close()
        server.context.jobs.shutdown()
        thread.join(timeout=3)


@pytest.fixture
def live_server_with_recent(monkeypatch, tmp_path):
    sessions = tmp_path / "sessions"
    sessions.mkdir(mode=0o700)
    monkeypatch.setattr(session_store, "sessions_directory", lambda: sessions)
    monkeypatch.setattr(state_module, "sessions_directory", lambda: sessions)

    server, bootstrap = create_server(settings=AppSettings(autosave_sessions=False))
    demo = server.context.cases.create_demo()
    session_store.save_project_session(
        demo.to_persisted(),
        claim_text=demo.claim_text,
        target=sessions / "recent-demo.json",
    )
    (sessions / "preserve-me.txt").write_text("not a saved project", encoding="utf-8")

    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
    thread.start()
    try:
        yield server, bootstrap, sessions
    finally:
        server.shutdown()
        server.server_close()
        server.context.jobs.shutdown()
        thread.join(timeout=3)


@pytest.fixture
def live_server_with_mock_generation(monkeypatch):
    def fake_generate(
        self,
        claim_text,
        component_ids,
        analysis,
        prior_candidates,
        *,
        objective="",
        constraints="",
        progress=None,
    ):
        if progress:
            progress(18, "Preparing coordinated candidate", "Visual regression mock is validating the saved mixed-lever plan.")
        proposal = _demo_multi_proposal_acoustic().model_copy(deep=True)
        normalized, candidate_claim, warnings = normalize_multi_proposal(
            claim_text, analysis, list(component_ids), proposal
        )
        if progress:
            progress(98, "Candidate ready", "Every carried-forward atomic and broad lever was addressed.")
        return normalized, candidate_claim, warnings

    monkeypatch.setattr(AIService, "generate_multi_workaround", fake_generate)
    server, bootstrap = create_server(settings=AppSettings(autosave_sessions=False))
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
    thread.start()
    try:
        yield server, bootstrap
    finally:
        server.shutdown()
        server.server_close()
        server.context.jobs.shutdown()
        thread.join(timeout=3)


def _click_lever(page: Page, number: int) -> None:
    page.locator(f'.lever-card:has(.lever-number:text-is("{number}"))').click()


@pytest.fixture(scope="module")
def browser():
    executable = os.getenv("PATENT_BRAKER_CHROMIUM", "/usr/bin/chromium")
    with sync_playwright() as playwright:
        instance = playwright.chromium.launch(
            headless=True,
            executable_path=executable,
            args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"],
        )
        try:
            yield instance
        finally:
            instance.close()


def _new_page(browser, width: int, height: int = 900) -> tuple[Page, list[str], list[str], list[str]]:
    page = browser.new_page(viewport={"width": width, "height": height})
    page.set_default_timeout(10_000)
    page_errors: list[str] = []
    console_errors: list[str] = []
    bad_responses: list[str] = []
    page.on("pageerror", lambda error: page_errors.append(str(error)))
    page.on("console", lambda message: console_errors.append(message.text) if message.type == "error" else None)
    page.on("response", lambda response: bad_responses.append(f"{response.status} {response.url}") if response.status >= 400 else None)
    return page, page_errors, console_errors, bad_responses


def _assert_layout(page: Page, *, label: str) -> None:
    audit = page.evaluate(
        """
        () => {
          const root = document.documentElement;
          const overflow = root.scrollWidth - root.clientWidth;
          const failures = [];
          const visible = (el) => {
            const style = getComputedStyle(el);
            return style.display !== 'none' && style.visibility !== 'hidden' && el.getClientRects().length > 0;
          };
          const inHorizontalScroller = (el) => {
            let parent = el.parentElement;
            while (parent && parent !== document.body) {
              const style = getComputedStyle(parent);
              if ((style.overflowX === 'auto' || style.overflowX === 'scroll') && parent.scrollWidth > parent.clientWidth + 1) return true;
              parent = parent.parentElement;
            }
            return false;
          };
          for (const el of document.querySelectorAll('button, input, textarea, select, summary, [role="tab"]')) {
            if (!visible(el) || inHorizontalScroller(el)) continue;
            const rect = el.getBoundingClientRect();
            if (rect.width <= 0 || rect.height <= 0) continue;
            if (rect.left < -1 || rect.right > window.innerWidth + 1) {
              failures.push(`${el.tagName}:${(el.textContent || el.getAttribute('aria-label') || '').trim().slice(0,80)} @ ${rect.left.toFixed(1)}..${rect.right.toFixed(1)}`);
            }
          }
          const workflow = [...document.querySelectorAll('.workflow-step')].map((el) => ({
            text: el.textContent.trim(), width: el.clientWidth, scroll: el.scrollWidth,
          }));
          const textControls = [...document.querySelectorAll('.mode-button, .tab-button')]
            .filter(visible)
            .map((el) => ({
              text: el.textContent.trim(),
              width: el.clientWidth,
              scrollWidth: el.scrollWidth,
              height: el.clientHeight,
              scrollHeight: el.scrollHeight,
            }));
          const skip = document.querySelector('.skip-link');
          const skipRect = skip ? skip.getBoundingClientRect() : null;
          const skipState = skipRect ? { top: skipRect.top, bottom: skipRect.bottom, active: document.activeElement === skip } : null;
          return { overflow, failures, workflow, textControls, skipState };
        }
        """
    )
    assert audit["overflow"] <= 1, f"{label}: document overflowed horizontally by {audit['overflow']}px"
    assert not audit["failures"], f"{label}: visible controls clipped: {audit['failures']}"
    assert all(item["scroll"] <= item["width"] + 1 for item in audit["workflow"]), f"{label}: workflow copy clipped: {audit['workflow']}"
    assert all(
        item["scrollWidth"] <= item["width"] + 1 and item["scrollHeight"] <= item["height"] + 1
        for item in audit["textControls"]
    ), f"{label}: mode/tab copy clipped: {audit['textControls']}"
    if audit["skipState"] and not audit["skipState"]["active"]:
        assert audit["skipState"]["bottom"] <= 0, f"{label}: skip link was visible without keyboard focus: {audit['skipState']}"


def _capture(page: Page, name: str) -> None:
    target = os.getenv("PATENT_BRAKER_VISUAL_OUTPUT")
    if not target:
        return
    directory = Path(target)
    directory.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(directory / f"{name}.png"), full_page=True)


def _open_demo(page: Page, bootstrap: str) -> None:
    response = page.goto(bootstrap, wait_until="networkidle")
    assert response and response.status == 200
    page.get_by_role("tab", name="Try the offline demo").click()
    page.get_by_role("button", name="Try the offline demo").click()
    page.wait_for_url(re.compile(r"/workbench/"))
    page.get_by_role("heading", name="Select everything you want to change").wait_for(state="visible", timeout=10_000)


@pytest.mark.parametrize("width", [280, 320, 360, 430, 768, 1024, 1440])
def test_home_is_minimal_responsive_and_complete(live_server, browser, width: int) -> None:
    _, bootstrap = live_server
    page, page_errors, console_errors, bad_responses = _new_page(browser, width)
    try:
        response = page.goto(bootstrap, wait_until="networkidle")
        assert response and response.status == 200
        assert page.get_by_role("heading", name="What would you like to accomplish?").is_visible()
        assert page.get_by_label("Patent URL").get_attribute("placeholder") == "Paste patent URL"
        for label in ("Review a patent", "Strategic review", "Paste claim text instead", "Try the offline demo"):
            assert page.get_by_role("tab", name=label).is_visible()
        for label in ("Open", "Choose", "Compare"):
            assert page.get_by_text(label, exact=True).first.is_visible()
        _assert_layout(page, label=f"home-{width}")
        _capture(page, f"home_{width}")
        assert not page_errors
        assert not console_errors
        assert not bad_responses
    finally:
        page.close()


@pytest.mark.parametrize("scale", [1.25, 1.5, 2.0])
def test_home_survives_large_text(live_server, browser, scale: float) -> None:
    _, bootstrap = live_server
    page, page_errors, console_errors, bad_responses = _new_page(browser, 360, 1000)
    try:
        page.goto(bootstrap, wait_until="networkidle")
        page.evaluate("scale => { document.documentElement.style.fontSize = `${16 * scale}px`; }", scale)
        page.wait_for_timeout(100)
        _assert_layout(page, label=f"home-text-{scale}")
        assert page.get_by_role("heading", name="What would you like to accomplish?").is_visible()
        _capture(page, f"home_360_text_{str(scale).replace('.', '_')}")
        assert not page_errors
        assert not console_errors
        assert not bad_responses
    finally:
        page.close()


@pytest.mark.parametrize("width", [280, 360, 768, 1440])
def test_demo_project_views_and_mixed_lever_workflow(live_server, browser, width: int) -> None:
    _, bootstrap = live_server
    page, page_errors, console_errors, bad_responses = _new_page(browser, width, 1000)
    try:
        _open_demo(page, bootstrap)
        assert page.get_by_role("heading", name="Select everything you want to change").is_visible()
        _assert_layout(page, label=f"demo-map-{width}")
        _capture(page, f"demo_map_{width}")

        # Select one atomic and one broad lever in the same plan.
        page.locator(".lever-card").first.click()
        page.get_by_role("tab", name="Broad architecture").click()
        page.locator(".lever-card").first.click()
        tray = page.locator(".selection-tray")
        assert "1 atomic" in tray.inner_text()
        assert "1 broad" in tray.inner_text()
        page.get_by_role("button", name="Create design plan").click()
        dialog = page.get_by_role("dialog")
        assert dialog.is_visible()
        assert "carried forward automatically" in dialog.inner_text()
        assert "2 selected · 1 atomic · 1 broad" in dialog.inner_text()
        assert dialog.locator(".selected-preview .selection-chip").count() == 2
        assert dialog.locator('.modal-lever-list input[type="checkbox"]:checked').count() == 2
        _assert_layout(page, label=f"workstream-modal-{width}")
        _capture(page, f"workstream_modal_{width}")
        page.get_by_role("button", name="Close dialog").click()

        for view in ("Design plans", "History", "Assemble", "Intelligence", "Prior art", "Filing readiness"):
            page.get_by_role("button", name=re.compile(rf"^{re.escape(view)}(?:\s|$)")).click()
            page.wait_for_timeout(80)
            _assert_layout(page, label=f"{view}-{width}")
        _capture(page, f"filing_readiness_{width}")

        page.get_by_role("button", name=re.compile(r"^Design plans(?:\s|$)")).click()
        page.locator(".candidate-mini").first.click()
        assert page.get_by_role("dialog").is_visible()
        for tab in ("Compare", "Engineering", "Risk & uncertainty", "Clean claim"):
            page.get_by_role("tab", name=tab).click()
            _assert_layout(page, label=f"candidate-{tab}-{width}")
        _capture(page, f"candidate_modal_{width}")
        assert not page_errors
        assert not console_errors
        assert not bad_responses
    finally:
        page.close()



def test_selected_levers_carry_into_plan_and_save_generate_uses_created_workstream(
    live_server_with_mock_generation, browser
) -> None:
    _, bootstrap = live_server_with_mock_generation
    page, page_errors, console_errors, bad_responses = _new_page(browser, 1024, 1000)
    try:
        _open_demo(page, bootstrap)

        # Match the user's reported path: select several atomic and broad levers
        # from the searchable map, then create one coordinated design plan.
        search = page.get_by_label("Search design levers")
        search.fill("optical emitter")
        _click_lever(page, 1)
        assert page.get_by_label("Search design levers").input_value() == "optical emitter"
        assert page.locator(".lever-list .lever-card:visible").count() == 1
        page.get_by_label("Search design levers").fill("")
        _click_lever(page, 5)
        page.get_by_role("tab", name="Broad architecture").click()
        _click_lever(page, 13)
        _click_lever(page, 14)

        tray = page.locator(".selection-tray")
        assert "4 design levers selected" in tray.inner_text()
        assert "2 atomic · 2 broad" in tray.inner_text()
        page.get_by_role("button", name="Create design plan").click()

        dialog = page.get_by_role("dialog")
        assert dialog.is_visible()
        assert dialog.get_by_role("heading", name="Create a design plan").is_visible()
        assert "carried forward automatically" in dialog.inner_text()
        assert "4 selected · 2 atomic · 2 broad" in dialog.inner_text()
        chips = dialog.locator(".selected-preview .selection-chip")
        assert chips.count() == 4
        chip_text = " ".join(chips.all_inner_texts())
        for number in (1, 5, 13, 14):
            assert f"#{number}" in chip_text
        assert dialog.locator('.modal-lever-list input[type="checkbox"]:checked').count() == 4
        assert dialog.get_by_label("Plan name").input_value()

        dialog.get_by_label("Plan name").fill("Pilot mixed-lever plan")
        dialog.get_by_label("Desired result").fill("Preserve the distance result while changing the carrier and sensing architecture.")
        dialog.get_by_label("Constraints").fill("Retain outdoor robustness, bounded latency, and manufacturable components.")
        dialog.get_by_role("button", name="Save and generate").click()

        page.get_by_role("heading", name="Design plans").wait_for(state="visible", timeout=10_000)
        card = page.locator(".workstream-card").filter(has_text="Pilot mixed-lever plan")
        card.wait_for(state="visible", timeout=10_000)
        assert "2 atomic · 2 broad" in card.inner_text()
        card.locator(".candidate-mini").first.wait_for(state="visible", timeout=15_000)
        assert "That design workstream no longer exists" not in page.locator("body").inner_text()
        assert not page.locator(".toast.error").count()
        _capture(page, "plan_saved_and_generated_1024")

        # The plan editor must load the same saved selection and user-entered
        # objective/constraints rather than making the user select everything again.
        card.get_by_role("button", name="Edit").click()
        edit_dialog = page.get_by_role("dialog")
        assert edit_dialog.get_by_role("heading", name="Update design plan").is_visible()
        assert "4 selected · 2 atomic · 2 broad" in edit_dialog.inner_text()
        assert edit_dialog.get_by_label("Plan name").input_value() == "Pilot mixed-lever plan"
        assert "Preserve the distance result" in edit_dialog.get_by_label("Desired result").input_value()
        assert "outdoor robustness" in edit_dialog.get_by_label("Constraints").input_value()
        edit_dialog.get_by_role("button", name="Close dialog").click()

        # Returning to the claim map keeps the last coordinated selection visible.
        page.get_by_role("button", name=re.compile(r"^Claim map(?:\s|$)")).click()
        assert "4 design levers selected" in page.locator(".selection-tray").inner_text()
        _assert_layout(page, label="carried-selection-after-save-generate")
        assert not page_errors
        assert not console_errors
        assert not bad_responses
    finally:
        page.close()


def test_plan_save_is_idempotent_under_double_click(live_server, browser) -> None:
    _, bootstrap = live_server
    page, page_errors, console_errors, bad_responses = _new_page(browser, 768, 900)
    try:
        _open_demo(page, bootstrap)
        _click_lever(page, 1)
        page.get_by_role("button", name="Create design plan").click()
        dialog = page.get_by_role("dialog")
        dialog.get_by_label("Plan name").fill("Double-submit guard plan")
        dialog.get_by_role("button", name="Save plan").dblclick(delay=10)
        page.get_by_role("heading", name="Design plans").wait_for(state="visible", timeout=10_000)
        assert page.locator(".workstream-card").filter(has_text="Double-submit guard plan").count() == 1
        assert not page.locator(".toast.error").count()
        assert not page_errors
        assert not console_errors
        assert not bad_responses
    finally:
        page.close()

def test_keyboard_skip_link_and_candidate_tabs(live_server, browser) -> None:
    _, bootstrap = live_server
    page, page_errors, console_errors, bad_responses = _new_page(browser, 360, 1000)
    try:
        page.goto(bootstrap, wait_until="networkidle")
        page.keyboard.press("Tab")
        assert page.locator(".skip-link").evaluate("el => document.activeElement === el")
        assert page.locator(".skip-link").evaluate("el => getComputedStyle(el).opacity === '1'")
        page.keyboard.press("Enter")
        page.wait_for_timeout(50)
        assert page.evaluate("document.activeElement && document.activeElement.id") == "main-content"

        _open_demo(page, bootstrap)
        page.get_by_role("button", name=re.compile(r"^Design plans(?:\s|$)")).click()
        page.locator(".candidate-mini").first.click()
        page.get_by_role("tab", name="Compare").focus()
        page.keyboard.press("ArrowRight")
        page.wait_for_timeout(30)
        assert page.get_by_role("tab", name="Engineering").evaluate("el => document.activeElement === el")
        page.keyboard.press("End")
        page.wait_for_timeout(30)
        assert page.get_by_role("tab", name="Clean claim").evaluate("el => document.activeElement === el")
        _assert_layout(page, label="keyboard-candidate-tabs")
        assert not page_errors
        assert not console_errors
        assert not bad_responses
    finally:
        page.close()


@pytest.mark.parametrize("scale", [1.5, 2.0])
def test_project_survives_large_text(live_server, browser, scale: float) -> None:
    _, bootstrap = live_server
    page, page_errors, console_errors, bad_responses = _new_page(browser, 360, 1000)
    try:
        _open_demo(page, bootstrap)
        page.evaluate("scale => { document.documentElement.style.fontSize = `${16 * scale}px`; }", scale)
        page.wait_for_timeout(100)
        for view in ("Claim map", "Design plans", "History", "Assemble", "Intelligence", "Prior art", "Filing readiness"):
            page.get_by_role("button", name=re.compile(rf"^{re.escape(view)}(?:\s|$)")).click()
            page.wait_for_timeout(50)
            _assert_layout(page, label=f"project-text-{scale}-{view}")
        assert not page_errors
        assert not console_errors
        assert not bad_responses
    finally:
        page.close()

@pytest.mark.parametrize("width", [280, 1024])
def test_recent_projects_can_be_cleared_safely_and_responsively(live_server_with_recent, browser, width: int) -> None:
    _, bootstrap, sessions = live_server_with_recent
    page, page_errors, console_errors, bad_responses = _new_page(browser, width, 1000)
    try:
        response = page.goto(bootstrap, wait_until="networkidle")
        assert response and response.status == 200
        recent = page.locator(".recent-section")
        recent.get_by_role("heading", name="Recent projects").wait_for(state="visible")
        assert recent.locator(".recent-card").count() == 1
        _assert_layout(page, label=f"recent-projects-{width}")

        # The same safe action is discoverable from Settings without crowding
        # the minimal entrance page.
        page.get_by_role("button", name="Settings").click()
        settings_dialog = page.get_by_role("dialog")
        assert settings_dialog.get_by_text("Local project history", exact=True).is_visible()
        assert settings_dialog.get_by_role("button", name="Clear recent projects…").is_visible()
        _assert_layout(page, label=f"settings-cleanup-{width}")
        settings_dialog.get_by_role("button", name="Close dialog").click()

        recent.get_by_role("button", name="Clear recent projects").click()
        dialog = page.get_by_role("dialog")
        assert dialog.get_by_role("heading", name="Clear recent projects?").is_visible()
        assert "OpenAI_API_Key" in dialog.inner_text()
        assert "settings" in dialog.inner_text()
        _assert_layout(page, label=f"clear-recent-confirm-{width}")
        _capture(page, f"clear_recent_projects_{width}")
        dialog.get_by_role("button", name="Clear recent projects", exact=True).click()

        page.get_by_text("1 saved recent project cleared.", exact=True).wait_for(state="visible")
        page.get_by_role("heading", name="Recent projects").wait_for(state="detached")
        assert not (sessions / "recent-demo.json").exists()
        assert (sessions / "preserve-me.txt").read_text(encoding="utf-8") == "not a saved project"
        _assert_layout(page, label=f"recent-projects-cleared-{width}")

        # A real page reload must reconstruct the empty list from disk instead
        # of only hiding the cards in the current JavaScript state.
        page.reload(wait_until="networkidle")
        assert page.get_by_role("heading", name="Recent projects").count() == 0
        assert page.get_by_label("Patent URL").get_attribute("placeholder") == "Paste patent URL"
        _assert_layout(page, label=f"recent-projects-cleared-reload-{width}")
        assert not page_errors
        assert not console_errors
        assert not bad_responses
    finally:
        page.close()

