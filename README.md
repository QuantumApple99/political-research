# Michigan House biographies, 1965–2026

A dataset of biographical sketches of Michigan State Representatives, taken from the Michigan Manual (the state's official handbook, published every two years), plus an LLM pipeline that codes each biography into structured fields such as occupation category, education level and prior political jobs. It was built for a political science research project on the backgrounds of state legislators.

The current dataset, [`dataset-builder/primary-dataset.csv`](dataset-builder/primary-dataset.csv), has 1,756 entries covering the 600 Democrats who served in the House across all 31 sessions from 1965–66 to 2025–26. Each row is one representative in one session, with columns `name`, `party`, `bio` and `year`. Republicans (1,619 entries) are parsed by the same pipeline but aren't in this file.

## Pipeline

1. `scraping_script.py` reads the Michigan Manual index pages on legislature.mi.gov, collects the link to each representative's biography page (`state_representatives.csv`, 2,089 links), and downloads the pages as PDFs into `rep-bios/<session>/`.
2. `aggregator.py` merges each session's PDFs into a single file per session.
3. Each session's House biographies are transcribed into `Michigan Manual Text/mmXXXX.txt`, one representative per line in the form `NAME: biography`. The older volumes are scanned images, so this step involved OCR cleanup and an LLM-assisted transcription, followed by a check that every district from 1 to 110 is present.
4. `biodataset.py` parses each text file into a CSV of name, party and biography. The layout of the biographies changed several times over 60 years (four distinct formats), so party is found by trying a series of patterns in order and falling back to a keyword search.
5. `aggregated-dataset.py` combines the per-session CSVs, adds the session years, and keeps the Democratic entries to produce `dataset-builder/primary-dataset.csv`.
6. `dataset-builder/` codes each biography with GPT-5 through LangChain (see below) and writes `final-dataset.csv`. It saves a checkpoint after every row, so an interrupted run resumes where it stopped.

## Coded fields

| Field | Values | How it's produced |
|---|---|---|
| `carnes_category` | worker, business owner, professional, lawyer, politics-facilitating career, farmer | LLM classification into Carnes's occupation categories |
| `union_status` | member, official, none stated | LLM classification |
| `education_level` | none stated through doctorate (8 levels) | LLM classification of the highest completed degree |
| `prior_political_employment`, `prior_staffer_flag`, `prior_staffer_duration` | quoted text; yes / no / not stated; duration as written | One structured-output call validated against a Pydantic schema |
| `elite_credential_flag` | yes, no, unknown | The LLM lists the institutions named in the biography; a lookup table (`elite_credential.py`) maps them to canonical names and checks them against a fixed list of top universities and law schools |
| `lobbying_role` | yes, no, not stated | LLM classification |

Every prompt tells the model to use only the biography text and not to infer from occupation, era or outside knowledge. Each one also has an explicit "not stated" answer, so a missing fact is recorded as missing rather than as "no". The elite-credential flag follows the same rule: if none of a person's institutions match the lookup table, the flag is `unknown`, not `no`.

## Running it

```bash
pip install -r requirements.txt
python scraping_script.py        # download biography PDFs
python aggregator.py             # merge them per session
python biodataset.py             # Michigan Manual Text/*.txt -> csv-bios/*.csv
python aggregated-dataset.py     # csv-bios/*.csv -> primary-dataset.csv

cd dataset-builder               # reads primary-dataset.csv from this folder
echo "OPENAI_API_KEY=..." > .env
uv run dataset-builder           # writes final-dataset.csv
```

## Status and limitations

- The coding step has only been run on a few test rows so far. The full run over all 1,756 entries, and a check of the LLM labels against hand-coded examples, are still to do.
- The elite-institution list is provisional: the range of ranking editions it's based on hasn't been fixed yet.
- Each row is a representative-session, not a person. Someone who served five terms appears five times, usually with a biography that grows over time.
- One biography is missing at the source: the 1997–98 page for Barbara J. Dobb is an error page, with no HTML or PDF version on the legislature's site.
- Party labels are taken as printed. Two entries labelled "Democratic" rather than "Democrat" are not yet included in `primary-dataset.csv`.

## Data source

Biographies are from the [Michigan Manual](https://www.legislature.mi.gov/), published by the Michigan Legislative Service Bureau.
