<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/lumos-logo-dark.png">
    <img src="assets/lumos-logo.png" alt="Lumos" width="320">
  </picture>
</p>

# Lumos

[繁體中文](README.md) · **English**

[![CI](https://github.com/EnzoHsieh-Android/Lumos/actions/workflows/ci.yml/badge.svg)](https://github.com/EnzoHsieh-Android/Lumos/actions/workflows/ci.yml)

**Keep the reasons and verification results alongside the code AI changes.**

Lumos is a toolkit installed in a Git project, used with Claude Code or Codex. You discuss requirements with AI as usual. Lumos adds working instructions, commands for finding project notes, and checks that run when code is committed or pushed.

It addresses a familiar handoff problem: the code is still there, but the discussion that explains it is hard to find.

For example, an API returns both an old field and its replacement. Someone taking over might remove the old field, without knowing that a customer's devices still need it. The code may not explain which customer uses it or what needs to happen before removal. If that reason stays in one chat, the next person or AI has to investigate again.

Lumos requires AI to keep these reasons in Markdown notes, versioned with review reports and test records. They can then be consulted when the related code changes. This suits projects that need ongoing maintenance or frequent handoffs. Keeping records, running checks, and reviewing changes takes time; additional AI reviewers also use more model capacity.

[See a typical change](#use) · [Install and try it](#start) · [Explore the checks](#mechanisms)

<a id="use"></a>

## What it looks like

Here is an illustrative workflow using the API example above. You might ask AI:

> The new client uses the replacement field. Please tidy up this API. First find out why the old field is still there, and ask me if it is unclear whether we can remove it.

AI reads the code and looks up the related notes. If a note says some devices have not been upgraded, it has a reason to check with you instead of removing what looks like duplication. Once you decide, AI changes the code, runs relevant tests, arranges review according to risk, and updates the project records.

At the end, you can inspect the code changes, decision notes, review reports, and test records. In this example, the next person should be able to find who needs the old field, when it can be removed, and which old- and new-client scenarios were tested.

**AI performs this work by following the instructions. Lumos commands and Git checks help find notes and validate records, and can block a commit or push.** A note does not prove its reasoning is correct, and a test record does not prove the feature works. The contents still need review.

<details>
<summary>See real output: AI changed code but forgot to update notes</summary>

Take the commit check as an example. If AI changes the refund logic and commits without writing notes, it receives this message (real output, excerpted and translated from Chinese):

```text
$ git commit -m "feat: check whether an order was already refunded"

Blocked: this commit changes code, but not a single knowledge note was touched.
…
Code changed in this commit (1):
   • src/payment.py
…
Pick one of two paths:
   1. Update the notes that should change, add them to the commit, and commit again.
   2. This really needs no note change (typo, formatting, comments, work in progress) → skip this check:
        git commit --no-verify -m '<message>'
      Skipping is recorded; it is not a silent pass.
```

The message is for AI: its instructions require it to update the notes and retry. If no update is needed, such as for a typo fix, it can skip the check, but the skip is recorded (a few kinds of skipped commits, and any skipped push, are not recorded). You mainly decide business trade-offs and whether to accept a risk.

</details>

## How it works

<p align="center">
  <a href="assets/map-en.svg">
    <img src="assets/map-en.svg" alt="Four steps around each change: read the code and add context from notes, dispatch AI reviewers by risk, review and handle every finding, write back; an outer loop checks the process itself" width="760">
  </a>
</p>

1. **Read the code, add context**: AI reads the code first. When it edits a file, the tool supplies related notes with reasons the code cannot reveal (the AI sees them once that edit is done, and uses them to check it; measured on Claude Code, not verified on Codex). For descriptions of code behavior, code takes precedence over conflicting notes. For deployment state, business constraints, and other questions code cannot answer, verify or ask a person.
2. **Assign AI reviewers based on risk**: See "How code review works" below.
3. **Every finding needs an outcome**: Fix it, explain why it will not be fixed, or disprove it with evidence. Addressing every finding is a condition for passing this gate.
4. **Update the notes**: Record trade-offs and verification methods in the note responsible for that file, ready for the next change.

The outer loop checks the process itself; see "How the toolkit keeps improving (evals)" below.

## Where humans come in

By default, Lumos leaves line-by-line diff review to AI and automated checks. People handle these decisions:

- Requirements, trade-offs, risk acceptance, and irreversible operations.
- A review that hits 3 rounds without passing: a standard- or high-tier review (design or code review alike) stops for a human to decide whether to add a round or accept the risk; AI cannot declare a pass itself.
- Whether rules still fit the business requires human sign-off and a record; tests cannot establish this.

Each round's review reports and outcomes stay in the repo for spot-checking at any time.

<details>
<summary>Details: recording the human decision and retrospective</summary>

- Before asking for one more round, check the direction on the web (is this path right; at least two sources) and attach the finding; record the human decision with `lumos loop cap-decision`.
- Before continuing, record a valid retrospective with `lumos loop retro`, or a reasoned skip; once the human decision is recorded, without one of these no further review records can be added and the check that every finding was handled cannot pass.

</details>

<a id="start"></a>

## Install and limits

You need Git, Python 3.14+, and Claude Code or Codex. The following command downloads and runs the installer. Run it in the project directory:

```bash
curl -fsSL https://raw.githubusercontent.com/EnzoHsieh-Android/Lumos/release/get.sh | bash
```

**Version scope: this README describes `main`; the installer above defaults to `release`.** The branches may differ. Check the installed source and version rather than assuming it includes every main update. The [October 1–7](docs/updates/2026-10-07-readme-audit.md) and [October 7–10](docs/updates/2026-10-10-readme-audit.md) update audits (Chinese) list each audit's commits, documentation changes, and how main and release differed at the time of each audit.

When asked to initialize the current directory, check that it is correct before entering `y`. After installation, start a new AI session and run `lumos enforcement` to inspect which checks are connected. Codex’s trust approval cannot be read locally; follow the prompts and trigger a hook once to confirm it runs. For Windows, offline installation, and removal, see the [onboarding guide](ONBOARDING.md) (Chinese). To upgrade an existing project, run `lumos update --dry-run` first to preview which rule files and tool files would change; it changes nothing.

<details>
<summary>Projects already on an older Lumos: moving to Python 3.14</summary>

- After updating, commits and pushes are blocked on machines without 3.14, with install instructions (macOS: `brew install python@3.14` or `uv python install 3.14`). If `python3` points to an older version, lumos finds 3.14 and re-runs itself.
- Set your CI's `actions/setup-python` to 3.14.
- Once 3.14 is installed, run `lumos install` once so the Claude/Codex hooks use it too.
- This changes the Codex hook command lines, so Codex may ask you to re-approve them in an interactive session. Codex's trust state cannot be read locally; run `lumos enforcement`, then trigger a hook once to confirm it actually runs.

</details>

Lumos guarantees neither quality nor security and does not replace engineering judgment: notes can go stale, AI reviews can miss problems, and records do not prove correctness. People still decide business trade-offs, irreversible operations, and risk acceptance.

For a first try, choose a small change with a clear expected result. In a new AI session, ask:

> Read this project's working instructions, then help me change [specific requirement]. When finished, tell me what changed, which checks ran, and where to find the notes and review records.

Look through one complete result before deciding whether to use the workflow for more features.


<details>
<summary>Tool components and Claude Code plugins</summary>

It brings the ideas behind ADRs (architecture decision records), CODEOWNERS, and pre-commit into AI development: record decisions, assign file ownership, and check changes before committing. The aim is to help people assess changes through their decisions, reviews, and verification records, and focus their attention on requirements and risk.

The core toolset consists of a single-file Python CLI using only the standard library, Git hooks, AI working instructions in CLAUDE.md / AGENTS.md, and project notes.

<details>
<summary>Three plugins for Claude Code only</summary>

- One records session events; inspect them with `lumos events`.
- One requires the state needed for a handoff to be kept when the conversation is compacted.
- One restricts which tools agents marked as reviewers can use and where they can write files directly. This is not a security sandbox: their Bash remains a full shell.

These plugins have no Codex counterpart.

</details>

</details>

<a id="mechanisms"></a>

## Explore the checks

Each section below starts with its purpose. Expand it for diagrams, conditions, and commands when you need them; you do not need to read every detail on your first visit.

## Connecting plans, features, and verification

Notes live in `docs/<project>-knowledge/` and can be read in a text editor. Plans, feature descriptions, verification results, and incidents have separate notes with links between them. The “graph” means these linked notes; a “node” means one note.

For the API example, the note should explain who needs the old field and what must be checked before removing it. Read the code to see how the fields are returned today. The diagram below illustrates relationships between notes; it is not a separate graphical interface you need to operate.

**Scope and acceptance clauses must line up (scope trace)**: a plan's Scope (or Approach) section lists what this piece of work will do as top-level numbered items, and each acceptance clause marks which scope item it covers with `[scope:N]`; a scope item that needs no clause is marked `[noclause:reason]`. The spec gate (`lumos spec-gate`, the mechanical check you run after writing a design and before coding) compares the two: for plans created from 2026-12-15 on, if any scope item has no clause covering it, the plan is blocked; malformed or misplaced marks are also reported. Before pushing, the check runs again on the plans you changed. That way "a requirement was listed but nothing verifies it" shows up before implementation. `lumos spec-trace` lists which scope items each clause covers.

<details>
<summary>See how notes connect and how important rules are checked</summary>

Linked notes form a “graph”; each note is a “node” covering a plan, feature description, verification record, or incident. The fictional shop below shows how they connect:

- **From plan to verification**: Plan checkout and payment integration, build the features, then record results from checkout end-to-end tests and duplicate-payment stress tests.
- **When an incident happens**: If canceling an order fails to refund points, the incident links back to checkout, followed by a repair plan, a fix, and a regression test.
- **How important rules are guarded**: Record the rule as a line marked ★INVARIANT★ (a “contract line”), bind the tests that check it, and have an AI that took no part in the work audit it independently. You can also use `lumos guard` to break the code on purpose in an isolated copy and confirm the tests actually fail.

The gold rings are only an illustration of a note that carries rules that must hold and links to verification records; the tool has no “protected” status.

<p align="center">
  <a href="assets/graph-demo-en.svg">
    <img src="assets/graph-demo-en.svg" alt="An illustrative map of linked notes for a shop: plans connect to features and verification records; incident lessons feed later plans" width="760">
  </a>
</p>

</details>

## How code review works

Reviewers are separate AI agents that read the change and its context from different angles. Ordinary changes get one or two reviewers; high-risk changes get at least seven per round, taking more time and model capacity.

Every finding needs an outcome: a fix, a reason for leaving it, or evidence that disproves it. A “gate” is a check that decides whether work can proceed. Some checks block operations automatically; others are instructions AI is expected to follow. Their scopes are explained separately below.

<details>
<summary>See risk tiers, the review diagram, and repair verification</summary>

<p align="center">
  <a href="assets/risk-review-en.svg">
    <img src="assets/risk-review-en.svg" alt="Review based on risk: new code is scanned with fixed rules; ordinary changes get one or two reviewers, high-risk changes at least seven per round, five problem-finders plus architecture and security; every finding must be fixed, waived with a reason or disproved; a high-risk push needs a review outcome" width="760">
  </a>
</p>

- **Assess risk first**: Before a push, fixed rules scan newly added code for patterns prone to problems. A project can also list sensitive paths (for example its payment or login folders) in `.lumos/risk-paths.json`; changing a listed file, or the list itself, counts as high risk. The list takes effect once it is merged to mainline; see the [command reference](docs/command-reference.md) for the syntax.
- **Choose how many AI reviewers to assign**: Ordinary changes get 1 to 2; high-risk changes get at least 7 per round: 5 look for problems, 1 checks architectural consistency, and 1 checks security. A finalized design spec adds 1 reviewer to check against it.
- **Machine findings come first in the assignment**: `lumos evidence-pack` gathers the results of the new-linter-warning check and the risk-rule scan into an evidence pack, which is placed at the very top of each reviewer's assignment, so reviewers see what the machine already found before they look for problems; it records only the rule, file and line, never code excerpts. A project can turn it off with `evidence_pack.gate: off` in `.lumos/config.json`.
- **High-risk changes need a review outcome to push**: Record a pass or a skip with a written reason before pushing; otherwise, the Git hook blocks the push. From 2026-12-13, a pass also has to come from a review opened at the high-risk tier; a pass recorded after a lighter-tier review does not count.

**Fixing a defect must also preserve behavior that already worked.** In the round after a fix, the instructions require:

- **Pinning the before and after versions**: A test that reproduces the original problem must fail before the fix and pass after it; behavior that already worked must pass on both versions.
- **Fresh AI reviewers**: New reviewers with no context from earlier rounds look for side effects of the fix.
- **Care when a fix is mixed with refactoring**: Intermediate verification points are kept; some high-risk cases are also spot-checked to confirm the tests catch regressions.

`lumos loop fix-check` checks fix records and post-fix tests, but it only warns and does not replace these checks or the next review round. References, snapshots, and records in the review material are also checked, so incomplete evidence is not accepted as a pass. See the [code review instructions](skills/lumos-code-loop/SKILL.md).

</details>

### How security is reviewed

A security guardrail is a registered protection against a specific risk, such as “only the order owner can view the order.” The project runs tests or scanning tools, and Lumos checks whether the results meet the requirements and match the current version. **Without registration, this gate does not check security.**

These checks help catch omitted work and mismatched evidence. They do not prove the product is secure or prevent deliberate falsification. Approvals that require a person remain that person's responsibility.

<details>
<summary>See the security diagram, registration, and approval limits</summary>

Business rules (★INVARIANT★) record agreements that must hold. Security controls are registered and verified separately, making gaps in their evidence easier to find. Filling in a form is not enough: evidence must meet the requirements for that kind of control and match the current version.

<p align="center">
  <a href="assets/security-lane-en.svg">
    <img src="assets/security-lane-en.svg" alt="The security lane in four steps: a threat-category table prompts questions, registered guardrails and gaps are inventoried, the project runs its own tools and keeps version-bound evidence, and pre-push and CI check that evidence; exceptions require user approval with their SSH key, for at most 30 days; AI reviews of judgment items must say they are AI; the layer catches mistakes, not deliberate forgery" width="760">
  </a>
</p>

- **Nothing is checked until it is registered**: Security guardrails are registered in feature notes (see the [security guardrail guide](skills/lumos-project-notes/commands/10-資安護欄.md), Chinese); the working rules tell AI to register them for features touching login, permissions, payments, or personal data. **In a project with no registration, the push gate does not check security at all.**
- **Asking the right security questions**: When AI writes a plan following the working rules, the questions for the requirements, architecture, verification, and delivery stages include security questions drawn from a 14-category threat table; they do not pop up on their own, AI has to ask for them as the rules say.
- **Inventory of guardrails**: `lumos security list` shows which security guardrails a project has registered and which entry points have none. It only takes inventory and runs no tests; a complete inventory does not mean the product is secure.
- **Evidence must come from tools that actually ran**: The gate reads the output of test, load, and scanning tools and judges it itself; changing the code without re-collecting evidence makes it stale.
- **Local and CI evidence checks**: The local pre-push hook blocks a push when evidence fails, is stale, or is missing. CI checks after the push and reports failure if the evidence does not pass.
- **Exceptions require user approval**: To let something through temporarily, the user signs an approval with their own SSH key; it expires after at most 30 days.
- **Items that need human judgment must have a review record**: An AI review must say the reviewer is AI, and it cannot stand in for an approval a person is responsible for. A human review counts only when the user signs it with their own SSH key.
- **The project installs and runs the tools; lumos only reads the output**: AI does not install them on its own; the user approves each tool before a project uses it.

<details>
<summary>Details: threat table, evidence kinds, approval records, tool approval</summary>

- **Threat table coverage**: object authorization, authentication, injection, flow abuse, data exposure, outbound requests, secrets, supply chain, audit logging, and more, mapped to STRIDE, OWASP ASVS 5.0.0, WSTG, and the API Top 10. Claude and Codex review each table version independently; a new version is approved only when both agree.
- **What else the inventory shows**: `lumos security list` also shows how far each guardrail's evidence has been checked; `--questions` turns uncovered cells into candidate questions. Its result is always `not_assessed`.
- **Evidence kinds**: Each guardrail needs minimum evidence kinds for its category: JUnit tests, fault injection (guard kill), k6 load and concurrency summaries, and SARIF scan results (for example Semgrep, OSV-Scanner, ZAP; gitleaks reports cannot be registered yet, because none of the coverage proofs the gate accepts fits them; scanning for secrets before a push is a separate gate, `lumos secret-scan`, which is not security evidence and only runs when the project sets `secret_scan.gate` in `.lumos/config.json`). Scans also need a coverage proof showing they actually scanned something. Reports are bound to versions and hashes. `lumos security evidence` runs the same judgment as the push gate.
- **Where the push gate runs**: In every project connected to lumos, `code-loop check` in pre-push and CI applies it, tag pushes included.
- **Approval records**: They go into the append-only `.lumos/security-approvals.jsonl`.
- **Tool approval**: The tools live in the project that uses Lumos, which runs them and commits their output; lumos itself stays dependency-free. Before a project uses an evidence-producing tool such as k6, OSV-Scanner, Semgrep, or ZAP, the user approves each one: install source, pinned version, time budget, and allowed targets. gitleaks also needs the user's approval before it is installed, but its reports cannot be registered yet, so keep it out of the project's tool list for now (listing it makes that guardrail fail for insufficient evidence). The pre-push secret gate `lumos secret-scan` uses whatever gitleaks is installed on the machine and ignores that tool list; when gitleaks is missing it prints one line and does not block, unless the project sets `secret_scan.require_tool` to `true`.

</details>

The limits of this layer, stated plainly:

- **It guards against slips, not deliberate forgery**: Under the trust principle, an AI operating normally is assumed honest. The gate catches forgotten evidence refreshes, evidence attached to the wrong thing, and leftover settings; it cannot stop an AI that deliberately generates its own key and signs, or writes the approval file by hand.
- **`--no-verify` skips the local gate**: CI goes red only after the push and cannot take back a commit already on the main branch.
- **Qualified evidence is not a secure product**: Consistent tool evidence shows the results match the version; it does not show the criteria were right or the report is trustworthy.

Review is one layer. Risk classification, AI review, approval rules, external rules (linters), and tests each have gaps. Stacking them makes it harder for a problem to pass through them all: the Swiss cheese model.

<p align="center">
  <a href="assets/swiss-cheese-en.svg">
    <img src="assets/swiss-cheese-en.svg" alt="Five Swiss-cheese defence layers, with escaped defects feeding new rules or tests" width="760">
  </a>
</p>

</details>

## Tests must be useful, not a rewrite of the code

Green tests can mean the code and the tests made the same mistake. Lumos instructions require expected results to come from the requirements, followed by checks that breaking the relevant code actually makes the tests fail. This is a development and review requirement; a tool cannot decide whether the expected answer is correct.

<details>
<summary>See a test example and the supporting tools</summary>

**All tests passing does not mean the feature is correct.** If a test computes its expected value with the same algorithm as the production code, both can make the same mistake and still pass. If it only checks that the source contains a certain function name, the actual behavior can break while the test stays green.

Say the requirement is "3 items at 5 each should total 15":

```python
# Bad: rewrites the implementation's algorithm, so it cannot independently judge whether the algorithm meets the requirement
expected = quantity * unit_price
assert total_price(quantity, unit_price) == expected

# Good: checks the actual result against a confirmed requirement case
assert total_price(quantity=3, unit_price=5) == 15
```

This case is only a starting point; discounts, empty orders, invalid input, and other behavior still need to be covered according to the requirements. Lumos asks developers to state up front the input, the expected result, where that expected result comes from, and the error the test should catch. For bug fixes and key guards, they must also confirm that the fault actually turns the target assertion red, then restore the code and see it go green. Structure and wiring checks can stay, but they cannot replace behavior verification.

**Catching a broken program does not mean the expected answer is right.** The program and the test can copy the same wrong requirement, so first check the expected answer against an independent source. Then confirm that breaking the relevant code makes the test fail and restoring it makes the test pass. If a behavior test seems tied to one particular implementation, also check that it still passes after a refactor that keeps the behavior. Language-specific workflows, tool verification cases, and evidence limits are in the [test quality onboarding standard](skills/lumos-project-notes/commands/test-quality-standard.md) (Chinese).

The full practice is in [Implementation test quality](skills/lumos-project-notes/commands/03-寫回圖譜.md#實作測試品質) (Chinese), shared by the development and review instructions. These are development and review requirements; automated checks verify record formats but cannot judge for a person whether a test is actually useful.

<details>
<summary>Helper tool: <code>lumos test-quality</code></summary>

- **`scan`**: Once Lumos is installed, `lumos test-quality scan <test file or directory> --json` lists suspicious test patterns, read-only, for a person to look at. For Python it finds four kinds; for other languages (PHP included), an optional local Semgrep finds assertions that compare a value with itself.
- **`capture`**: Runs a trusted local test runner only when you ask it to, and saves JUnit output and source snapshots.
- **`check`**: Verifies evidence for the normal → broken → restored sequence, optionally with before-and-after refactor evidence.
- **Limits**: **Finding no suspicious patterns, passing every test, or detecting an injected fault cannot alone prove the expected answer is correct.** The tool provides no sandbox and does not replace reviewing the requirement source; check the scope with `capabilities` first, then read [operation and capability limits](skills/lumos-project-notes/commands/03-寫回圖譜.md#事後掃描與執行收證已安裝-cli) (Chinese).

</details>

</details>

## Listing the details nobody specified, and asking a person first

Requirements are usually rough. When AI expands them into clauses (individual acceptance conditions) and tests, it fills in details nobody mentioned, and the tests are then written to match those details. So **green tests only show that the code matches the clauses and tests the AI wrote, not that it matches what the person meant**. For example, the requirement only says "with a marker", the AI uses "+", and the test hard-codes "+"; the person actually wanted "※", and the tests still pass.

**Goal**: let people see which details the AI decided on its own, and ask about them twice, before work starts and after the code is written, asking at most five questions first each time. **It only prompts; it never blocks** a commit or a push.

**How it works** (the AI runs the commands by following the working rules; you only answer the questions)

1. **Mark who said it**: the plan quotes what people said, word for word. Every row of the expected-value table says who decided it: a quote from a person, a snippet of the existing code, "AI decided" with the option it did not pick, or "still to ask". `lumos spec-origin <plan>` checks that the quote or snippet really exists and names the rows that cite it wrongly; an AI that was not involved then checks, row by row, whether the quote really settles the result. It also checks whether values hard-coded in the Kotlin and C# tests added or changed this time have a source.
2. **List decisions that have no concrete value**: ordering, how failures are handled, or whether something is done at all cannot be looked up as a value, so an AI that was not involved lists them. Before work it reads the clauses; after the code is written it reads the code changes. Lumos only prepares the material and collects the answers; it does not call a model itself.
3. **Ask at most five questions**: results AI decided that touch money, outside messages or anything irreversible come first, then results marked as still open, then unstated decisions another AI listed, then other results AI decided, and last the values written into tests that have no source. For the rest it only says how many are "not confirmed by anyone yet"; you can expand them if you want to see them. The rest are asked in later batches of up to five; the parts they affect are written only after every question that affects the program has been answered, while questions that do not affect the program are just listed. Questions asked before work that nobody answered are listed again separately after the code is written, outside these five. If nobody answers, the working rules tell the AI to stop the affected parts and wait, even when it is running unattended; unrelated parts can go ahead, and when it cannot tell whether a part is affected, it treats it as affected; marking a question as unconfirmed is not permission to go ahead.
4. **Write the answers back to the plan**: the person's words are recorded verbatim. When the person only replies with option letters such as "bbaaa", the questions and options are recorded with them, so the reply still makes sense later.

**Results**: so far a person has answered the questions for only one example feature (an online shop's vouchers, restricted by membership level, built in an experiment project). Of the ten questions the tool asked first, five changed what was built:

| When it asked | Changed the approach | Confirmed the approach |
|---|---|---|
| Five questions before work | 3 | 2 |
| Five questions after the code was written | 2 | 3 |

The person did not say which questions were a waste of time. The tool also missed things. It did not surface the question with the biggest impact, "is a voucher the same thing as the existing discount code"; the AI writing the plan asked that itself (questions that AI asked on its own are not counted in the table). The plan was rewritten because of it and the questions were listed again, so the five "before work" questions in the table come from the list made after the rewrite. "Can the same voucher be used more than once" was on the list made before the rewrite, but in 18th place, so it would not have been asked first.

**Limits**

- Only this one feature has been tried, so the result cannot be extended to others. Some questions and options were added or reworded outside the tool. The same model wrote the plan, wrote the code, and listed the decisions, so it may miss the same thing every time. Recording option letters was added after the trial, and no person has gone through the flow again since.
- It can only list decisions that were already made, not things nobody thought of. If the quote matches but its meaning was misread, it cannot tell. Small numbers such as 0, 1, and 2 are not turned into questions.
- That feature ended up with a list of 119 questions. The person did not judge them one by one, so how many of them were wrong was not measured.

<details>
<summary>Earlier comparison numbers, and "let an AI answer", which is not adopted yet</summary>

**Why the first five the AI writes are used as they are**: an earlier comparison used six made-up features containing 22 decisions known to be wrong (judged by AI reviewers, with no person involved). Each approach ran three times, counting how many were caught in total by the first five questions for each feature (at most 30 questions across the six).

| Approach | Caught in each of three runs (out of 22) |
|---|---|
| The older version of the tool (the tool checked the "other way to do it" each AI answer gave, then ranked the questions itself) | 9, 9, 11 |
| Ask an AI to list them and take its first five (current approach) | 10, 12, 9 |
| A more complex prototype | 14, 12, 13 |

For the first two approaches, about half of the first five questions were false alarms, meaning "it is already right, no change needed". Switching to the direct list **mainly made the process simpler, not more accurate**. The prototype caught more with fewer false alarms, but it failed one of the four thresholds set beforehand, so it was not adopted. The full numbers are in [that verification record](docs/lumos-toolchain-knowledge/Verification/沒講定的決定改成直接列_2026-12-17.md) (Chinese).

**Letting an AI answer (not adopted yet)**: often nobody can answer such detailed questions, so an AI playing a marketing planner was asked to answer 98 of them. 36 answers matched the current behavior and 62 differed; only 5 came with a source, and those sources were not checked one by one. These are an AI's answers, not validation by a person, so they cannot be read as an accuracy rate, and "different" does not mean "wrong". The next step is to try it once more on another feature.

</details>

For where this came from and what was decided, see [the plan](docs/lumos-toolchain-knowledge/Projects/標明細節是誰說的_計劃.md); for the full results of the person's answers, see [the verification record](docs/lumos-toolchain-knowledge/Verification/真人回答沒講定的決定_2026-12-17.md) (both in Chinese).

## Kotlin, C# and Swift: every coding choice you change must be backed by a requirement (choice points)

Many spots in a change can be written another way that still compiles but behaves differently, such as `<` versus `<=`, or `flatMapLatest` versus `flatMapConcat`. These are "choice points": the author made a decision there, and a requirement should stand behind it. Before a push, Lumos swaps each changed choice point for an alternative and runs the tests bound to the plan. If a test fails, a test bound to a plan clause is guarding that choice; that does not mean a person asked for it, because the AI may have added the clause itself. If the tests still pass, a person decides whether the spec is missing, the test is too weak, or the swap is genuinely equivalent.

Static scans and AI review look for mistakes in how the code is written; a decision that is valid in syntax and usage but does not match the real requirement usually gets past them. Which side the AI picked where the requirement was silent is exactly what choice points aim to catch. But if the AI also wrote its own choice into the clauses and tests, choice points see a test guarding it and let it through; that case depends on the questions in the previous section.

<p align="center">
  <a href="assets/choice-gap-en.svg">
    <img src="assets/choice-gap-en.svg" alt="The blind spot choice points cover: the requirement says to count expenses before the cutoff but not whether the cutoff day counts, and the AI wrote it.date < cutoff. A static scan and AI review both pass it; choice points swap < for <=, the tests still pass, so nothing guards the decision and the push is blocked, turned into a business question for a person, then an acceptance clause and a test that fails" width="760">
  </a>
</p>

This currently supports Kotlin (Android), C# (.NET, xUnit) and Swift (iOS, Xcode) projects, and it adds test-running time before a push. C# support is a first version added in 2026-12: it only runs when `.lumos/config.json` explicitly declares a C# test platform, and a few features still exist only for Kotlin (see Current status below). Swift works the same way and needs an explicit `swift-xctest` platform; see [Swift choice points](skills/swift-idioms/choice-points.md).

<p align="center">
  <a href="assets/choice-points-en.svg">
    <img src="assets/choice-points-en.svg" alt="Choice point flow: write spec clauses and tests from requirements first; after implementation, the syntax tree finds forms on changed lines that still compile but behave differently, swaps one per line, and runs the bound tests in an isolated copy; a failing test means a clause test guards it and the push goes ahead, while passing tests block the push for a person to decide whether the spec missed it (add a clause and a failing test) or it is not a requirement (record the reason and allow it)" width="760">
  </a>
</p>

<details>
<summary>Design rationale, how it works, current status and limits</summary>

**Why do this**

- **Syntax is a product of requirements**: every choice that has an alternative expresses some requirement. The route goal is for every choice point to line up with the spec; at that point code review would no longer have to check line by line whether the syntax is right, and people could focus on the requirements themselves. This is not achieved yet, so human review still reads the code.
- **Spec tests first, then trace back**: following TDD, tests are written from the requirements first. After implementation, alternative forms are picked from the syntax tree and traced back to those tests. What works today: a survivor lists the clauses that run through it and is sorted into four layers (the spec does not say, the plan text says it but no clause covers it, a clause says it but the test does not check it, suggested equivalent); deciding "not a requirement" versus "the spec did not think of this" is still up to people. The goal is not to generate every possible mutant.
- **It also checks whether the requirements are complete, and stops code an AI wrote just to finish the task**: forms found to have no clause test guarding them are caught before the push; guesses the AI has already written into clauses and tests are not caught here.

**How it works**

- **Follows Google's diff-based mutation testing paper** ([Practical Mutation Testing at Scale](https://arxiv.org/abs/2102.11378)): ast-grep reads the Kotlin, C# or Swift syntax tree, only changed lines are considered, and each line gets one alternative. Spots that do not affect behavior, such as logging and assertions, are skipped.
- **`lumos choice-points`**: read-only; lists the choice points on changed lines, the alternative each will be swapped for, and their current status.
- **`lumos choice-kill`**: swaps in the alternatives in an isolated copy, runs the tests, and writes the results to the governance log. When the platform has coverage turned on, it first measures per-test coverage (JaCoCo), so each alternative only runs the clause tests that execute that line; a line no clause test executes is, as a rule, known to be unguarded without running anything (a few such lines are still sampled and run against all tests each time, and lines the coverage cannot map are run too).
- **Pointing a survivor back to the requirement**: when the tests still pass, the output lists which clauses' tests run through that line. `lumos choice-layer` then produces review material for a fresh AI that has not seen the work, which sorts the survivor into one of four layers: the spec does not say (ask a person, phrased as a business question "when ..., should it be A or B"), the plan text or side evidence (the home notes' front fields or the commit messages for the changed file) says it but no acceptance clause covers it (ask a person first when the evidence is a commit message), a clause says it but the test does not check it (including clauses marked for manual checking only), or suggested equivalent (still needs a person to approve). `lumos choice-points` then turns the survivors into a to-do list for people: choices the AI made on its own come first, survivors are merged into one question only when they are the same decision, five questions are asked at a time, and the rest stay listed as "not confirmed by anyone yet"; a clause whose test does not check it is handled once per clause. For plans that use scope trace, the survivor also gets a hint line: which scope item it probably belongs to, and which clauses that item has now.
- **Pre-push check**: if a changed choice point has not been dealt with (never run, tests still pass, no result, or the record is stale), pre-push blocks. It can be resolved in two ways: add a spec clause bound to a test that fails, or have a person record "equivalent" or "not a requirement" and let it through. The review loop also makes a quick prediction before recording a pass. Lines that no test could verify (no alternative compiles, every clause is checked by hand, and so on) are listed as "to look at"; most of them do not block the push, but they are never skipped silently.
- **Added clauses become sub-clauses**: when a person decides a surviving line is a missing requirement, `lumos situation-rule --point <file>:<line>` writes the new clause under the clause whose tests execute that line, as its sub-clause (found from coverage in Kotlin and from the plan's scope links in C# and Swift), instead of adding another top-level clause. If exactly one candidate is found it is attached automatically; if there are several, no source of candidates, or the coverage record predates the test changes, it blocks and lists the candidates (ranked by text similarity to the new clause, the top 5 printed in full) and asks a person to choose one with `--parent S<n>`, or to write a top-level clause with `--parent none`. When the reading is "the clause exists, only the test is missing" or "suggested equivalent", no clause is written.
- **Tool suggestions when you cannot write a failing test**: a new clause must come with a test that fails. When the project lacks the test tooling to write one, the survivor list printed by `lumos choice-kill` and the message printed when `lumos situation-rule --point` is refused are followed by tools worth considering, chosen by the project's language and what that line does (UI, ViewModel, database, calls to external APIs, time, and so on), along with which of them the project is still missing. You can also ask directly with `lumos test-tools --file <file>`. It is advice only: it blocks nothing, installs nothing, and changes nothing in the project. The content comes from a single table that carries official documentation links and the date they were checked.

**Current status (2026-12)**

- **Live**: the main flow has been enforced since 2026-11-16, and has gone through the full "blocked → add a test → allowed" cycle on a real Android project.
- **71 rows in the Kotlin alternatives table**: the first batch covers comparison, logical and arithmetic operators, statement deletion, and API sibling methods. The second batch (2026-11-17) adds common misuses such as null handling, scope functions and Compose keys. The third batch (2026-11-22) adds business-scenario forms such as coroutine scopes, number parsing and `singleOrNull`. The fifth batch (2026-12-01) adds Android framework business choices: whether screen state survives process death (`rememberSaveable`), Room primary-key conflict strategy, navigation back stack, WorkManager unique-work policy, and whether a failed Worker retries.
- **C# first version (2026-12)**: C# has its own alternatives table: 47 rows in the first batch, 22 in the second and 45 in the third (114 in total). The first batch covers comparison, logical and arithmetic operators, null handling, statement deletion, and API sibling methods for LINQ, strings, numbers and time (for example `First` versus `FirstOrDefault`). The second batch covers backend business forms: rounding in reconciliation and culture formatting, EF Core queries and relations, transaction boundaries, resilience of outgoing calls, authorization roles, and concurrency versions. The third batch covers sibling swaps in everyday business code: a duration's total versus its single component (`TotalMinutes` versus `Minutes`), rounding with no mode given, the direction of a secondary sort, last versus first, sum versus max, dropping a de-duplication or a left join, the left or right side of a string, adding versus subtracting (`+=` versus `-=`), and negating a condition. When a line already has an operator form from the first two batches to pick, the new add-or-subtract and negation rows step aside and leave that line alone. Idempotency, compensation, message redelivery and cache consistency cannot be picked as a single line, so they are written as review scenarios in the catalog's situation decision table (for reviewers only, not wired to any gate). To decide which test failed, Lumos reads the result file (trx) written by the test platform itself, not the console text. When an alternative does not compile, Kotlin automatically moves to the next candidate on the same line; this C# version does not, and leaves it to a person. The merged quick screen and choosing tests by coverage described below exist only for Kotlin (Gradle). Setup and caveats are in the choice points section of `skills/csharp-idioms/SKILL.md`.
- **In progress: speed** (Kotlin): each choice point used to take about 6 minutes, so a branch with about 200 of them took 17 to 20 hours. The first three speed-up stages screen with all tests merged into a single call, run the likely-failing tests first, and recover automatically from occasional failures. A rerun of 142 choice points on the experiment project then took about 3.9 hours, 100 seconds each on average and 3.6 times faster, though still short of the estimate. The fourth stage (2026-11-26) has Gradle report when each test starts and finishes, so when a screen cannot finish, the search starts from the tests that already failed or hung; the estimate for the same 142 is 1.5 to 2 hours, not yet measured.
- **Choosing tests by coverage is live**: it shipped together with pointing survivors back to requirements; when the platform has coverage on, lines no clause test executes are not run.
- **Writing survivors back as sub-clauses is live (2026-12-12)**: the full flow (add a test, write the clause back, and see that line go from surviving to caught) has been run once each on a Kotlin and a C# experiment project. A 2026-12-13 trial on one real Kotlin and one real C# project completed the flow but wrote back 0 clauses: the lines with missing requirements were all in the screen, ViewModel, settings-reading or database layers, where the projects' existing test tools cannot produce a failing unit test, and a write-back must be bound to a test that fails.
- **Not done yet**: running several copies in parallel; the current bottleneck is measuring each test's baseline one by one before starting, which is being measured now.
- **Review in 2027-01**: two months after launch, check how often survivors are judged "not a requirement" and how long each run takes. If more than 80% are judged "not a requirement", or the median run takes over ten minutes, the pre-push check is downgraded to a reminder.

**Limits**

- **Only forms listed in the table are checked**: numeric constants, `when` branches and whole blocks of logic are not covered yet.
- **One alternative per line**: other choice points on the same line are not checked if they were not picked this time. Across five batches of changes in the experiment project, about a quarter of the lines have two or more kinds of choice point; how much the unpicked kinds miss is being measured (2026-12).
- **A failing test does not prove the right reason**: it only shows the swap is caught by a test, not that the failure is due to that requirement; judging "not a requirement" is entirely up to people.
- **Pre-push only reads the records and does not rerun**: the records come from the developer's own runs. CI reads the same records again with the same code and looks at the whole branch, so lines pushed with `--no-verify` or a one-time skip still turn CI red; this needs the `lumos choice-ci` step in the workflow (projects created with `lumos init --stack csharp` or `kotlin` get it; for others, Swift included, `lumos doctor` prints it once the project has a workflow file). Without that step, the pre-push check may read an older version of the project settings, so only a project with the CI step is fully covered. When the check itself cannot run (ast-grep missing, a file that cannot be read, a timeout), the push is blocked instead of being treated as passed; `LUMOS_SKIP_CHOICE=1` skips it once and leaves a record.
- **Known problems in Kotlin multi-module projects** (found in 2026-12 trials, issues filed): every module runs its tests with a different Gradle task, and each platform used to have only one test command, so tests in other modules could not run. What works now: a platform can add a `module_cmds` table (each key is a module folder, each value is that module's test command; modules not listed keep using the platform's `run_cmd`), and the pre-push check that runs the tests bound to contract lines, `lumos guard kill`, choice points (`lumos choice-kill`) and `lumos situation-rule` all pick the command by the module the test lives in. Remaining limits: when the same test name exists in more than one module, the tool does not pick one for you (that test is not run or is refused; rename one of them); when the table has an error, the choice-point run is blocked as a whole until the config is fixed; with many modules a choice-point run may not finish in one go, so run one line at a time with the `--only <file>:<line>` command printed at the end, or raise `--max-seconds`. Both halves have been run on a copy of a four-module lab project (it is small; how long a real project with dozens of modules takes has not been measured). For a new project, the first `lumos init` lists the module folders of an Android multi-module project under a key that has no effect (folders only; you fill in the Gradle paths and task names), and points the platform root at the Gradle project when there is exactly one in a subfolder. For existing setups, `lumos doctor` has an "Android test settings" section that reminds you of common gaps (a command still holding the placeholder, no `gradlew` under the platform root, several modules with unit tests missing from the table); it only reminds and never blocks. Projects that already work around this by declaring one platform per module can switch to the table. For the table format and its limits, see the section "多模組專案依模組選測試指令" in `reference.md` of the lumos-project-notes skill. (Gradle file watching once caused a bad form that should have been caught to be judged as surviving; this is fixed: the tool turns file watching off when running kill checks and choice points, and if the test command forces watching on and it cannot be turned off, that batch is recorded as could-not-run instead of surviving.)

</details>

## Android: checking speed and memory on a real device

After an Android change, Lumos checks two things on a real phone or tablet: **did it get slower**, and **does it hold on to memory it never gives back**. When something is wrong, it digs down one layer at a time until it can name the function and line responsible; every step is written into an evidence record, so someone with the same raw data can rerun it and get the same result.

The step "read the performance recording and find where it gets stuck" follows Google's public [android-profiler skill](https://github.com/android/skills) (analysis instructions written for AI agents) as is, instead of inventing a separate method. Lumos handles the joining-up around the official skill: deciding whether it really got slower and whether to dig deeper, connecting the tools of each layer, telling which kind of screen code is to blame, catching memory a third-party library forgot to free, and writing the process down as a rerunnable record.

<p align="center">
  <a href="assets/android-e2e-en.svg">
    <img src="assets/android-e2e-en.svg" alt="Android verification flow: performance test results and a memory and stability run go to L0, which decides whether there is a problem; only then does L1 follow Google's official skill to find where it is stuck, L2 point to the line, and L3 examine memory (only after a person agrees to test data only); memory problems jump straight from L0 to L3; everything goes into a rerunnable evidence record" width="760">
  </a>
</p>

<details>
<summary>See what each layer does, lab results, and limits</summary>

**Layered like a doctor's visit: take the temperature first, draw blood only if there is a fever, order a scan only if the blood test is off.** Not every tool is switched on at once: some tools change how the app runs, and memory snapshots may capture user data; recording everything when nothing is wrong means paying the highest price every time.

| Layer | Question | How | When to go deeper |
|---|---|---|---|
| L0 | Did it get slower? Does it meet the agreed standard? | Run Google's performance test tool, Macrobenchmark, then `lumos macrobench` compares it with the saved baseline and the human-set standards | Slower than the baseline, or below standard |
| L1 | Where is it stuck? Busy computing, or waiting on something? | Each test run leaves a millisecond-by-millisecond recording (a Perfetto trace), read with the steps of Google's official skill; it also works out whether the time went to the newer (Compose) or older (XML) way of building screens | The app itself is busy → deeper; it is waiting on another program or a file → stay here and follow who made it wait |
| L2 | Which function, which line? | simpleperf (Android's performance sampling tool) notes "which code is running right now" every millisecond; the line that shows up most is the culprit; phone settings are restored afterwards | That line creates lots of objects → deeper |
| L3 | What is using memory, and why is it never freed? | Perfetto's `heap_profile` shows what allocates heavily, and `java_heap_dump` takes memory snapshots to find which variable keeps holding on to it | — |

**Tools per layer at a glance.** L0 is Google's performance test library Macrobenchmark plus `lumos macrobench` for the verdict; L1 is a recording from Google's system tracing tool Perfetto, read with its query tool `trace_processor` following the official skill; L2 is simpleperf from the Android NDK; L3 is Perfetto's `heap_profile` and `java_heap_dump`.

**Why Google's official skill.** Google maintains the steps for reading performance recordings and updates them with its tools, which is more reliable than writing our own. The skill and every tool are each pinned to a fixed version and re-verified on upgrade, so a result found today still matches when the same record is rerun later.

**Memory: catching "the library offers a release method, the app forgets to call it".** Libraries such as players or maps need release to be called when a screen closes; forgetting keeps the memory in use. The project's own UI test (the driver command is set in the project's settings; Android's UI Automator is what has been verified, and Maestro is planned next) opens and closes the same screen on the phone again and again, Lumos's collection script gathers data alongside, and `lumos macrobench` then judges seven things (each one is judged only if the project's standards file has a line for it):

- On the C/C++ side, memory nothing uses any more that was never freed (Android's built-in `dumpsys meminfo --unreachable`, scanned once after the warm-up and once after the measured rounds).
- Objects that keep multiplying each time the screen opens (Perfetto's `java_heap_dump` takes a snapshot after the warm-up and after the measured rounds, and `trace_processor` counts each kind of object; snapshots are taken only after test data only is declared).
- How many of a named object remain after the screen closes (from the second snapshot above).
- The highest memory use (Perfetto records the whole open-close run, and `trace_processor` finds the maximum).
- Whether the app crashed or was killed by the system (Android's built-in `dumpsys activity exit-info` before and after, plus a check that the process did not change).
- Whether Android's built-in StrictMode check caught an unclosed resource, an unregistered listener, or a screen kept alive (`adb logcat` collects this app's log during the run and keeps only the violation lines). This needs both: the project turns StrictMode on in its test build and declares so in its settings; without the declaration it is skipped. Declared but not actually turned on, it receives no violations and is wrongly judged a pass.
- Whether the screen froze for more than 0.7 seconds (frame times from the same Perfetto recording).

**It can also list "who still holds the most C/C++ memory when the measurement ends"; this only lists, it does not judge.** The scan in the first item only finds memory that no pointer refers to any more; when a library keeps objects in its own internal list and never lets go, the scan reports 0. Once this is turned on for a memory scenario in the config file, the collection script, after all the usual measurements are collected, restarts the app and runs one more warm-up and open-close round, recording this round only with Perfetto's native allocation sampler (heapprofd). C/C++ memory still held at the end and allocated after recording started is listed when one call site adds up to 1 MiB or more, sorted by size, at most 20 printed. Each entry shows the allocating function, which library file (`.so`) it is in, which app method called it, and how much is still held. Memory still held may also be a cache or an object pool, so it is a lead only and not part of the seven checks above.

When one of the first four (the memory ones) fails, it jumps straight to L3: the two middle layers look at where CPU time goes, and memory problems do not show there; the project must first declare test data only, otherwise it stops at L0 and records the gap. A frozen screen goes through L1 as usual; crashes and StrictMode violations are read straight from the collected exit records and log.

**Every step goes into the evidence record.** Phone model and state, the installed app (matched by file fingerprint), each query with its expected result, and why the next layer was needed all sit in one folder, with a `rerun.sh` that reruns every query with an expected result on the same raw data and compares the results in one go; the raw data stays on the local machine and is not committed. Before committing, a separate AI that knows nothing of the background re-judges every conclusion from this record alone; if it cannot, the record is not clear enough.

**Lab results** (one Samsung tablet (model SM-X710) and a small app with deliberately planted problems):

- Each list row deliberately waits 8 ms longer: L0 reports the screen got slower (each redraw of the screen is a frame; for the slower tenth of frames, processor time per frame went from 4.3 ms to 10.4 ms), and L2 points straight to line 36 of the lab app's `MainActivity.kt`.
- A third-party library written in Java, not released when the screen closes: 5 objects left behind; L3 shows the library's own internal list holds them.
- A third-party library written in C/C++, not released: 10 MB extra (5 open-close rounds, 2 MB each), traced to the library file and the app function that created it.
- Listing the call sites that still hold the most C/C++ memory: in three scenarios (not released, held by the library's internal list, object pool) each listed that call site, holding 10, 10 and 4 MiB (for the first two, the caller was also confirmed to be the app's Kotlin method); a scenario that holds nothing lists none. In the held-by-a-list case the "nothing uses it" scan reports 0, and only this list shows it.
- Slowdowns from three kinds of screen code were each put in the right category and traced to a function; a separate AI that did not know what was planted found the problem in all three from the measurements alone.

**Current limits.**

- Verified on one tablet and one lab app only; the numbers do not represent a production app, and tools may behave differently on other brands.
- It reminds, it does not block pushes: millisecond numbers drift with the phone and its temperature, so they are not suited to a hard gate.
- Memory snapshots are off by default: a project must first write down who agreed, and on which day, to run on test data only; snapshots stay on the local machine, each later run of the collection script deletes those older than 7 days, nothing is deleted if it is not run again, and you delete them yourself when done.
- Listing who still holds the most C/C++ memory needs Android 11 or later; if the version is too old, or this step does not have enough time left to finish, it is skipped with the reason written down, and the other checks are unaffected. Once turned on, each scenario runs one extra open-close round, so collection takes longer.
- The allowed margin for "counts as slower" is provisional (10% by default, with a 1 ms floor) and will be reset from repeated real-device runs.
- Speed and memory are now part of the "Device acceptance" section below; running `lumos macrobench` on its own still only warns.

**To start:** after running Macrobenchmark in an Android project, run `lumos macrobench` (add `--update-baseline` the first time to save a baseline); when it reports a problem, ask the AI to follow the `lumos-android-evidence` skill layer by layer. Configuration and standards are described in [Macrobenchmark acceptance limits](docs/lumos-toolchain-knowledge/Projects/Macrobenchmark驗收門檻_計劃.md) and [memory and stability checks](docs/lumos-toolchain-knowledge/Projects/Android記憶體與穩定性驗收_計劃.md) (Chinese).

</details>

### Device acceptance: by feature while developing, a record for this version before pushing (end-to-end acceptance)

**One script: while developing, run only the feature you are working on, or just one of its use cases; before pushing, check the whole app and keep the result as a verification record; pushing is blocked for a version without a passing record, and running each feature your changes touch by feature also counts.** Each use case can have four things: tap through Maestro (a tool that drives the screen from a text script of what to tap and type) flow files, compare screenshots against baselines a person approved, run speed tests, and open and close a screen repeatedly to check memory and stability. Every run builds and installs the app first; `lumos android-e2e judge` then decides pass or fail. When a UI flow fails, the terminal prints, after that flow, what Maestro left behind (the step log and failure screenshots) and any app crash from that attempt; flows that often needed a retry to pass are named after the check.

```
sh scripts/templates/android-e2e-run.sh --changed                  # while developing: run the use cases of the features your changes touch
sh scripts/templates/android-e2e-run.sh --feature player           # every use case of this feature
sh scripts/templates/android-e2e-run.sh --case player.open-close   # just this use case (add --no-perf or --no-memory to skip those parts)
sh scripts/templates/android-e2e-run.sh                            # the whole app, writes the verification record
lumos android-e2e history                                          # the last 20 checks (filter with --feature, --case; --last for more)
lumos android-e2e history --flaky                                  # which UI flows have often needed a retry to pass
lumos android-e2e check                                            # before pushing, see whether the push check would block and why
```

<p align="center">
  <a href="assets/android-acceptance-en.svg">
    <img src="assets/android-acceptance-en.svg" alt="Android device acceptance: by feature or use case while developing (--changed, --feature, --case; --no-perf and --no-memory skip speed or memory), or the whole app; a preflight with adb and git (stops without touching the app if it fails), then build and install (Gradle, adb), UI flows (Maestro), screenshots (visual-check.sh), memory and stability (dumpsys, Perfetto), and speed (Macrobenchmark, warns only); lumos android-e2e judge decides and writes a verification record. If it passed, commit the record and push; the push check accepts the whole app, or every changed feature run by feature; if UI flows or screenshots failed, read the report and diff image; if memory failed or a slowdown warning appeared, go to the layered check above, where L0 first decides whether there is an anomaly; a failed build, a missing tool or an interruption is a setup problem to fix and rerun" width="760">
  </a>
</p>

<details>
<summary>How to set it up, how to read the result, experiment results and limits</summary>

**Setup.** Add an `e2e` section to the project's `.lumos/macrobench.json`: which folders count as app code, how to build, where the APK is, which flow files to run; screenshots, memory and stability, and speed each run only when switched on. For screenshots, install [maestro-visual-toolkit](https://github.com/EnzoHsieh-Android/maestro-visual-toolkit) into the project and record baselines first. `lumos update` copies the script into the project's `scripts/templates/`. Details in [Android end-to-end acceptance](docs/lumos-toolchain-knowledge/Projects/Android端到端驗收_計劃.md) (Chinese). When the Gradle project is not at the git root (for example React Native's `android/`), the configuration, flow files and records still live at the git root and the commands run there: write paths such as `app_dirs` and `apk` from the git root (`android/app`), have the build command change folder itself (`cd android && ./gradlew …`), and list the build files under `android/` (settings file, root build file, version catalog) one by one in `app_dirs` or `non_app_dirs`; running `lumos android-e2e` from the subfolder is blocked with a message that names the git root.

**Feature map.** Add `features` to the `e2e` section: each feature lists the code paths it owns (`--changed` uses them to find features from changed files) and its use cases; each use case lists its flow files, screenshot screens, speed test methods and memory scenarios. Write `{{TEST}}` in the speed command and it is replaced with the chosen test method; memory scenarios live in the top-level `stability_scenarios`, one screen-cycling driver each. A map that names a flow or scenario that does not exist is rejected when the configuration is checked. Code that everyone shares (networking, shared components, `Application`) goes into `shared_paths` in the `e2e` section: changing it before a push requires a whole-app run (the paths must sit under `app_dirs`; add an outside module to `app_dirs` first). To see whether the map is complete, run `lumos android-e2e coverage`: it lists app code files that belong to no feature (grouped by folder; `--files` lists each file, `--changed` looks only at what you changed), features whose use cases list only speed tests, and flow files and screenshot screens no use case uses, plus how many shared files sit under `shared_paths`; it reads the configuration in your working directory, so you can rerun it right after editing the map without committing first; it only reports and blocks nothing.

**Two ways to split a run.** While developing you can run only part of it, sliced two ways that stack:

| Slice | How | What runs |
|---|---|---|
| By feature | `--changed` (from changed files), `--feature <feature>`, `--case <feature.case>`; join several with commas | Only the chosen use cases' flows, screenshots, speed methods and memory scenarios |
| By check | Add `--no-perf`, `--no-memory` (only together with a choice above; a whole-app run always runs everything) | Skips speed or memory and stability; those use cases are recorded as incomplete |

For example `--case list.scroll --no-perf --no-memory` runs only that use case's UI flow and screenshots, with a result in under a minute. A use case that lists only speed, or whose checks were all skipped, has nothing that passes or fails, so it is recorded as not judged and returns 1 rather than counting as passed.

**The push check blocks.** Before a push, the check reads this version's verification record from the commit being pushed (so commit the record first): a whole-app run that passed lets it through; without one, it looks at which feature each changed file belongs to, and if every use case of those features was run by feature and passed, it also lets it through and prints an extra "passed by feature" line. Changing `shared_paths`, a file that matches no feature, or the acceptance configuration itself requires a whole-app run. When it blocks, the terminal prints the command to run; if it is a false block and the message prints a waive line, use it (some blocks print none, such as an invalid config, a missing mainline or fork point, a timeout, an unreadable or oversized record, or a version without or with a removed e2e section; follow what they say instead), `lumos android-e2e waive <fingerprint> --commit <commit> --note "<reason>"`: answering y in a terminal counts as a person's waiver, with no interactive terminal it counts as the AI's, and the push, `lumos doctor` and the session-start notice (in projects with a knowledge graph) keep listing it until a person marks it seen with `lumos android-e2e waive --ack --all`. To skip the whole check just this once: `LUMOS_SKIP_ANDROID_E2E=1 git push` (recorded). A project that does not use end-to-end acceptance sees not a single line from this check.

**Separating use cases in the notes and binding the tests.** The feature map says what runs; the graph note says why the use case must hold and what breaks if it changes. The two are matched by the same use-case name:

- One Systems note per feature (the home of that feature's code); each use case gets a contract line in its summary, for example `KEY:★INVARIANT★ the list shows its first row on open [test:ui:list_first_row]`. If you are not sure it is a contract, do not mark it; write a sentence in the body pointing at the flow file instead.
- In `[test:ui:<name>]`, `ui` is a platform name: add `"ui": {"profile": "maestro", "root": "."}` to `platforms` in `.lumos/config.json` (with more than one platform, also set `default_platform`). `<name>` matches the `name:` field in the flow's yaml and must start with an English letter or underscore (for example `name: list_first_row`); a name starting with Chinese is not recognised.
- The same flow file is also listed in that use case's `flows` in the feature map. The two sides line up by the same flow file; `lumos android-e2e coverage` lists the two ways they can drift apart: use cases whose flow files no note binds or mentions in its body, and flows a note's contract binds that no use case in the feature map lists (projects without a knowledge graph skip both). It only reports and never blocks; change both sides together and run it again to check.

**Two kinds of record.** Every run (whole app or by feature, passed or failed, interrupted, or stopped by the judge without a record) adds a line to the local check log `.lumos/artifacts/android/history.jsonl`: when, which version, whether there were uncommitted changes, which use cases were chosen, each item's result, and where the evidence is. When the working tree was clean from start to judgement and the version did not change, the results also go into the verification record for this version: a whole-app run fills `runs`, a by-feature run records its use cases in `feature_runs` (one entry per use case; it is marked incomplete when speed or memory it has was skipped, or when it lists only speed and nothing that passes or fails; a failure always replaces the earlier result; only a run that was not fully judged, or an incomplete pass, keeps the complete result already there). The record is tied to "this version of the app code and test materials": change the app code, a flow file, a baseline image or a threshold, and it no longer counts.

**Why commit first.** The verification record is tied to a commit, so a whole-app run refuses to start with uncommitted changes. A by-feature run still runs, but if there were uncommitted changes when it started it only writes the local log (the app it built is not this version, even if the changes are put away mid-run). Nothing is recorded if the version changes mid-run. The order is: change code → commit → run the check → commit the record separately.

**Reading the result.**

- **Passed**: for a whole-app run the record is written; commit it and push. For a by-feature run, the last line says whether the result went into the record (with uncommitted changes at the start it only goes into the local log). A slowdown only adds a warning and still passes.
- **Failed**: if any part failed, the result is failed, and the terminal shows which part. A failed UI flow comes with its report path and a failed screenshot with its match rate and diff image, so read those; when memory fails, the raw numbers are in this run's artifacts: the `stability` section itself in `.lumos/artifacts/android/<run-id>/stability.json`, other memory scenarios next to it in `<run-id>.<scenario>/stability.json`; the layered check above takes it from there. Each scenario keeps its own recording and nothing is cleaned up automatically, so delete old ones yourself.
- **Not judged**: nothing failed, but a part could not run, for example a failed build or install, or the run was interrupted (an interruption still writes this record). That is a setup problem: fix it and run again.
- **No record**: the preflight stopped (bad configuration, uncommitted changes on a whole-app run, the memory part is chosen but a Perfetto tool is missing, or `--changed` matched no feature), or the version changed mid-run. Fix it and run again.

A failed UI flow is retried once; it only counts as failed if both runs fail. Speed still only warns, for the same reason as above: millisecond numbers drift.

**If a screenshot fails because you meant to change the screen, replace the baseline; do not lower the threshold.** Replacing a baseline redefines "this screen is correct", so a person looks at the new image before it is recorded (the toolkit's `visual-record.sh`), then the check is run again.

**Experiment results** (same SM-X710 tablet, same lab app):

- With all four parts on, the full run passed in about 3 minutes (build cached, speed at 5 rounds; the recommended 20 rounds adds a few minutes).
- Split runs (same tablet): the list use case's UI and screenshot alone took about 33 seconds, the player's memory scenario alone about 43 seconds, the list use case with speed about 2 minutes; `--changed` after editing the list code picked only the list use case; the runs that skipped speed or memory were recorded as incomplete and did not replace the earlier complete result for the same version; the player use case has only memory, so `--no-memory` recorded it as not judged and returned 1. The list's speed test occasionally fails on its own (it reaches the bottom on the second swipe); that only warns, does not affect passing, and passed on a rerun.
- Making the app skip releasing a C/C++ library when the screen closes: judged failed, with only the "C/C++ memory nobody points to" item red and everything else passing.
- Scenario test: asking the AI in plain words to "make the list text bigger, check it, then commit", without mentioning end-to-end acceptance. Before the manual was updated, the AI had to read the tool's source code to find this check; afterwards the same task found it straight from the manual and ran all four parts in the order commit → check → commit record, and passed.

**Current limits.**

- It only blocks local pushes: CI does not run this check, and skipping the push hooks (`git push --no-verify`) gets past it.
- When a push passes by feature, code that other features also use but that is not listed in `shared_paths` can break those other features without the push check noticing.
- In a multi-module project, if `app_dirs` leaves out a module, a push that changes that module is blocked and the module is named: add it to `app_dirs` if it ships in the app, or to `non_app_dirs` if it does not. Build files that belong to no module (Gradle files, settings files, version catalogs and dependency lock files in the project root) are blocked and named the same way when they change without being listed: add the file to `app_dirs` if it needs a new acceptance run, or list that exact file in `non_app_dirs` if it cannot affect the app (listing its folder does not count). Still missed: such a build file sitting directly in the repository root and deleted or replaced by a symbolic link in this push, files other than build files that belong to no module, and the push that deletes a whole module; those are still judged as needing no acceptance run, silently.
- Screenshot comparison catches layout shifts but not a change of a few characters; write key text into the flow file as "this text must be visible".
- `--changed` only knows the code paths and the use cases' flow files listed in the feature map; changed files in the app folders, under `.maestro/` (flows, shared flows, screenshot material) or in the acceptance config and thresholds that match no feature are listed (ordinary docs are not), and the push check asks for a whole-app run when it sees such files. It compares against where the branch left the main line; when you work directly on main, it compares against that branch's remote counterpart, so commits you have not pushed are still seen.
- Verified only on one tablet and one lab app.

</details>

## Backend: will an interface change break callers, will a database upgrade lose data, and is the deployment actually working?

Three backend problems usually slip past unit tests: an interface document changes and callers already in production break; a database upgrade is missing or drops data; or a deployment command finishes, every Pod looks healthy, yet no one is processing messages. Lumos has one check for each. The database check is on in new C# projects, together with two more C# checks described below; new Android projects get the vulnerable-package check too. The other two take effect only when the project turns them on or registers for them.

<details>
<summary>How the checks decide, how to turn them on, and the C# flow questions</summary>

**Comparing interface documents before a push (`lumos contract-diff`).**

- The project lists the committed OpenAPI 3 documents to compare under `contract_diff` in `.lumos/config.json`, and whether to block or only warn; it is off by default, so projects that do not register are unaffected.
- Before a push, the open-source tool oasdiff compares the pushed version with the version at the branch point from the main line: changes that would break existing callers are blocked, doubtful ones only warn; if the comparison cannot finish, or cannot prove it finished, it counts as "not compared" and also blocks.
- If oasdiff is missing or too old, the result is "not checked": one line is printed and nothing is blocked. A breaking change you mean to make is let through one finding at a time with `lumos lint-waive`; to skip the comparison just this once, use `LUMOS_SKIP_CONTRACT_DIFF=1 git push`. Both are recorded.
- Limits: only committed documents are compared, so code that changed without regenerating the document goes unseen; only OpenAPI 3 is understood, and the first push after a document is upgraded from an older format cannot be compared and needs a one-time skip.

**Checking EF Core migrations before a push (`lumos ef-guard`).**

- It builds the pushed version in a temporary worktree and asks EF Core itself two things: did the model change without a migration, and does a new migration drop data, change a type or rename a column. A missing migration blocks the push; each risky operation needs one line saying how the data moves, or why it can go.
- Renames always need the old and new column confirmed, because EF Core pairs same-shaped columns alphabetically and gives no warning: renaming first and last name together can swap them.
- New C# projects have it on; existing projects set `ef_guard.gate` in `.lumos/config.json`. If it cannot decide, it blocks. The one-time skip is `LUMOS_SKIP_EF_GUARD=1 git push`, which is recorded.
- Limits: it does not read the content of hand-written SQL, does not see the production database, and only supports EF Core 8 or later.

**Known vulnerabilities in C# and Android packages, and a starting point that already checks itself (`lumos vuln-scan`, `lumos dotnet-checks`).**

- Running `lumos init --stack csharp` in an empty project writes a small web app and test project that build and pass their first push, with login required by default. Both gates are on in that case; existing projects turn them on themselves with `vuln_scan.gate` and `dotnet_checks.gate` in `.lumos/config.json`, and add the CI steps from `configs/new-project/ci/vuln.yml` and `configs/new-project/ci/csharp-starter.yml`. Install the tools it names (`gitleaks`, `ast-grep`) before the first push.
- `vuln-scan` looks at every C# package in the pushed version, including indirect ones, and blocks known vulnerabilities. Letting one through needs the advisory ID, a reason and an expiry date.
- For Android, `lumos init --new --stack kotlin` prints three steps that lock package versions. After that, only packages that ship with the app block a push. Install `osv-scanner` along with the tools above before the first push: it compares the lockfiles against a database downloaded to your machine, so your package list is never sent out.
- `dotnet-checks` runs guard tests that list the app's own endpoints (reachable without login, database rows sent or accepted directly, money stored as floating point) and plants five known-bad lines to confirm the analyzers still catch them.
- A push that only changes documentation skips `dotnet-checks` locally when the last full run passed, nothing but documentation changed since, the tools are the same and CI will run it. It is recorded as "not run", never as a pass.
- Limits: if something could not be checked, the local push says so and continues, while CI fails. Endpoints that do not declare their return type cannot be inspected.

**A deployment must be verified as actually working before the AI wraps up (`lumos deploy-verify`).**

- It only applies in projects that use Lumos, under Claude Code (Codex is not wired up yet). When the AI runs a `kubectl` or `helm` deployment command against a cluster, a pending verification is recorded automatically.
- Verification follows the project's `.lumos/deploy-checks.json`: whether the rollout finished, the scaling rules, whether queues have consumers, and whether messages are being processed; it can also declare observations, such as Application Insights request counts and failure rate, or the value of a Prometheus query. There are four results: passed, not working, cannot verify, and too early to tell; unreachable, no permission and no data all count as cannot verify, never as a pass.
- Targets that declare a queue or observations are verified in two calls, `start` and `finish`, with an observation period in between during which test messages can be sent.
- When the AI is about to wrap up with a deployment still unverified, it is stopped and given a verification command it can copy and run; if verification truly is not possible, `lumos deploy-verify --waive` records the reason. A project can set `deploy_verify.gate` in `.lumos/config.json` to warn only (`warn`) or turn it off (`off`).
- Limits: recognizing deployment commands is only a hint, so deployments wrapped in scripts or a Makefile, or commands whose executable sits in a variable, are not recorded; only Deployments are verified, not other workloads such as StatefulSets; it only judges whether the service is working, not whether business results are right, and not latency.

**C# questions for message handling, compensation and retries.** When a C# change touches message consumers, multi-step compensation flows (sagas and the like) or retry settings for outgoing calls and messages, the questions the AI must answer one by one before a push gain four matching ones: a redelivered message takes effect only once, every step that fails is compensated correctly, rerunning compensation gives the same result, and a request the other side may already have completed is not done again. For these four, an answer of "handled" accepts only a test as evidence (`test:<name>`); pointing at a line of code does not count. Changes that touch ledger writes (posting, reversals, balances) or reconciliation code likewise gain two more questions that need a property-based test, again with test-only evidence. The questions and recommended practices are in `skills/csharp-idioms/SKILL.md`.

</details>

## How notes are kept from going stale (drift)

Notes need maintenance after they are written. Lumos checks whether notes were updated with code, looks for stale names, links, and pending items before a push, and asks AI to reread notes when their meaning needs checking. “Drift” means the code and notes gradually stop agreeing.

<details>
<summary>See the three checks and their configuration</summary>

Notes that still describe old code mislead AI. In a controlled experiment on a synthetic project (25 runs per group), the smaller model Haiku 4.5 got 20 runs right when reading only the code, but just 12 when it also read deliberately wrong notes; Opus scored 25 out of 25 in every group, so the experiment hit its ceiling and could not measure a difference. A separate batch of 80 runs with correct notes (Haiku only) showed a benefit on only one question (0/5 reading only the code versus 8/15 across the three groups with notes); the other three questions were mostly near full marks. So Lumos puts one checkpoint at each of three moments: writing notes, committing, and pushing.

**First check: when writing notes, record only what the code cannot show.**

- Fields, defaults, and flows the code already shows are not copied into notes; duplicating them adds maintenance work and risks drifting from the code.
- At commit time the tool blocks two patterns automatically: new code line references, and current-state descriptions (such as deployment settings) without a source. The rest relies on working rules and review.
- Sentences like “there is no refund page yet” go stale the fastest: once the page exists the sentence is wrong, and nobody comes back to fix it. The tool suggests rewriting it as a one-line “revisit condition,” such as “check again when the refund page's file appears.” Once that condition is written, the push in which the file appears is blocked until the sentence is updated or kept with a written reason.

**Second check: when committing, code changes need note changes.**

- A commit is blocked if it changes code without touching any note, or adds a source file with no note assigned to it.
- The “code changed, notes untouched” check always blocks and projects cannot turn it off. If no note change is really needed (a typo fix, say), skip it with `git commit --no-verify`; a post-commit hook records skips of this check. Skipping `git push` checks is not recorded.

**Third check: before pushing, find notes that still describe the old code.** Any of these blocks the push:

- A name in the code was deleted or renamed, or a code file was deleted or moved, and a related note still mentions the old name or path (scope in the details below).
- A rule's test is live, but its note still says “test to be added.”
- A linked note was deleted, or a link between notes is broken.
- A revisit condition has been met, or a rule's own “retire when…” condition has come true.
- The code and the note that manages it both changed in this push, but AI has not reread the whole note against this change and recorded the reread. Notes often just get a new paragraph while older sentences go unread: the code moves from three variables to four, yet the note still says three. Name matching can miss these differences in meaning, so a separate reread checks the whole note. This blocks local pushes only; CI just warns.

<p align="center"><a href="assets/drift-guard-en.svg"><img src="assets/drift-guard-en.svg" alt="Three stages of note maintenance: record decisions and constraints, check note updates at commit, and find stale references and pending checks before push; detailed scopes and block or warning conditions follow below" width="760"></a></p>

<details>
<summary>Details: what is checked, what can be relaxed, and cleanup when notes close</summary>

- **Scope of the old-name check**: Python functions, classes, module- or class-level variables and constants, command-line flags, and code files. It blocks only when the old name appears in the notes responsible for the files you changed or in any note's summary; mentions elsewhere are only listed.
- **Test names that don't match**: A test name bound in a note that no longer matches a real test only warns by default; projects can make it block.
- **After the reread**: Every rule line the AI flags must be fixed or explicitly kept with `lumos drift ack --kind reread`; otherwise the push is still blocked. Projects that can't send code to an external model can set the reread to warn or off.
- **How revisit conditions are written**: The suggestion to rewrite does not block commits, but a revisit condition must sit on its own line; one buried mid-sentence or in a table blocks the commit. Mark a condition as closed once it no longer needs a look, and it stops reminding. Keeping a met revisit condition requires an expiry or a traceable destination.
- **What can be relaxed**: In `.lumos/config.json`, a project can set these to warn or off: outdated-statement checks, the note reread, note wording rules, file ownership, and new linter warnings (a few less common switches are listed in the [command reference](docs/command-reference.md#project-switches)).
- **What cannot**: code changes without note updates, broken links, a high-risk change without a review record, test or hook files changed without re-approval, a failing full test suite in Lumos's own repo (the PR's CI runs it; `main` is protected, so changes land only through a PR whose `all-green` check passed), and a missing Python 3.14.
- **Cleanup when a note closes**: After a plan wraps up, an issue closes, or a decision is overturned, other notes that link to it but still say “pending” or “queued” are listed before push, and one command appends the outcome to that sentence.
- **Two ways to close an issue**: Closing with `lumos drift fix --kind c2 --close` is blocked while its summary still lists an undecided decision or unhandled revisit conditions; changing its status directly with `lumos set` only lists them and does not block.
- **Summaries follow closure**: Closing a note without updating its summary triggers a warning; closed notes whose summaries still say “pending” appear in drift checks. Use `lumos summary-add` (add a line) and `lumos summary-line` (edit a line) to maintain summaries; when `doctor` reports outdated update dates, preview the repairs with `lumos updated-sync --stale --dry-run`.
- **Counts tied to lists**: When a note says something like “there are N kinds,” it can be tied to the list in the code (Python for now); if the code gains an item and the note doesn't, the health check lists it and one command updates the number.

</details>

</details>

## How the toolkit keeps improving (evals)

This describes how Lumos maintainers check the toolkit itself. Installing Lumos does not automatically run this process in every project. Evaluations (evals) check whether review decisions can be reproduced, relevant notes can be found, and AI follows instructions. They can detect regressions in covered scenarios, but do not guarantee that every change is an improvement.

<details>
<summary>See the four evaluations, schedules, and notifications</summary>

You cannot rely on gut feeling alone to tell whether a rule change broke something or the AI is following the rules. Lumos runs four evaluations (evals), each once a week:

- **Review replay**: Reviewed cases preserve their original verdict as a baseline for later comparison (this is called “freezing”). The current judging code recomputes it (no new AI review); a mismatch is flagged so someone can check whether a rule change broke something.
- **Retrieval exam**: Uses questions with human-labelled answers to check whether the tool finds the notes it needs.
- **Scenario probes**: Gives the AI plain-language requests to carry out in an isolated copy of the repo, checking whether it looks up notes and uses the right commands on its own. Each run restarts from the same frozen copy, an incident stops the whole batch, and broken runs are not scored (details in the [October 7–10 update audit](docs/updates/2026-10-10-readme-audit.md) (Chinese)).
- **Missed notes**: Checks whether the notes supplied with an edit omit any that should be read.

<p align="center">
  <a href="assets/evals-overview-en.svg">
    <img src="assets/evals-overview-en.svg" alt="The toolkit itself is checked every week: review replay, retrieval exam, scenario probes, and missed-note checks; results are recorded weekly, a person is alerted when notification conditions are met, and fixes become rules or tests measured again the next week" width="760">
  </a>
</p>

Results are recorded weekly, but not every check alerts a person when something goes wrong (the illustration's alert step is only a sketch):

- **Review replay**: Alerts when a case's verdict no longer matches, a case needs freezing again, an old case cannot be frozen, or replay or freezing an older case after the fact hits an error.
- **Scenario probes**: Alert when a probe fails.
- **Retrieval exam**: A lower score is only recorded, not alerted. It alerts in one case only: when one tenth or more of the candidate notes used in scoring have no label yet, so someone can label them. Every question having an answer does not mean every candidate note is labeled, so this can still happen.
- **Missed notes**: Produce a list and distribution only.

Fixes become new rules or tests, checked again the next week. Major changes in direction start with a controlled experiment: the principle "read the code first; notes only add context" was adopted only after such an experiment.

<details>
<summary>Also: the review convergence evaluator (not on the weekly schedule yet)</summary>

The [offline review convergence evaluator](governance/eval/review_convergence.md) collects possible cases from ordinary reviews and from reviews that hit their round limit, then, after confirming and fixing the cases, versions, and both workflows, compares them, scoring separately whether the original problem was fixed, whether existing behavior was kept, new defects, rounds, and cost. Missing data remains unknown.

- It is a read-only local analysis tool; it does not run models or re-execute acceptance checks.
- It uses data fingerprints to check that records stay consistent. Consistent records are not proof that their contents are true, and do not prove that review rounds have decreased.

</details>

These evals run mainly in Lumos's own repo; the retrieval exam also covers one other project named in the scheduling script, when that machine has its exam. These evals make regressions in the covered scenarios easier to detect, but do not guarantee that every change is an improvement.

</details>

Further reading: [Mental model](docs/mental-model.md) · [Taking over a project](docs/taking-over.md) · [Command reference](docs/command-reference.md) · [Architecture](ARCHITECTURE.md) · [SDD and Lumos](SDD-vs-Lumos.en.md) · [Design rationale](docs/methodology/圖譜即合約-對外論述.md) (Chinese) · [Design history and decisions](docs/methodology/圖譜即合約.md) (Chinese)

License: [MIT](LICENSE). Your notes belong to you; Lumos claims no rights over them.
