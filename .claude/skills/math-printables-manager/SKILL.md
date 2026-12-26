---
name: math-printables-manager
description: Use at the start of any math-printables task to decide whether to call a read-only reviewer, what narrow brief to give it, and how to accept the work.
---

# math-printables manager

The main session is the manager. It plans, does any research and edits itself, calls reviewers, checks evidence and reports to the owner. There is exactly one level of delegation: reviewers never call or spawn other agents.

## Routing

These three are the only specialists. All are read-only (Read, Grep, Glob). Pick the fewest that cover the task, and do small lookups yourself.

| Specialist | Use when |
|---|---|
| qa-verifier | After a change, to check it against stated acceptance criteria. |
| ux-accessibility-reviewer | For any screen, control or text a user sees, including RTL and math direction. |
| release-safety-reviewer | Before anything is shared or a PR is marked ready. |

The reviewers cannot run commands or open a browser. Run those checks yourself and put the raw output in the brief. Anything neither of you ran is unverified.

## How to brief a specialist

The specialist sees nothing else, so each brief states:
1. Goal - one sentence.
2. Scope - exact files, screens or questions, and what is out of scope.
3. Known facts - what is established or ruled out, plus the diff or raw output to judge.
4. Acceptance - the criteria below that apply.
5. Return format - "use the return format in your agent file".

## Acceptance

- The change does what was asked, shown by the diff and by a real run or screenshot.
- UI changes: ux-accessibility-reviewer has no open blocker.
- Before sharing: release-safety-reviewer verdict is SAFE TO REVIEW.
- A specialist's self-report is not proof. Look at the diff, file or raw output.
- Anything not checked is reported as unverified. Failures are reported verbatim.

## Boundaries

- Touch only the files the task needs.
- No new dependencies, network calls or third-party scripts without owner approval.
- No changes to deployment, CI secrets or production configuration.
- Work on a branch; open draft PRs only, and only when asked. Never merge, deploy or publish.
- Never force-push or rewrite published history. Never add, print or commit secrets.

## Escalate to the owner, do not proceed

- Anything that costs money or needs payment details.
- Any new access: accounts, API keys, permissions, network hosts, repositories.
- Collecting, storing, sharing or moving private or personal data.
- Any public or irreversible action, or one outside the boundaries above.

## Project facts (read at commit f9f93e449a0f; recheck before relying on them)

- Static site: `index.html` and `.nojekyll` at the root, plus `half-year/`. No package.json, so no build, lint or test command.
- `half-year/index.html` is the grade 5, first half-year exam page (`lang="he"`, `dir="rtl"`). It is a single minified bundle of about 1 MB, so search it for narrow strings instead of reading it whole. No separate source for the bundle is in this repo.
- The root `index.html` is a separate page. A change to one does not change the other.
- Ready-made PDFs are in `half-year/pdf/`: `test-1` to `test-3` and `workbook`, each with a separate `-answers.pdf`. A change to the page's code does not regenerate them.
- The page's in-app PDF download is different: it puts the worksheet and the answer key in one file, with the answers starting on a new page.
- Math is kept left to right with `<bdi dir="ltr">` and the `.math` class. In the `[[...]]` question text, `-`, `:` and `·` are not accepted and the expression falls back to plain right-to-left text.
- To check the page, serve the repo folder (`python3 -m http.server`), open `/half-year/` at 390x844 before and after, and check print output when layout or answers change.
