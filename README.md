<p align="center"><img src="assets/hero/mozg-outreach.webp" alt="mozg-outreach: find leads, score them, draft letters in your voice" width="100%"></p>

# mozg-outreach

<p align="center">
  <a href="https://github.com/DoctorMozg/mozg-outreach/releases"><img src="https://img.shields.io/github/v/release/DoctorMozg/mozg-outreach?sort=semver&amp;logo=github&amp;label=release&amp;style=flat" alt="GitHub release" /></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/Python-3.12%2B-1D5EAA?style=flat&amp;logo=python" alt="Python: 3.12+" /></a>
  <a href="#quick-start"><img src="https://img.shields.io/badge/Linux-505C69?style=flat&amp;logo=linux" alt="platform: Linux" /></a>
  <a href="#data-sources"><img src="https://img.shields.io/badge/Leads%20%2B%20jobs-6445A3?style=flat" alt="search: leads + jobs" /></a>
  <a href="#sending-from-gmail"><img src="https://img.shields.io/badge/Drafts%20only-126B67?style=flat" alt="Drafts only" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-GPL--3.0--or--later-1D5EAA?style=flat" alt="License: GPL-3.0-or-later" /></a>
</p>

A local web service with a React UI for outreach. In `biz` mode it finds client companies. In `seeker` mode it finds job openings and freelance gigs for one person. Either way it scores what it finds, enriches the leads you pick and drafts letters in your own voice. The AI steps run on your locally installed Claude Code through the Claude Agent SDK, using your subscription login. Drafts only: it never sends anything.

<p align="center"><img src="assets/gifs/overview.gif" alt="Animation: a brief feeds search, leads are scored, the best one is enriched and becomes a draft letter that is only drafted, never sent" width="100%"></p>

```mermaid
flowchart LR
    B["Brief<br/>+ facts"]:::brief --> F["AI report fields<br/>(biz)"]:::ai
    B --> S["Sources"]:::src
    F --> S
    S --> R["Run<br/>strategy gate"]:::run
    R --> P["Scored report"]:::run
    P --> E["Enrich<br/>chosen leads"]:::ai
    E --> L["Letters, naturalized<br/>to your voice"]:::letter
    P -. "people, companies" .-> G[("Registry<br/>shared by all projects")]:::reg
    E -.-> G
    classDef brief fill:#fff8c5,stroke:#9a6700,color:#9a6700
    classDef ai fill:#fbefff,stroke:#8250df,color:#8250df
    classDef src fill:#ddf4ff,stroke:#0969da,color:#0969da
    classDef run fill:#dafbe1,stroke:#1a7f37,color:#1a7f37
    classDef letter fill:#fff1e5,stroke:#bc4c00,color:#bc4c00
    classDef reg fill:#eaeef2,stroke:#57606a,color:#57606a
```

- **Project = brief.** You write a brief, or let the AI draft it from your company's website (biz) or your CV (seeker). For biz projects the AI also proposes the report fields, and you edit and accept them. A brief can carry facts about you or your company that its fields have no place for. Agents and letters use them.
- **A gate before the search.** A run pauses at a strategy approval gate, so you can edit the plan before anything is searched.
- **Scores computed in Python.** Agents return per-axis features with a reason each. Weights are stored per project, and no model computes a composite score.
- **Evidence on every field.** Each extracted value links to its source and a quote. Contact data comes from a fetched page or a provider, never from the model, and a guessed email is labelled `guessed`.
- **Seeker scopes.** A seeker project searches salaried jobs, freelance gigs or both, each with its own recency window and size.
- **Letters in your voice.** Cover letters, proposals, emails and DMs are rewritten toward a profile built from your writing samples and style rules. Python then checks word budget, preserved entities, salutation, sign-off and punctuation, and reverts a rewrite that damaged the draft.
- **One registry.** People and companies from all projects live in one global registry with profiles, the sources each was seen in, merge suggestions and a graph. Exact identifiers merge automatically. Fuzzy matches are only suggested.
- **Local and keyless.** The server binds to `127.0.0.1`. There is no Anthropic API key.

## Quick start

Requires Python 3.12 and [uv](https://docs.astral.sh/uv/), Node.js with npm to build the UI, and Claude Code installed and logged in.

```bash
uv sync
npm --prefix ui ci --ignore-scripts
npm --prefix ui run build
uv run mozg-outreach
```

Open <http://127.0.0.1:8742>. The server has no auth, because it drives your Claude Code login. If `ui/dist` is missing, the API starts without the UI.

> [!WARNING]
> If `ANTHROPIC_API_KEY` is set in the environment, agent runs bill the API instead of your subscription. The service logs a warning at startup when it sees one.

**Contents:** [Workflow](#a-typical-biz-workflow) · [Sending from Gmail](#sending-from-gmail) · [Data sources](#data-sources) · [Telegram](#telegram) · [Configuration](#configuration) · [Cost](#cost) · [Development](#development) · [License and origin](#license-and-origin)

## A typical biz workflow

1. Open **Projects**, create a project in `biz` mode and fill in the brief. On the **Brief** tab, **Write with AI** drafts it from your company's website. Add an optional note (goal, target regions, companies to avoid). The draft fills the form unsaved, so check it and press Save.
1. On the **Fields** tab, propose fields, edit them and accept the version. Biz projects only. **Write with AI** already drafts a proposal, which waits here for review.
1. On the **Sources** tab, check that web search is listed (every project gets it by default).
1. On **Runs**, start a run. When it shows `awaiting_gate`, review the strategy, edit it if needed and approve.
1. When the run finishes, open the **Report** tab. Leads are scored, and each field links to its source and a quote.
1. Open a lead and click **Enrich**. It researches the company, plans who to contact, how and when, and drafts a letter for each email or LinkedIn step. Edit a draft or ask for a change, and mark each step done as you make it: the list shows the next step and how many days are left. Tick several leads in the list to enrich or re-plan them together.
1. Browse **Registry** for people and companies, their sources, merge suggestions and the graph.

<p align="center"><img src="assets/gifs/strategy-gate.gif" alt="Animation: a run pauses at the strategy gate, the user edits the strategy and approves, then scored leads appear sorted in the report" width="100%"></p>

Before step 6, open **Voice** and paste messages you wrote yourself, per channel (`email`, `dm`, `cover_letter`, `proposal`). Add style rules, one per line, and build the profile. Your rules win over inferred style. Set your name and tone (`warm`, `neutral` or `formal`) in the **Sender** section of the Brief tab: they pick the salutation and sign-off of every letter.

<p align="center"><img src="assets/gifs/voice-checks.gif" alt="Animation: a stiff draft is rewritten toward the user's voice and Python checks word budget, entities, salutation, sign-off and punctuation; a rewrite that drops a name is reverted" width="100%"></p>

Two more parts of the biz brief need filling in before you enrich. **Signature** (title, company, website, LinkedIn, phone, postal address, privacy URL) goes under the sign-off of every email, after naturalizing. **Things you can send** (name, about, URL) are the only offers that letters and the approach planner make, apart from a short note on how you would approach the problem.

Every first email to a person ends with a line offering to stop writing, and so does every letter to a Gulf (GCC) company. First emails to EU and UK companies also link your privacy URL when it is set. For German companies, the review notes warn that cold B2B email needs prior consent (section 7 UWG).

Seeker projects work the same way without the fields step. **Write with AI** takes your CV pasted as text instead of a URL, and the brief picks jobs, gigs or both. Gigs have no enrich action: you go straight from a gig to its proposal.

The project page also has a **Delete project** button. After a second click it removes the project's runs, report and drafts. People and companies stay in the registry.

## Sending from Gmail

The app never sends. It puts email letters into your Gmail Drafts, and you send them from Gmail.

1. Set the two Gmail variables below and restart the service.
1. Open an email letter and click **Put in Gmail drafts**. A guessed address needs one more confirm click. A cover letter written for an email address goes in the same way, with the CV picked for the job attached as a PDF.
1. Send the draft from Gmail. A poller checks the threads every 5 minutes and logs sent, replied and bounced on the lead. An auto-reply is logged as out of office, and the thread stays watched.
1. After a send, the draft shows how much you edited it and a **What you sent** diff.

<p align="center"><img src="assets/gifs/gmail-drafts.gif" alt="Animation: a letter goes into Gmail Drafts after a click, the user presses send in Gmail, and the poller logs sent and replied" width="100%"></p>

Guards:

- At most 3 guessed addresses go to Gmail a day.
- A bounce, or a logged opt-out or refusal, suppresses those addresses in every project. Pushes are refused and the planner leaves them out. A bounce also blocks guessed addresses on that domain.
- A push warns when the day's volume goes above twice the last week's daily average, from 5 letters up.

How letters are written:

- Each biz letter gets 3 drafts that open differently: an observation, a problem or a peer story. Hard rules for English emails and DMs send a draft back to the copywriter. A subject must be 2 to 4 words with no "?" or digits. The first sentence is 20 words or fewer and doesn't start with "I" or "We". A first letter has exactly one question and no call ask, and follow-ups carry no "just following up" bumps.
- Drafts tied on the fewest broken rules go to a separate judge, which scores them twice in swapped order. Python sums the points and only the winner is naturalized. The **Other drafts** tab shows the rest with their scores.
- Style warnings (reading grade over 7, sentences over 22 words, more "we" than "you", too many facts, hype words) become review notes. So do openings or asks that sit close to a recent letter to another company.

<p align="center"><img src="assets/gifs/draft-judge.gif" alt="Animation: three drafts open with an observation, a problem or a peer story, one is sent back for a rule break, a judge scores twice and only the winner is naturalized" width="100%"></p>

The approach sequence:

- The planner emails at most 2 people per company, with at most 4 emails and 2 calls per person. A call comes only beside a letter and is never last.
- The history log takes **Out of office** (with a return date), **Not now** (with a come-back date) and **Opted out**. Replied, refused, declined, opted out, not now and bounced stop the sequence. Out of office pauses it, and due dates move to 2 business days after the return, or 14 days when there is no date.
- A silent sequence that ended can be re-planned after 90 days, or at the not-now date. Use the **Re-plan due** filter on the report. A re-plan has at most 3 touches with a new angle. A company that refused or opted out gets no new sequence.
- The **Outcomes** tab shows reply rates per angle and per touch for letters sent from Gmail, with a 90% likely range. While ranges overlap, no angle has proven better.

## Data sources

Web search is available to every mode: agents search and read the web. Feed adapters serve seeker projects only and give jobs. Kinds registered in `src/mozg_outreach/sources/factory.py`:

`greenhouse`, `lever`, `ashby`, `remotive`, `remoteok`, `arbeitnow`, `hn_whoishiring`, `himalayas`, `weworkremotely`, `workingnomads`, `telegram`

Feeds are filtered by your must-have skills, not by job titles: a listing stays when its title or text names one. Himalayas is searched once per skill. Its terms forbid passing its jobs on to other boards or aggregators.

Add a source on the **Sources** tab by picking a kind and editing its JSON config.

### Telegram

Telegram reads channels you list in the config, using your own account.

```bash
export TELEGRAM_API_ID=...
export TELEGRAM_API_HASH=...
uv run python -m mozg_outreach.sources.telegram_login
```

The login prompts for your phone number, code and 2FA password, then saves a session file. The default location is `~/.local/share/mozg-outreach/telegram.session`. Override the base path with `MOZG_TELEGRAM_SESSION`. The session file grants full access to your account. Keep it private, outside any workspace, and never paste it into a prompt. Telegram's [API terms](https://core.telegram.org/api/terms) (clause 1.5) forbid using data from Telegram to train or build AI models.

## Configuration

| Variable                               | Default                                 | Meaning                                                     |
| -------------------------------------- | --------------------------------------- | ----------------------------------------------------------- |
| `MOZG_OUTREACH_HOME`                   | `~/.local/share/mozg-outreach`          | Data directory: `outreach.db` and per-project `workspaces/` |
| `MOZG_OUTREACH_PORT`                   | `8742`                                  | Port on `127.0.0.1`                                         |
| `MOZG_OUTREACH_MAX_RUNS`               | `2`                                     | Runs that may execute in parallel                           |
| `TELEGRAM_API_ID`, `TELEGRAM_API_HASH` | none                                    | Telegram API credentials                                    |
| `MOZG_OUTREACH_GMAIL_ADDRESS`          | none                                    | Your Gmail address. Set it together with the password       |
| `MOZG_OUTREACH_GMAIL_APP_PASSWORD`     | none                                    | Google Workspace app password, spaces ignored               |
| `MOZG_OUTREACH_BRAVE_API_KEY`          | none                                    | Brave Search key for LinkedIn lookups during enrichment     |
| `MOZG_TELEGRAM_SESSION`                | `~/.local/share/mozg-outreach/telegram` | Telegram session file base path                             |

## Cost

Every agent step uses Claude Code subscription usage. The run page shows the cost of each run in USD. One **Write with AI** draft costs roughly $0.35 to $0.40 of usage (measured), because it runs two agent calls: the brief and the report fields. Each biz letter runs 3 copywriter calls and up to 2 judge calls before the naturalizer, so a letter costs roughly 3 to 4 times what a single-draft letter did. Live tests (below) also spend subscription usage.

## Development

```bash
uv run pytest                  # offline; replays recorded agent outputs
uv run pytest -m live          # real Claude Code and web calls, costs usage
pre-commit run --files <files> # ruff, ruff-format, mdformat, mypy --strict, ui typecheck
npm --prefix ui run dev        # Vite on :5173, proxies /api to 127.0.0.1:8742
```

Run the Python service in another terminal for the dev server. Agent prompts live in `prompts/`, and `CLAUDE.md` explains the architecture decisions.

## License and origin

GPL-3.0-or-later, see `LICENSE`. The agent prompts were first written for the `mz-biz-outreach`, `mz-job-outreach` and `mz-creative` plugins in [claude-pipelines](https://github.com/DoctorMozg/claude-pipelines), and are relicensed here by the same author. Details are in `PROVENANCE.md`.
