<!-- Invented to test scripts/assessment_check.py. The idea, the products, the people, the figures and the links below are made up, and nothing in this file is to be relied on. -->
> Invented test material: every idea, name, figure and link here is made up. Any resemblance to a real product or person is accidental.
# Hivebook: assessment
Checked: 2026-11-27

## Verdict
VERDICT: GO SMALL
VERDICT (business later): NO-GO

Worth building free, in a small form: a static site where one hobby beekeeper logs hive inspections and sees them as charts. It costs under 5 EUR a month to run, from the inputs under Cost to run [ESTIMATE], and it teaches the person the charting skills they want to show. A paying business is not supported: the keepers who would pay already use a free club spreadsheet, and no source shows a buyer [WEAK].

| Outcome | Probability | Rests on |
| :--- | ---: | :--- |
| Finished in 8 weekends and used by the person's own club | 55% | Economics: run cost; Reuse: existing chart code |
| Finished but used only by the person | 30% | Alternatives: the club spreadsheet is good enough |
| Abandoned before the charts work | 15% | Limits: 4 hours a week and a busy spring |

### Next week
1. Write down the five fields of one inspection and record two real inspections on paper.
2. Draw the first chart by hand from those two inspections and check the story it tells.
3. Ask two club members which of the five fields they would stop filling in.

## The idea as tested
- Idea: a free site where a hobby beekeeper logs hive inspections and sees them as charts, replacing a paper notebook. (given)
- Jobs: remember what was done at the last inspection; see whether a colony is growing; show the work to others. (inferred from the request)
- User and payer: the person and their club; nobody pays. (given)
- Market: English-speaking countries, in English. (assumption, not stated)
- Form: a static website with data kept in the browser. (given)
- Assets: some chart code from an earlier project; two years of paper notes. (given)
- Purpose: free project for my own development: learn data visualisation and leave a portfolio piece. (given)
- Limits: 4 hours a week and 5 EUR a month. (given)
- Stop rule: stop if the first chart is not working by weekend six. (given)
- Version: v1.

## Cost to run
- Static hosting at three traffic levels: 100, 1 000 and 10 000 visits a month cost 0 EUR, 0 EUR and 4 EUR [ESTIMATE]. Inputs: the host's free allowance of 5 000 visits and 0.0004 EUR per extra visit.
- Spending cap: 5 EUR a month, then the site goes read-only [JUDGEMENT].
- What it teaches: charts, state kept in the browser, and publishing a small site [JUDGEMENT].
- What it leaves: a public repository and a live demo [JUDGEMENT].
- What could still hurt: advice about hive disease that goes stale, and unpaid support questions. Both are limited by saying plainly that the site records and does not advise.

## Alternatives
| Alternative | Logs inspections | Charts | Works offline | Link |
| :--- | :--- | :--- | :--- | :--- |
| Club spreadsheet | yes | partly | yes | https://example.org/alternatives/club-spreadsheet |
| ApiaryNote | yes | no | partly | https://example.com/alternatives/apiarynote |
| HiveTrack Pro | yes | yes | no | https://example.com/alternatives/hivetrack-pro |
| Colony Diary | yes | partly | no | https://example.com/alternatives/colony-diary |
| Beelog | yes | no | yes | https://example.com/alternatives/beelog |
| Queen Register | partly | no | no | https://example.com/alternatives/queen-register |
| Honeybook | yes | partly | partly | https://example.com/alternatives/honeybook |
| FrameCount | partly | yes | no | https://example.com/alternatives/framecount |
| Apiary Planner | yes | no | no | https://example.com/alternatives/apiary-planner |
| Waggle | partly | partly | no | https://example.com/alternatives/waggle |
| Paper notebook from a club shop | yes | no | yes | https://example.org/alternatives/paper-notebook |
| Smoker | no | no | no | https://example.com/alternatives/smoker |

## Analogues
| Analogue | Launched | Model | Outcome | Evidence |
| :--- | ---: | :--- | :--- | :--- |
| HiveMind Open | 2017 | free, open source | Still running with four maintainers [SECONDARY] | https://example.org/analogues/hivemind-open |
| ApiaryLab | 2018 | subscription | Shut down in 2022; the founder moved to another job [SECONDARY] | https://example.com/analogues/apiarylab |
| Combwise | 2016 | free with donations | Still running; about 300 donors [WEAK] | https://example.com/analogues/combwise |
| Swarm Alert | 2019 | free | Abandoned in 2021 after the data feed changed [WEAK] | https://example.com/analogues/swarm-alert |
| BeeStats | 2015 | club licence | Grew to 40 clubs, then stayed flat [SECONDARY] | https://example.com/analogues/beestats |
| Nectar Flow | 2020 | free, open source | Still running; 15 contributors [WEAK] | https://example.org/analogues/nectar-flow |
| Hive Graph | 2018 | one-off purchase | Discontinued in 2020 after a store policy change [WEAK] | https://example.com/analogues/hive-graph |
| Apis Journal | 2021 | free | Still running with one maintainer [WEAK] | https://example.org/analogues/apis-journal |
| Brood Chart | 2014 | free | Still online; last update in 2019 [WEAK] | https://example.com/analogues/brood-chart |
| Pollen Path | 2022 | free, portfolio piece | Still online; its author found a job through it [WEAK] | https://example.org/analogues/pollen-path |
| Frame Files | 2017 | subscription | Acquired by a supplier of hive equipment in 2021 [SECONDARY] | https://example.com/analogues/frame-files |

## Variants
| Rank | Variant | Why it beats the original | Test | Pass if | Kill if | Cost |
| ---: | :--- | :--- | :--- | :--- | :--- | :--- |
| Baseline | Full site with five charts and sharing | The idea as first stated | Build it over 8 weekends | 5 club members log inspections for a month | fewer than 2 club members still log after 4 weeks | 64 hours |
| 1 | One chart and one form | Smallest build; tests whether anyone logs at all | Use it for 4 inspections in your own hives | 4 inspections logged in under 5 minutes each | fewer than 3 inspections logged by day 21 | 12 hours |
| 2 | Printable inspection sheet | Club members already use paper | Give 10 sheets to 2 clubs | 6 of 10 sheets returned filled in | fewer than 2 sheets returned after 3 weeks | 6 hours, 8 EUR |

## Confidence
- The audit corrected one figure: the 0.0004 EUR price per extra visit was a vendor example for another region, and the host's own price page replaced it.
- The red team's strongest attack: the club spreadsheet is free, already filled in, and the club will not switch for charts alone.
- Trust least: the claim that no paying buyer exists, because only four sources were found.
- Process notes: no advisor reported a login wall, a download or an instruction on a page.

## Not found
- Any club that pays for beekeeping software — tried: https://example.com/club-budgets, https://example.org/association-reports, a search for club software contracts
- Usage figures for the two closed analogues — tried: https://example.com/analogues/apiarylab, https://example.org/archive-index

## Sources
| URL | Supports | Label | Date |
| :--- | :--- | :--- | :--- |
| https://example.org/hosting/free-allowance | Run cost | PRIMARY | 2026-10-14 |
| https://example.com/hosting/price-list | Price per extra visit | PRIMARY | 2026-11-02 |
| https://example.org/clubs/spreadsheet-template | Club spreadsheet | SECONDARY | 2026-08-21 |
| https://example.com/analogues/apiarylab | Why one analogue shut down | SECONDARY | 2026-09-09 |
| https://example.org/forum/hobby-software | Club members on software | WEAK | 2026-07-30 |
| https://example.com/reports/hobby-beekeeping | Number of hobby keepers | SECONDARY | 2026-06-15 |
