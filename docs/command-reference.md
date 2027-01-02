# Command reference

[← back to the README](../README.en.md) · [繁體中文](指令參考.md)

> **First, one thing: you won't run these day to day.**
>
> The way you use Lumos is **plain conversation** — you talk to Claude Code or Codex the way you normally would, and it decides when to look something up and when to write it back. Installing injects this routing table into `CLAUDE.md` / `AGENTS.md` and wires up five checks that fire on their own.
>
> This page exists for two reasons only: **so you can look something up when you want to, and so you can see what the AI is doing behind the scenes.**

<p align="center">
  <img src="../assets/workflow-en.svg" alt="A session has four stages: arrive and read, work and write back, wrap up and self-check, and a final gate before push" width="900">
</p>

A zero-dependency Python command with more than eighty top-level subcommands. **`lumos --help` is authoritative**; this page lists the ones you'll actually meet.

---

## 1. Arrive: read before you touch

```bash
lumos search <words>             # full-text search, ranked by relevance
lumos context <node> [--brief] [--include-superseded]   # this note plus its neighbours, contracts pinned on top; summary entries marked superseded are hidden (with a count) unless you ask for them
lumos contracts [<node>]         # every contract: what must not change, and its bound test
lumos impact --file <file>       # which notes this file touches, and what bit people before
```

> **Searching CJK: put spaces between concepts.**
> `lumos search "void refund points"` ✅
> A whole sentence gets matched as one phrase and will almost always return nothing.

**Zero results doesn't mean it isn't recorded.** Look at the per-word coverage line to see which word scored zero, try a synonym, and after three tries ask a person.

The rest of the reading commands:

```bash
lumos decisions <node>           # decisions made here, and whether any were overturned
lumos map <node>                 # the neighbourhood tree
lumos links / backlinks / recent / stats
lumos query --tag <family/value> [--active] [--linked <node>]
lumos stale --candidate --match <words>   # which verifications are due for a re-check
lumos handoff <plan node>        # pick up a half-finished plan: git state of each file the plan names, what the last round was touching (read-only; doesn't judge progress); recognised path prefixes are the fixed ones plus the repo root's top-level folders, and paths with an unknown prefix get their own line
```

---

## 2. Work: write back as you go

```bash
lumos new system|issue|project|verification <name>   # scaffold a new note
lumos set <node> <field> <value>                     # single-value fields, like status
lumos append <node> related|verified_by|... "[[X]]"  # add a link (one at a time)
lumos decision-add <node> "<content>" --decided DATE # record a decision
lumos summary-line <node> "<old fragment>" "<new fragment>"   # change one summary line without hand-editing the header fields
lumos summary-add <node> "<one line>"                         # add a summary line (needs a prefix; runs the commit-time note-shape check first)
```

**Every one of these verifies its own write.** Don't hand-edit the structured fields at the top — the classic trap is several links on one line, which grows a "ghost node".

Contracts and verification:

```bash
lumos guard list [--unbound]     # which contracts still have no test bound
lumos guard scaffold / bind / audit    # scaffold a test → bind it → independent review (Kotlin/Java multi-module: the scaffold goes to the test folder of the module holding the note's files; if it can't tell, it stops and asks for --out)
lumos guard kill <node>          # break it for real in a sandbox and check the test goes red
lumos signoff <node> --note ".." # a human sign-off, for the half a tool can't answer
lumos signoff <plan> --expected --note ".."   # sign a plan's expected-value table: required before push for high-risk plans with new-behavior clauses; plans that don't require a sign-off (low-risk etc.) may sign voluntarily (not required by the push gate; the fingerprint is recorded, and for plans the door judges low-risk spec-gate prints one line saying whether it still matches); answering y records a human sign-off, no terminal records an AI sign-off; changing any cell needs a new sign-off
lumos spec-trace <plan node>     # per clause: bound to a test / manual / untagged / dangling (legacy claim column kept for reference)
lumos spec-origin <plan node>    # who decided each row of the expected-value table (quote found, already there, AI decided, still to ask) and which rows cite it wrongly; --decisions rows prepares a row-by-row check by an uninvolved AI; scans six fixed categories first (bad input, permissions, legacy data, failure paths, malicious input, boundary values) and picks one per category, at most five questions (advisory, never blocks)
lumos spec-gate <plan node>      # run this once a design is written: clause grammar, bindings, rollback section (blocks); runs the bound tests once: for low-risk plans red/green is a pass condition (blocks if unmet), high-risk only prints; a high-risk plan with new-behavior clauses needs a "## 預期值表" expected-value table (clause | input | expected | source) and blocks if it is malformed; red contract tests of dependent features always block; a low-risk plan with a voluntary sign-off gets one extra line after the door line saying whether the expected-value table still matches it (never blocks)
```

Test quality (read-only scans and evidence collection; it does not judge business answers):

```bash
lumos test-quality capabilities                 # which languages and evidence formats are actually supported
lumos test-quality scan <test file or dir> [--json]   # find suspicious patterns such as self-comparison or re-implementing the code; zero candidates does not mean the tests are useful
lumos test-quality capture …                    # explicitly run a trusted local test runner and save JUnit plus source snapshots (no sandbox)
lumos test-quality check <baseline> <fault> <restored> --target <class::test>   # verify three capture receipts: baseline green, target assertion red on the fault, green again after restoring
```

---

## 3. Wrap up: check yourself first

```bash
lumos lint <node>                # quick check on one note
lumos doctor [--ci]              # health check across every note (--ci blocks)
lumos enforcement                # is each layer of protection wired up (wiring, not judgement)
lumos gov [<node>]               # local ledger: who got stopped by which gate
lumos updated-sync --stale [--dry-run]   # when doctor says the updated date lags, set it to today in one go (preview with --dry-run)
lumos events [--session <id>]    # what recent Claude sessions did (event ledger, read-only)
```

Notes out of step with current state (drift):

```bash
lumos drift scan [--json]        # health-check the whole graph for sentences out of step with current state; produces a to-fix list (no blocking, no ledger)
lumos drift fix <node> <line> --kind <kind> [--dry-run]   # fix one item from the scan list with the tool (c1–c6, count, changed; changed replaces a revisit condition's code-body fingerprint with the current value); commit it together with the fix ledger
lumos drift fix <issue> <line> --kind c2 --close --status <closed value> --reason "…"   # close an issue; blocked first if the summary still has an undecided decision or unhandled revisit conditions
lumos drift ack <node> <line> --kind <kind> --reason "…"  # record that a line stays as is (counts once committed); --kind reread for rule lines flagged by the reread
```

**These only list, they don't block; deal with them when you see them:**

```bash
lumos set <node> revalidate_when …    # changing when to re-verify: lists sentences in other notes that link here and mention it, with the new list
lumos set <issue> status <closed>     # lists summary decision lines still undecided and unhandled revisit conditions (only drift fix --kind c2 --close blocks)
lumos note-shape --staged             # the check the pre-commit hook runs (it blocks new code line refs and unsourced status descriptions); these parts only remind: split a line binding several tests; tag count sentences; don't point to list items as "item N"
```

**`lumos doctor` also lists**: sentences pointing to a revisit condition another note no longer has; its retirement candidates also cover plans bound only to `[manual:]` clauses.

**When dispatching reviewers**: when the impact range can't be computed, such as a session opened in another project or commits in the range missing here, Claude's dispatch hook adds a line at the end of the dispatch text; a malformed range is not covered.

**The governance ledger**: which gate stopped whom, and who bypassed what, all lands in a **local** ledger — never committed, never uploaded.

```bash
lumos gov                # timeline of every gate event
lumos gov OrderService   # which gates stopped this node, and whether hard or soft
```

It's for **visibility while you develop** — wherever it keeps going off is where something needs attention. It isn't a compliance artefact.

---

## 4. Before you push: the final gate

```bash
lumos pitfalls --diff <range>    # risk tier for this change (standard / high)
lumos bound-tests --diff <range> # actually run the tests bound to the contracts you touched
                                 # red here means fix the test, not add a review record
lumos code-loop check|pass|skip  # review record for high-risk changes; check also runs the stack-question disposition gate (checked on push)
lumos code-loop dispositions <file> [--branch <name>]  # answer the triggered stack performance questions before pushing (template: lumos pitfalls --diff <range> --dispositions-template --carry)
lumos code-loop recall-miss <id> --note "..."  # a reviewer found an issue matching a question the triggers missed
lumos loop status <id>           # convergence verdict for a design or code review loop
lumos loop fix-check <id> --round rN   # after code review fixes, before the next round: check the fix record and post-fix tests (advisory; about 5 minutes, run it in the background)
lumos loop cap-decision <id> --decision extra-round|accept-risk --note "…"   # cap reached without passing: check the direction on the web first (at least two sources), then record the human decision (one more round, or accept the risk)
lumos loop retro <id> --template --write | --check | --record | --skip --note "…"   # after recording a human decision, write the capped-loop retrospective before continuing
lumos loop escape <id> --stage … --severity … --desc "…"   # a defect attributable to a passed loop was found downstream: log an escape (--list shows the ledger)
lumos lint-waive <fingerprint> --note "…"   # the new-warning gate blocked a false positive: allow it with a reason (at least 10 characters besides whitespace), on record; answering y at a terminal records a human waiver, no interactive terminal records an AI waiver (origin); eight Kotlin rules that are mostly false alarms only hint and never block: use the same command with --rule <id> and a reason starting with 真的: (real) or 假的: (false) to say which it was; --list shows what was allowed and marks AI waivers, --ack --all marks them reviewed
lumos note-audit reread-prepare --diff A..B --orchestrator claude|codex   # reread: one item file per home note to hand to a judge
lumos note-audit reread-record --prepared <item file> --report <report>   # record the judge's report as a comparison record (counts once committed)
lumos note-audit reread-check --diff A..B [--gate]   # the pre-push hook passes --gate and blocks per note_reread.gate; CI and manual runs omit it and only print
lumos testmap affected --diff .. # suggests which tests to run for this change
lumos anchor verify|approve      # tamper fingerprints for test and check files
lumos ci-wait / ci-status        # wait for CI after a push / check the last result
```

Use `lumos ci-wait` rather than `gh run list` — the result has to land in the governance ledger.

Besides code patterns, a project can list its own sensitive paths: put `{"paths": ["src/Payments/**", "**/payment/**", "src/Auth/"]}` in `.lumos/risk-paths.json`, and `lumos pitfalls --diff` reports high whenever a listed file changes, naming the files in the reason.

- **Pattern syntax**: only three forms are accepted — a path with a fixed first segment plus `*` or `?` (a star crosses slashes), one leading `**/` (any depth), and a trailing `/**` or trailing slash (the whole folder); any pattern that does not end in `/**` matches both that file and anything under a folder of that name, with or without wildcards (`src/Payments` also adds `src/Payments/**`, `src/*/Payments` also adds `src/*/Payments/**`); a pattern ending in `/**`, `/*` or a slash also matches the folder path itself (`src/Payments/**` and `src/Payments/*` also match `src/Payments`); a single segment with a trailing slash such as `Payments/` matches a `Payments` folder at any depth, as in git (same as `**/Payments/**`), and a wildcard-only one such as `*/` is rejected. Each pattern needs at least two segments, and the first segment after a leading `**/` must be a fixed name. A `**` in the middle, square brackets, braces, a leading exclamation mark, backslashes, a `.` or `..` segment, doubled slashes, and leading or trailing whitespace are rejected. At most 200 patterns, at most 256 KiB, and `paths` is the only key allowed.
- **What is compared**: files added, modified or deleted in the range, and both the old and new path of a rename; test files and docs are compared too. Case sensitivity follows the operating system (case-sensitive on macOS and Linux, case-insensitive on Windows). A submodule update only shows up as the submodule path itself; `libs/pay`, `libs/pay/` and `libs/pay/**` all match it.
- **Changing the list is itself high**: a push that adds, modifies, deletes or renames this file is high, including the push that first creates it.
- **Takes effect after merging to mainline**: the list is read from the fork point between the branch and mainline, so patterns the branch itself adds or removes do not count this time. With no local main or master, the start of the range is read; on the very first push of a repo, the pushed version is read. Two more kinds of versions are merged in, which can only raise the level: every mainline tip found locally (main and master, local and remote-tracking), always, wherever the range starts, so a stale local main, a branch pushed in two steps, or a branch sharing no history with mainline still sees the mainline list; the start of the range when it is not the fork point; and the commits the remote already has (the parents of pushed commits that are not yet on any remote-tracking branch), and every remote-tracking branch tip (deduplicated by list content), which is how a mainline not named main or master is still seen even when the list was added after the branch forked; the cost is that any remote branch that widens or breaks the list raises everyone's pushes. Each kind only counts versions that actually carry a list with distinct content; when git fails for one kind, only that kind is skipped and the other kinds and the fork-point list are still matched; when any kind has more than 8 distinct lists, it cannot all be read and counts as a hit (except for pushes that only touch ledgers and review records) — a project with many remote branches that each changed the list stays high, and pruning stale remote-tracking branches (`git fetch --prune`) restores it.
- **When it cannot be read, review more**: a list that exists in that version but cannot be parsed, a fork point that cannot be computed while the project has a list, or a failure to list the changed files all count as a hit (except for pushes that only touch ledgers and review records). No list file in that version means nothing is declared.
- **Cost**: a list that is too broad makes every push high; once a push is high, a failing test bound to a hard contract blocks instead of only warning, and the review needs the full top-tier lineup. A mistyped pattern (for example a misspelled folder) produces no message, so check the paths yourself after writing them.
- **When dispatching reviewers**: reviewers do not see the tier reason, so when the list is what raised the tier, the orchestrating AI must copy the reason sentence into each reviewer's assignment.
- `lumos pitfalls --diff <range> --json` gains a `risk_paths` field: the state of reading the list, which version was read, the files that matched (at most 50 listed, plus a total), and whether the list itself changed.

Security guardrails (read-only; passing evidence does not mean the product is secure; how to register a guardrail is in the [security guardrail handbook](../skills/lumos-project-notes/commands/10-資安護欄.md), Chinese):

```bash
lumos security list [--all] [--questions]   # which security guardrails the project registered, how far evidence checks got, which entry points have none (runs no tests)
lumos security evidence                     # check each tool result: does it qualify, does it match the current version (the push-time evidence check uses the same logic)
lumos security approvals verify             # verify the exception-approval chain the user signs with an SSH key
```

### Commands that run the project's own code

**`guard kill` runs the project's own tests and settings; use it only for projects you trust.** So do the commands below. They run in your own environment, and Lumos does not shield them:

- **Run tests**: `guard kill`, `guard kill-add` (with `--try`), `bound-tests`, `spec-gate`, `choice-kill`, `choice-ai` (with `--run`), `situation-rule`, `loop fix-check`, `test-quality capture`, `code-loop check`, `dotnet-checks`.
- **Run builds or linters**: `lint-new`, `lint-check` (with `--smoke`), `rule-check`, `pitfalls` (when given a range), `evidence-pack`, `loop capture-counts`, `ef-guard`, `dotnet-sarif`, `xcodebuild-sarif`, `xcodebuild-test`, `vuln-scan`.
- **Make git call the project's hooks**: those above that open an isolated worktree, plus `decision-amend` (it fetches from the remotes first).
- **On push**: the installed hooks run the checks above, so pushing from a project counts too.

**Running all tests in one go has conditions**: the test command must be a single `dotnet`, `gradle` or `gradlew` command (a path and leading environment variables are fine) with nothing chained to it. Anything else runs one test at a time, which is slower, and says so. A test whose name contains special characters runs on its own. **Known limitation**: there is a gap when the test command contains another shell. The details are kept private and it is being tracked. The gap was there before AI swaps.

The other commands are not meant to run project code, so when they call git they turn off the entries in the project's git settings that are known to run programs. **Not all of them are covered yet**; the end of `lumos doctor` says what is still missing. If someone hands you a whole folder, do not run Lumos inside it yet.

### Fill in a partial clone first

A project cloned with `git clone --filter=…` (a partial clone) gets old file contents from the remote only when they are needed. Lumos will not fetch them for you, because the remote settings can be commands someone else wrote. When something is missing it prints `沒查成:[缺物件]` ("could not check: missing objects"), does not return success, and does not record the result.

**First make sure you trust the project and recognize the remote URL**, then fill it in once yourself (git 2.36 or newer; replace `origin` with your remote's name):

```bash
git remote get-url origin
git fetch --refetch --no-filter origin
```

With git older than 2.36, or if the same message still appears afterwards (the remote does not have that version either), make a fresh full clone (without `--filter`).

With git older than 2.22, Lumos still never contacts the remote, but it **cannot tell that something is missing** and prints nothing; use a full clone there.

---

## Project switches

These live in the project's `.lumos/config.json`. This table collects the switches in one place and is the reference for defaults and values; some switches also have usage notes in the matching skill manual chapters. Commit any change: most checks read the version in the commit being pushed, but `lint_new` and `stack_questions` read the working-tree copy (an uncommitted change applies locally while CI keeps the committed value; when the pushed range itself relaxes `lint_new.gate`, this push is judged by the value before the change), and the commit-time `note_lint` also reads the working tree. Unset switches use the defaults below; a broken file or an unrecognised value gets a one-line notice and mostly falls back to the default, except that an unrecognised `note_lint.gate` uses on.

| Switch | Controls | Values | When unset |
| --- | --- | --- | --- |
| `drift_check.gate` | pre-push outdated-statement and drift check (`drift check`) | block / warn / off | block |
| `drift_check.old_sentence` | the part that catches names or paths that vanished but are still mentioned | block / warn / off | follows `drift_check.gate` |
| `drift_check.retire` | the part that catches a RULE whose retire condition has come true | block / warn / off | follows `drift_check.gate` |
| `note_reread.gate` | the note reread (only the local pre-push blocks; CI only warns) | block / warn / off | block |
| `note_shape.gate` | note wording: new code line references, current-state descriptions without a source | block / warn / off | block |
| `note_shape.test_refs` | tests bound in touched notes must point to real tests | block / warn / off | warn |
| `note_shape.slots` | required slots on summary-line prefixes (checked only after the project enables `--slots` in its pre-commit hook, see [07 install and maintenance](../skills/lumos-project-notes/commands/07-安裝維運.md); also governed by `note_shape.gate`) | block / warn / off | block (once enabled) |
| `node_home.gate` | every code file needs a note that owns it (file ownership) | on / warn / off | on |
| `lint_new.gate` | new linter warnings (file commands in `.lumos/lint.json`, plus whole-project commands in `.lumos/lint-project.json` — e.g. a C# build, run once on a full checkout of each of the two versions; raise `lint_new.budget_sec` if it runs out of time), including test-tampering candidates (`tq/` rules; with off the comparison still runs in the background and records candidates or its own errors; new tests that only check a value is present, `tq/presence-only`, are a reminder only and never block) | block / warn / off | block |
| `stack_questions.gate` | answering stack performance questions before a push | all / high-only / off | all |
| `note_shape.negation` | commit-time reminder to turn new negated status sentences into revisit conditions (also governed by `note_shape.gate`; off there turns it off too) | warn / off | warn |
| `note_shape.tag_hints` | commit-time reminder about summary-line prefixes (also governed by `note_shape.gate`) | warn / off | warn |
| `note_shape.lesson_hints` | commit-time reminder that new PITFALL / RULE lines state when the lesson applies and when it does not; lessons about editing tests or skipping must name "the test caught a real bug" (also governed by `note_shape.gate`) | warn / off | warn |
| `note_shape.close_summary` | reminder when a note's status changes to a closed value but its summary is unchanged (also governed by `note_shape.gate`) | warn / off | warn |
| `note_shape.wording` | commit-time reminder about new sentences: a line binding several tests, count sentences, etc. (also governed by `note_shape.gate`) | warn / off | warn |
| `note_audit.gate` | note content audit (`note-audit check`; blocks only when the pre-push hook calls that command, which this toolkit's own hook does not) | block / warn / off | block |
| `note_lint.gate` | new note-field rules (the per-note quick check at commit) | on / warn / off | warn |
| `choice_ai.gate` | asks an uninvolved AI for alternative code and runs the tests against it (`choice-ai`; advisory only, never blocks a push) | on / off | on |
| `choice_ai.csharp` | within the above, whether C# alternatives are actually run against the tests (run in the background; a push never waits for it; still collected when off; an unreadable value falls back to the default, and the tool says so) | on / off | on |
| `vuln_scan.gate` | known vulnerabilities in packages (`vuln-scan`): C# project files, and Gradle lockfiles in Android projects (needs `osv-scanner`). Projects started with `lumos init --stack csharp` from empty, or with `lumos init --new --stack kotlin`, get block; updating the tool never turns it on for existing projects. When you turn it on yourself, also add the step in `configs/new-project/ci/vuln.yml` to your CI file, plus two steps from `kotlin.yml` for Android: "裝釘版本的 osv-scanner" (installs osv-scanner) and "核對鎖定檔" (fails when a lockfile is out of date) (`$FROM` is set by the "決定從哪一版比起" step in `head.yml` in the same folder; a hand-written CI file needs that step too). Time limit: `vuln_scan.budget_sec`, 120 seconds by default | block / warn / off | off |
| `dotnet_checks.gate` | C# guard tests and the deliberately wrong lines (`dotnet-checks`). Each web project needs its own test project holding a copy of `ApiGuardTests.cs` (template in `configs/new-project/csharp/starter/tests/App.Tests/`). Turn it on the same way as the row above; its CI step is in `configs/new-project/ci/csharp-starter.yml`. A push that only changes documentation skips it locally (exit code 4, recorded as not run) when the last full run passed, only documentation changed since, the tools are the same and CI runs this step; run it by hand to check anyway. Time limit: `dotnet_checks.budget_sec`, 300 seconds by default | block / warn / off | off |
| `source_sets` | States outright whether a folder holds test code or production code, overriding what the tool infers from folder names (test-only modules, product flavors whose name ends in Test, and similar misreads). Unlike the rule above, this key is **read from the mainline version** (the fork point between the branch and mainline), not from the pushed commit or the working tree, so it takes effect only after it is merged to mainline; cloud checks need full history, otherwise the fork point cannot be found and the key is treated as absent. Folders declared as test get no stack questions or situation questions, need no owning note, and are skipped by choice points; risk patterns are still scanned and the risk tier does not change. `dir` is case-sensitive, a segment with leading or trailing whitespace is invalid (the skip-dirs setting has no such rule), and a folder that does not exist produces no message. Writing the same folder twice, a `dir` with wildcard characters or a leading `/`, or a `main` entry pointing at a folder under `src` whose name starts with `test` or `androidTest` also makes the key invalid. When several entries match, the most specific one (most segments) wins, unlike target architecture where the first match wins. `main` only corrects what the name rule got wrong: paths containing literal `src/test` style segments and files the test map treats as tests stay tests; `main` on a parent folder turns every source set below it whose name ends in Test into production code. Device acceptance does not read this key (use its own `exclude`). If any entry is invalid the whole key is ignored for that run and one reminder line is printed | list, at most 50 entries, each exactly `{"dir": "<folder from project root>", "kind": "main" or "test", "why": "<reason, at least 10 real characters, at most 500 characters>"}` | absent (infer from names) |

Code changes without note updates, broken links, a high-risk change without a review record, test or hook files changed without re-approval (`lumos anchor`), and a missing Python 3.14 have no switch.

---

## Install and uninstall: one for one

```bash
lumos bootstrap   # install everything     ↔  lumos teardown   # remove everything
lumos install     # machine layer only     ↔  lumos uninstall
lumos init        # project layer only     ↔  lumos deinit [--keep-graph] [--dry-run]
lumos update      # refresh the toolkit inside this project
lumos update --dry-run   # preview which rule files and toolkit files would change (no pull, no writes)
```

**Which layer to remove:** the whole machine at once is `teardown`; just this repo is `deinit`; just the global command is `uninstall`.

**Your notes always survive.** `teardown` never touches note files; `deinit` confirms interactively by default and takes `--dry-run` for a rehearsal.

**Updating**: the manual the AI reads is symlinked, and the global command goes through a small launcher that checks the main program in the Lumos directory every time — `git pull` there and both are live immediately. The toolkit inside a given project updates with `lumos update` there; your note data is never touched.
