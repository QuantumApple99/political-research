import csv
import os
import re
import time
import truststore
truststore.inject_into_ssl()
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

BIOS_DIR = "rep-bios"

URL_TEMPLATE = "https://www.legislature.mi.gov/Legislature/MichiganManuals?sessionID={session_id}"

SESSION_IDS = range(3, 17)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}

OBJECT_NAME_YEAR_RE = re.compile(r"objectName=(\d{4})")


def fetch_michigan_manuals(session_id: int) -> requests.Response:
    response = requests.get(
        URL_TEMPLATE.format(session_id=session_id), headers=HEADERS, timeout=30
    )
    response.raise_for_status()
    return response


def slugify(name: str) -> str:
    name = re.sub(r"^Ch\.\s*[IVXLC]+\s*-\s*", "", name)
    name = re.sub(r"[^\w\s-]", "", name).strip()
    return re.sub(r"[\s-]+", "_", name)


def extract_year(href: str) -> str | None:
    match = OBJECT_NAME_YEAR_RE.search(href)
    if not match:
        return None
    start_year = int(match.group(1))
    return f"{start_year}-{start_year + 1}"


def parse_rows_table(soup: BeautifulSoup, base_url: str) -> list[tuple[str, str, str]]:
    """sessionID <= 2: one <table><tr><td>name</td><td><a>link</a></td></tr> per rep."""
    rows = []
    for td in soup.find_all("td"):
        if "State Representative" in td.get_text():
            row = td.parent
            link = row.find("a", href=True)
            if link:
                full_url = urljoin(base_url, link["href"])
                year = extract_year(link["href"])
                if year is None:
                    continue
                rows.append((td.get_text(strip=True), full_url, year))
    return rows


def parse_rows_flat(soup: BeautifulSoup, base_url: str) -> list[tuple[str, str, str]]:
    """sessionID >= 3: no <table> at all. Name is a bare text node immediately
    followed by its sibling <a> link inside a chapter <div>, e.g.
    'State Representative James G. Agee <a href="...">page 185</a><br/>'."""
    rows = []
    for text_node in soup.find_all(string=re.compile(r"State Representative")):
        name = text_node.strip()
        if not name:
            continue
        link = text_node.next_sibling
        if getattr(link, "name", None) != "a" or not link.get("href"):
            continue
        year = extract_year(link["href"])
        if year is None:
            continue
        rows.append((name, urljoin(base_url, link["href"]), year))
    return rows


def parse_rows(resp: requests.Response) -> list[tuple[str, str, str]]:
    soup = BeautifulSoup(resp.text, "html.parser")
    rows = parse_rows_table(soup, resp.url)
    if not rows:
        rows = parse_rows_flat(soup, resp.url)
    return rows


def download_bios(rows: list[tuple[str, str, str]]) -> None:
    seen = {}
    for name, url, year in rows:
        year_dir = os.path.join(BIOS_DIR, year)
        os.makedirs(year_dir, exist_ok=True)

        base = slugify(name)
        key = (year, base)
        seen[key] = seen.get(key, 0) + 1
        filename = base if seen[key] == 1 else f"{base}_{seen[key]}"
        path = os.path.join(year_dir, f"{filename}.pdf")

        if os.path.exists(path):
            continue

        for attempt in range(3):
            try:
                resp = requests.get(url, headers=HEADERS, timeout=30)
                resp.raise_for_status()
                break
            except requests.exceptions.RequestException as exc:
                if attempt == 2:
                    print(f"FAILED {name} ({year}) after 3 attempts: {exc}")
                    resp = None
                else:
                    time.sleep(2 * (attempt + 1))
        if resp is None:
            continue

        with open(path, "wb") as f:
            f.write(resp.content)
        print(f"Downloaded {name} ({year}) -> {path}")
        time.sleep(0.3)


if __name__ == "__main__":
    all_rows: list[tuple[str, str, str]] = []

    for session_id in SESSION_IDS:
        resp = fetch_michigan_manuals(session_id)
        print(f"sessionID={session_id} Status: {resp.status_code}")

        rows = parse_rows(resp)
        print(f"sessionID={session_id}: found {len(rows)} representative links")
        all_rows.extend(rows)

    CSV_PATH = "state_representatives.csv"
    existing_rows: list[tuple[str, str, str]] = []
    if os.path.exists(CSV_PATH):
        with open(CSV_PATH, newline="") as f:
            reader = csv.reader(f)
            next(reader, None)
            existing_rows = [tuple(row) for row in reader]

    seen_rows = set()
    combined_rows = []
    for row in existing_rows + all_rows:
        if row not in seen_rows:
            seen_rows.add(row)
            combined_rows.append(row)

    with open(CSV_PATH, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["name", "url", "year"])
        writer.writerows(combined_rows)

    print(
        f"Found {len(all_rows)} links this run; "
        f"saved {len(combined_rows)} total to {CSV_PATH}"
    )

    download_bios(all_rows)
