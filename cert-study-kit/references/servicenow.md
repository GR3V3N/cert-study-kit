# Exam body profile: ServiceNow

Worked example of a profile. Read it for any ServiceNow exam, then verify what it says is still current. Logistics below were last checked in late 2025.

## Exam codes

`CSA` (Certified System Administrator), `CAD` (Certified Application Developer), and the Certified Implementation Specialist family: `CIS-ITSM`, `CIS-CSM`, `CIS-Discovery`, `CIS-SM` (Service Mapping), `CIS-HAM`, `CIS-SPM`, and others. Use the code as ServiceNow writes it.

## Sources, in order of trust

1. The exam's own page and exam specification (blueprint) on ServiceNow University, formerly Now Learning (learning.servicenow.com).
2. Product documentation: www.servicenow.com/docs. The same pages are published as Markdown at https://github.com/ServiceNow/ServiceNowDocs, one branch per release (`zurich`, `australia`, ...). When you can clone, take the branch of the exam's release (`git clone --depth 1 --single-branch -b <release> ...`) and search it locally: the site itself often cannot be read by tools. Each file's front matter has the `canonical_url` to cite (remove the backslashes).
3. servicenow.com, the developer site and release notes.
4. ServiceNow Community, for clarification only.

The header line of a ServiceNow guide states that it is built from the official blueprint, ServiceNow product documentation and the fundamentals course material.

## Logistics (verify before stating)

- Exams are booked through ServiceNow University and delivered by Pearson VUE, at a test centre or online through OnVUE.
- Vouchers were replaced by eligibility through the required course.
- There is a 90-day window after registration.
- Retake waits are 3 days, then 30 days, then 6 months.
- Verify prices before stating them.
- Exams are tied to a platform release. Name the release the blueprint refers to.

## What these exams tend to test

State models, roles, tables, system properties and orders of operation. Spend the documentation fetches there, on the highest-weighted domains. The exams prefer the course's out-of-the-box answer over real-world habits.

## Narration notes

- Spell with spaces: `C I`, `A C L`, `S N M P`, `W M I`, `M L`.
- Read fine as written: CMDB, ITSM, CSM, CSA, CAD, SLA, REST, MID, PDI.
- Underscored names are spoken: `mid underscore server`.

## Resources to list in the guide

The official course on ServiceNow University, the exam specification page, product documentation, release notes, the developer site, a personal developer instance for hands-on practice, and the Community.

## Question video

Look up the brand colours as for any exam (*Theme* in `video.md`), and set `"list_button": "New"`. Show record forms, list views with a breadcrumb filter, the navigator, flows in Workflow Studio, tables on a schema map and script fields, with record numbers and scoped names (`LOAN0001021`, `x_acme_loan_asset`). `video-example/` is made this way.
