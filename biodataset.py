import os
import re
import pandas as pd

INPUT_DIR = "Michigan Manual Text"
OUTPUT_DIR = "csv-bios"

# Each non-blank line is one legislator's entry: "NAME: <bio text>".
# The bio text's structure varies across decades:
#   1965-1988, 1995-2000 (most): "##th Representative District: <counties>. PARTY, of CITY; born ..."
#   1989-1994, 1997-1998:        "##th Representative District. Office: ... Committees: ... Biography: PARTY, of CITY; ..."
#   2001-2024:                   "PARTY-##th Representative District. Committee(s): ... Biography: PARTY, of CITY; ..."
#   2025-2026:                   "##th Representative District, PARTY. Phone: ... Email: ... <free-form bio>"
# The patterns below are tried in order of specificity; a keyword search is the
# last resort for free-form phrasing ("Republican of Middleville", "Democrat; 4th term", etc.)
# that doesn't follow the "PARTY, of CITY" template.
ENTRY_RE = re.compile(r'^(?P<name>.+?):\s*(?P<bio>.+)$')

PARTY_WORD = r'[A-Za-z][A-Za-z\-]*(?:\s[A-Za-z][A-Za-z\-]*)?'
STRICT_PARTY_PATTERNS = [
    # "...Representative District: <counties clause>. PARTY, of CITY;"
    re.compile(r'Representative District:.*?\.\s*(?P<party>' + PARTY_WORD + r'),\s*of\s'),
    # "...Representative District: PARTY, of CITY;" (no counties clause)
    re.compile(r'Representative District:\s*(?P<party>' + PARTY_WORD + r'),\s*of\s'),
    # "...Biography: PARTY, of CITY;"
    re.compile(r'Biography:\s*(?P<party>' + PARTY_WORD + r'),\s*of\s'),
]
STRUCTURAL_PARTY_PATTERNS = [
    # "PARTY-##th Representative District" or single-letter "D-##th"/"R-##th"
    re.compile(r'^(?P<party>' + PARTY_WORD + r')[–‒-]\d+\w{0,2}\s+Representative District'),
    # "...Representative District, PARTY." (2025-2026 format)
    re.compile(r'Representative District,\s*(?P<party>' + PARTY_WORD + r')\.'),
    # "PARTY, ##th Representative District." (reversed order)
    re.compile(r'^(?P<party>' + PARTY_WORD + r'),\s*\d+\w{0,2}\s+Representative District'),
]
PARTY_KEYWORD_RE = re.compile(r'\b(Republican|Democrat|Independent)\b')


def find_party(bio):
    for pattern in STRICT_PARTY_PATTERNS:
        match = pattern.search(bio)
        if match:
            return match.group("party").strip()

    bio_idx = bio.find("Biography:")
    if bio_idx != -1:
        match = PARTY_KEYWORD_RE.search(bio[bio_idx + len("Biography:"):])
        if match:
            return match.group(1)

    for pattern in STRUCTURAL_PARTY_PATTERNS:
        match = pattern.search(bio)
        if match:
            return match.group("party").strip()

    match = PARTY_KEYWORD_RE.search(bio)
    if match:
        return match.group(1)

    return None


def parse_file(path):
    with open(path, encoding="utf-8") as f:
        lines = [line.strip() for line in f if line.strip()]

    records = []
    failures = []
    no_party = []
    for line in lines:
        entry_match = ENTRY_RE.match(line)
        if not entry_match:
            failures.append(line)
            continue

        name = entry_match.group("name").strip()
        bio = entry_match.group("bio").strip()

        party = find_party(bio)
        if party is None:
            no_party.append(name)

        records.append({"name": name, "party": party or "", "bio": bio})

    return records, failures, no_party


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    txt_files = sorted(f for f in os.listdir(INPUT_DIR) if f.endswith(".txt"))
    if not txt_files:
        print(f"No .txt files found in {INPUT_DIR}")
        return

    for filename in txt_files:
        in_path = os.path.join(INPUT_DIR, filename)
        records, failures, no_party = parse_file(in_path)

        if failures:
            print(f"{filename}: {len(failures)} line(s) failed to parse entirely:")
            for line in failures:
                print(f"  - {line[:100]}")

        if no_party:
            print(f"{filename}: {len(no_party)} record(s) with no party found (kept, party left blank):")
            for name in no_party:
                print(f"  - {name}")

        if not records:
            print(f"{filename}: no records parsed, skipping csv output")
            continue

        df = pd.DataFrame(records, columns=["name", "party", "bio"])
        out_name = os.path.splitext(filename)[0] + ".csv"
        out_path = os.path.join(OUTPUT_DIR, out_name)
        df.to_csv(out_path, index=False)
        print(f"{filename}: wrote {len(df)} records -> {out_path}")


if __name__ == "__main__":
    main()
