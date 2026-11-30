<!-- Invented to test scripts/assessment_check.py. The idea, the products, the people, the figures and the links below are made up, and nothing in this file is to be relied on. -->
> Invented test material: every idea, name, figure and link here is made up. Any resemblance to a real product or person is accidental.
# Tidewrench: assessment
Checked: 2026-11-28

## Verdict
VERDICT: GO SMALL

Build only the reminder messages for owners in one harbour club, and nothing else. The fact that decides it is that none of the twelve alternatives reminds an owner by engine hours, which is how the outboard manual sets the service interval [PRIMARY]. The demand figure rests on one club survey and is the weakest link [WEAK].

| Outcome | Probability | Rests on |
| :--- | ---: | :--- |
| Reaches 200 active owners in one club within 12 weeks | 35% | Demand and frequency: the club survey; Alternatives: no reminder by hours |
| Stays small, under 60 owners after 12 weeks | 45% | Analogues: three of twelve failed, and only two grew past 10 000 users; Economics: price ceiling |
| Blocked: owners will not enter engine hours | 20% | Demand and frequency: 4 of 11 interviewed said they never log hours |

### Next week
1. Message the secretaries of three harbour clubs and record how many reply by Friday.
2. Write the reminder text for one engine type, send it to five owners you know, and count how many say they would act on it.
3. Open each of the twelve alternatives again and count how many remind by date only.

## The idea as tested
- Idea: a web service that sends owners of leisure boats under 8 m a message when the engine, trailer or safety gear is due for service. (given)
- Jobs: remember the engine service before the season starts; know which flares expire this year; hand the service history to a buyer. (inferred from the request)
- User and payer: the owner uses it and pays. (assumption)
- Market: Finland and Sweden, in English and Swedish. (assumption, not stated)
- Form: a website with email reminders. (given)
- Assets: one year of service notes on the person's own boat; no audience. (given)
- Purpose: a small side income. (given)
- Limits: 5 hours a week and 200 EUR. (given)
- Stop rule: stop if nobody outside the family signs up within a month. (given)
- Version: v1.

## Demand and frequency
- Registered leisure boats under 8 m in the two countries: 640 000 in 2025 [SECONDARY], from a register summary at https://example.org/boat-register-2025.
- Share of owners who belong to a harbour club: 18% [WEAK]. The federation page does not say how many clubs it counted.
- Audience a solo founder could reach in a year: 640 000 × 18% × 1% = 1 152 owners [ESTIMATE]. Inputs: register count, club share, and a reach of 1% that is only an assumption.
- The outboard manual sets service every 100 running hours or once a year, whichever comes first [PRIMARY], so an owner who logs hours is served better by an hours reminder than by a date.
- A survey of 11 members of one club found 7 who keep an engine hours log and 4 who never do [WEAK]. The club secretary said "most members only remember the engine at the start of May".

## Economics
- Price tested: 9 EUR a year per boat [JUDGEMENT].
- Income from the first club: 200 owners × 9 EUR = 1 800 EUR a year [ESTIMATE].
- Hosting and email cost 15 EUR a month [PRIMARY], so 180 EUR a year; the margin is 1 800 - 180 = 1 620 EUR a year [ESTIMATE].

## Alternatives
Scored yes, partly or no from what each page shows.

| Alternative | Reminds by hours | Gear expiry | Service history | Link |
| :--- | :--- | :--- | :--- | :--- |
| HullLog | no | no | partly | https://example.com/alternatives/hulllog |
| BoatBook Lite | no | partly | yes | https://example.com/alternatives/boatbook-lite |
| Marina Minder | no | no | no | https://example.com/alternatives/marina-minder |
| SeaServ Checklist | no | yes | partly | https://example.com/alternatives/seaserv-checklist |
| Anchor and Oil | partly | no | yes | https://example.com/alternatives/anchor-and-oil |
| PortCard | no | no | partly | https://example.com/alternatives/portcard |
| WakeKeep | no | partly | no | https://example.com/alternatives/wakekeep |
| Outboard Diary | partly | no | yes | https://example.com/alternatives/outboard-diary |
| Skipper Notes | no | no | yes | https://example.com/alternatives/skipper-notes |
| Flare Date | no | yes | no | https://example.com/alternatives/flare-date |
| Club Ledger | no | no | no | https://example.com/alternatives/club-ledger |
| Paper logbook from a chandler | no | no | yes | https://example.org/alternatives/paper-logbook |

## Analogues
| Analogue | Launched | Model | Outcome | Evidence |
| :--- | ---: | :--- | :--- | :--- |
| Garagebook | 2015 | subscription | Still running; paid tiers since 2018 [SECONDARY] | https://example.com/analogues/garagebook |
| Wrenchly | 2016 | free with ads | Still running; 40 000 monthly users [WEAK] | https://example.com/analogues/wrenchly |
| Oilcan | 2014 | one-off purchase | Shut down in 2021 after fewer than 1 000 buyers [SECONDARY] | https://example.com/analogues/oilcan |
| Pitstop Pal | 2018 | subscription | Acquired by a marine retailer in 2022 [SECONDARY] | https://example.com/analogues/pitstop-pal |
| Torque Tutor | 2017 | free, sells parts | Grew to 12 000 paying owners [WEAK] | https://example.com/analogues/torque-tutor |
| Rigwatch | 2019 | club licence | Closed in 2023 when two big clubs left [SECONDARY] | https://example.com/analogues/rigwatch |
| Keelcare | 2020 | subscription | Pivoted to charter listings in 2022; reminders dropped [WEAK] | https://example.com/analogues/keelcare |
| Dockhand | 2016 | free | Still running with volunteers [SECONDARY] | https://example.org/analogues/dockhand |
| Bilge Bell | 2021 | one-off purchase | Still on sale; no usage figures published [WEAK] | https://example.com/analogues/bilge-bell |
| ServiceSail | 2013 | club licence | Grew to 90 clubs, then stayed flat [SECONDARY] | https://example.com/analogues/servicesail |
| Gearlog | 2019 | subscription | Still running; 3 000 owners [WEAK] | https://example.com/analogues/gearlog |
| Mooring Memo | 2022 | free | Still running; one maintainer [WEAK] | https://example.org/analogues/mooring-memo |

## Variants
| Rank | Variant | Why it beats the original | Test | Pass if | Kill if | Cost |
| ---: | :--- | :--- | :--- | :--- | :--- | :--- |
| Baseline | Full app with reminders, parts shop and history | The idea as first stated | Build it and offer it to 3 clubs | 100 paying owners within 6 months | fewer than 20 paying owners after 6 months | 400 hours |
| 1 | Email reminders for one harbour club | Smallest build; tests the engine-hours assumption alone | Send reminders to one club for 4 weeks | 20 signups from 200 members | fewer than 5 signups by day 28 | 12 hours, 0 EUR |
| 2 | Gear-expiry list sold to clubs | Clubs already collect safety checks | Offer a pilot to 10 clubs | 2 clubs agree to a 50 EUR pilot | 0 clubs agree after 10 contacts | 8 hours, 0 EUR |

## Confidence
- The audit corrected one figure: the 25% club share was one region's figure, and the national 18% replaced it, which lowers the reach estimate.
- The red team's strongest attack: owners who do not log hours will not start for a reminder, and 4 of 11 said so.
- Trust least: the survey of 11 members, which is one club and one season.
- Process notes: no advisor reported a login wall, a download or an instruction on a page.

## Not found
- Share of owners who log engine hours across both countries — tried: https://example.org/survey-index, https://example.com/club-federation, a search for national boating surveys
- What owners accept to pay for reminders — tried: https://example.com/pricing-study, https://example.org/consumer-panel

## Sources
| URL | Supports | Label | Date |
| :--- | :--- | :--- | :--- |
| https://example.org/boat-register-2025 | Boat counts | SECONDARY | 2026-03-10 |
| https://example.com/club-federation/members | Club share | WEAK | 2026-04-02 |
| https://example.com/outboard-manual | Service interval | PRIMARY | 2026-05-19 |
| https://example.com/survey/club-members | Survey of 11 members | WEAK | 2026-09-30 |
| https://example.com/provider/pricing | Hosting cost | PRIMARY | 2026-11-20 |
| https://example.org/market/marine-apps | Overview of alternatives | SECONDARY | undated |
