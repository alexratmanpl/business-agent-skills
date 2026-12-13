# Business & Career Skills

Nine Agent Skills for business, career, engineering and media work: work out which direction to take, research a
company, judge whether you fit a role, prepare for the interview, get the money right, and plan how
to learn what a goal demands — plus one that runs a software project through a team of
budget-capped agent sessions, and two that turn real photos into frames and short films and check
that they stayed real. Honest rather than encouraging — they are written to tell someone a
stretch is a stretch.

Each skill is a `SKILL.md` with frontmatter plus the files it needs, following the
[Agent Skills open standard](https://agentskills.io).

## The skills

| Skill | Does | Bundles |
| :--- | :--- | :--- |
| [`career-direction`](skills/careers/career-direction/) | Where to point a career when no particular job is on the table: what someone is actually selling, which role families buy it, and what that is worth in three to five years. Produces a single-file visual report. | `scripts/report_check.py`, `assets/direction-report.html` |
| [`company-research`](skills/business/company-research/) | What a company really does, how healthy it is, who it competes with, what staff say. Produces a plain-language dossier. | — |
| [`role-fit`](skills/careers/role-fit/) | Compares a background against a specific job: a verdict, a rough probability, the gaps, and the unusual strength other applicants lack. | — |
| [`pay-check`](skills/careers/pay-check/) | Local market rate for role, level and contract type; employment-versus-contracting conversion; how to reopen a number already given. | `scripts/rate_calc.py`, `rates-example.json` |
| [`interview-prep`](skills/careers/interview-prep/) | Preparation at any stage, a one-to-two page brief to read beforehand, and a page for notes during the call. Calls `company-research`, `role-fit` and `pay-check` by name when they are installed, and works alone when they are not. | `scripts/plain_check.py`, `interview-record.html` |
| [`learning-path`](skills/learning/learning-path/) | A learning path to a defined goal in any field, built from dated research that every milestone cites. Tests the goal first, sets the hours against the evidence, and returns no path rather than a guessed one. | `scripts/path_check.py` |
| [`real-photo-frames`](skills/media/real-photo-frames/) | Still images of a real place that can be trusted: finds photos, checks each for place, authenticity and licence, improves them with an image model (crop, relight, clean-up, extend, new view) and measures every result against its photo. | `scripts/check_frame.py`, `references/` |
| [`image-first-video`](skills/media/image-first-video/) | A short film of a real place from checked frames: plans the shots, animates them with an image-to-video model, fails a clip whose buildings changed, in which nothing moves or across which something foreign passes, and finishes in an edit with music. Orders its frames from `real-photo-frames` and works with plain crops when that is not installed. | `scripts/check_clip.py` (with `motion_profile.py` and `clip_pictures.py`), `scripts/assemble.py`, `scripts/beat_grid.py`, `references/` |
| [`orchestrate`](skills/engineering/orchestrate/) | Runs a project unattended on a Claude subscription: a lead session spawns short cloud worker sessions (research, plan, build, review), merges their branches, answers their questions and respawns a successor when one runs out of budget. Fixed file formats for brief, board, log and handover. | `scripts/orch-ceiling.sh`, `references/`, `assets/` |

Invoke one by name, or describe the task and let the agent choose.

`career-direction`, `pay-check`, `interview-prep`, `learning-path` and `orchestrate` carry a
`compatibility` line in their frontmatter: their bundled scripts need code execution (and
`orchestrate` needs Claude Code cloud sessions), and each says what to do instead where there is none.
`real-photo-frames` and `image-first-video` carry one too: they need an image or video model the session
can run, and their checks need code execution with numpy and pillow, plus ffmpeg for clips.

## Install

Copy a skill's directory — `SKILL.md` and everything beside it — into wherever the agent reads
skills from. Packaged `.skill` archives for all nine are attached to the `latest` release, which
CI rebuilds from `master` on every push.

## Layout

```
skills/
├── business/
│   └── company-research/
├── careers/
│   ├── career-direction/
│   ├── role-fit/
│   ├── pay-check/
│   └── interview-prep/
├── learning/
│   └── learning-path/
├── engineering/
│   └── orchestrate/
└── media/
    ├── real-photo-frames/
    └── image-first-video/
```

Categories organise this repository only. Installing flattens them, so skill names must be unique
across all categories.

## Development

`python3 scripts/build_skills.py --check-only` validates every skill: frontmatter parses and has a
name and description, the name matches the directory that gets installed, every bundled file the
body points at exists, the body is not still a placeholder, and `SKILL.md` fits its word budget.
Drop `--check-only` to write `.skill` archives to `dist/`. CI runs it on every pull request.

`skills/careers/interview-prep/scripts/plain_check.py` reads a drafted brief — or the skill's own
prose — for long sentences, abbreviations used before being spelled out, machine phrasing and
excess length. It reports and exits zero; it is a checklist, not a gate.

`skills/careers/career-direction/scripts/report_check.py` reads a filled direction report and
fails on what makes one worthless or unsafe to forward; `--help` lists it. That one is a gate,
because most of those defects are invisible: a mistyped key draws an empty cell and says nothing,
so the report still looks finished. Its privacy check reads common shapes and can flag something
harmless, such as an order number that reads as a phone number; the message names the field, and
rewording it clears the flag. Its cases, and the page's, run with
`python3 -I skills/careers/career-direction/evals/test_report.py`. The ones that render the
page need Playwright and a Chromium, and are skipped without them.

`skills/learning/learning-path/scripts/path_check.py` reads a drafted learning plan and fails on
the defects `--help` lists. `--help` also says what the script cannot check. Its cases run with
`python3 -I skills/learning/learning-path/evals/test_path_check.py`.

`skills/media/image-first-video/scripts/check_clip.py` reads one generated clip and fails it when it
does not start on the frame it was pinned to, when a building that was boxed on that frame changes,
or when a shot planned as alive has nothing moving in it; `--help` lists the rules. What it cannot
decide it prints as a LOOK line and leaves to a person: it points at the moment something crosses the
picture, and cannot tell a pylon from an invented streak. `skills/media/real-photo-frames/scripts/check_frame.py`
does the same for a still made from a photo. Both are gates: exit status 0 passes, 1 fails, and 2
means the check did not run, so nothing was judged. Their cases build synthetic clips and
pictures and run with `python3 -I skills/media/image-first-video/evals/test_scripts.py` and
`python3 -I skills/media/real-photo-frames/evals/test_check_frame.py`; they need numpy and pillow, and
ffmpeg for the clips, and are skipped without them. The limits in both scripts were set on a handful
of real clips and frames, which each skill's `references/facts.md` lists.

Conventions are in [AGENTS.md](AGENTS.md); how to contribute is in
[CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT. See [LICENSE](LICENSE).
