---
license: other
task_categories:
  - tabular-classification
  - text-classification
language:
  - en
tags:
  - jobs
  - indeed
  - job-postings
  - salaries
  - company-data
  - labor-market
  - recruiting
pretty_name: Indeed Jobs + Company Firmographics (Sample 2026)
---

# Indeed Jobs + Company Firmographics — Sample (2026)

A sample of **1,000 Indeed job postings** across diverse roles and major US
cities, each enriched with **parsed salary ranges, full job descriptions, location,
and joined company firmographics** (536 unique employers: rating, size,
revenue, CEO, founded, website, socials).

This is a **sample**. To pull fresh, larger, or filtered data (60+ countries, native
salary-range filter, free company profiles), run the source actor:
**[Indeed Jobs Scraper on Apify](https://apify.com/factden/indeed-jobs-scraper?fpr=factden)**.

## Files
| File | Rows | Format |
|---|---|---|
| `jobs.csv` / `jobs.jsonl` | 1,000 | one row per job posting |
| `companies.csv` / `companies.jsonl` | 536 | one row per unique employer |

Join on **`companyKey`** (jobs → companies) to attach firmographics to any job.

## Jobs schema (key columns)
`jobKey`, `title`, `company`, `companyKey`, `companyRating`, `companyReviewCount`,
`location`, `city`, `state`, `countryCode`, `latitude`, `longitude`, `salary`,
`salaryMin`, `salaryMax`, `salaryPeriod`, `currency`, `jobType`, `occupations`,
`remote`, `datePosted`, `benefits`, `description`, `easyApply`, `url`.
List columns (`jobType`, `benefits`, `occupations`) are `|`-joined in CSV, real arrays in JSONL.

## Companies schema
`companyKey`, `company`, `rating`, `reviewCount`, `companyDescription`, `industry`,
`employees`, `revenue`, `ceo`, `founded`, `website`, `companyPageUrl`, `facebook`,
`twitter`, `instagram`.

## How this sample was built
Collected with the [Indeed Jobs Scraper](https://apify.com/factden/indeed-jobs-scraper?fpr=factden) on Apify, deduped by `jobKey` /
`companyKey`, across:

| Role | City | Jobs |
|---|---|---|
| data scientist | New York, NY | 250 |
| software engineer | San Francisco, CA | 250 |
| registered nurse | Chicago, IL | 250 |
| product manager | Austin, TX | 250 |

## License & responsible use
Derived from **publicly available** Indeed listings, provided as a sample for research
and evaluation. Respect Indeed's Terms of Service and applicable law. The data contains
**personal data** (e.g. executive names) — under GDPR/CCPA you are the data controller
and need a lawful basis; don't use it to target or profile individuals. See Apify's
[is web scraping legal?](https://blog.apify.com/is-web-scraping-legal/).
