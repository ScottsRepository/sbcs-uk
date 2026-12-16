import datetime
import email.utils
import html
import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
UPDATES_FILE = ROOT_DIR / "updates" / "updates.json"
MAX_ITEMS = 12
SEED_MAX_AGE_DAYS = 45

FEEDS = [
    {
        "url": "https://www.ncsc.gov.uk/api/1/services/v1/all-rss-feed.xml",
        "source": "NCSC",
    },
    {
        "url": "https://www.gov.uk/search/news-and-communications.atom?keywords=cyber+security",
        "source": "GOV.UK",
    },
    {
        "url": "https://feeds.feedburner.com/TheHackersNews",
        "source": "The Hacker News",
    },
]

EMAIL_CONTEXT_TERMS = [
    "phishing",
    "invoice",
    "payment",
    "microsoft 365",
    "account",
]

OTHER_KEYWORDS = [
    "small business",
    "sme",
    "phishing",
    "ransomware",
    "password",
    "mfa",
    "microsoft 365",
    "invoice",
    "backup",
    "cyber essentials",
    "ncsc",
]


def clean_text(raw: str) -> str:
    if not raw:
        return ""
    text = html.unescape(raw)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def normalize_date(raw_date: str) -> str:
    value = clean_text(raw_date)
    if not value:
        return datetime.date.today().isoformat()
    iso_match = re.match(r"^(\d{4}-\d{2}-\d{2})", value)
    if iso_match:
        return iso_match.group(1)
    try:
        dt = email.utils.parsedate_to_datetime(value)
        return dt.date().isoformat()
    except Exception:
        return datetime.date.today().isoformat()


def matches_keywords(title: str, description: str) -> bool:
    haystack = f"{title} {description}".lower()
    if any(kw in haystack for kw in OTHER_KEYWORDS):
        return True
    if "email" in haystack and any(ctx in haystack for ctx in EMAIL_CONTEXT_TERMS):
        return True
    return False


def local_name(tag: str) -> str:
    return tag.split("}", 1)[-1].lower() if "}" in tag else tag.lower()


def extract_link_from_element(elem: ET.Element) -> str:
    for child in elem:
        tag = local_name(child.tag)
        if tag == "link":
            href = (child.attrib.get("href") or "").strip()
            rel = (child.attrib.get("rel") or "alternate").strip().lower()
            if href and rel in ("alternate", ""):
                return href
            if child.text and child.text.strip():
                return child.text.strip()
    for child in elem:
        if local_name(child.tag) == "guid" and child.text:
            candidate = child.text.strip()
            if candidate.startswith("http://") or candidate.startswith("https://"):
                return candidate
    return ""


def parse_feed(xml_bytes: bytes, source_name: str) -> list[dict]:
    items: list[dict] = []
    root = ET.fromstring(xml_bytes)

    entries = []
    for elem in root.iter():
        if local_name(elem.tag) in ("item", "entry"):
            entries.append(elem)

    for entry in entries:
        title = ""
        description = ""
        raw_date = ""

        for child in entry:
            tag = local_name(child.tag)
            text_val = "".join(child.itertext())
            if tag == "title" and not title:
                title = clean_text(text_val)
            elif tag in ("description", "summary", "content") and not description:
                description = clean_text(text_val)
            elif tag in ("pubdate", "updated", "published", "date") and not raw_date:
                raw_date = clean_text(text_val)

        link = clean_text(extract_link_from_element(entry))
        if not title or not link:
            continue

        if not (link.startswith("https://") or link.startswith("http://")):
            continue

        if matches_keywords(title, description):
            items.append(
                {
                    "title": title,
                    "source": source_name,
                    "date": normalize_date(raw_date),
                    "link": link,
                }
            )

    return items


def fetch_feed(url: str) -> bytes | None:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "SmallBusinessCyberSolutionsBot/1.0 (+https://sbcs.uk/)",
            "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml, */*",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.read()
    except Exception as exc:
        print(f"Feed fetch skipped ({url}): {exc}")
        return None


def load_existing_items(path: Path) -> list[dict]:
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, list):
            return data
        if isinstance(data, dict) and isinstance(data.get("items"), list):
            return data["items"]
    except Exception as exc:
        print(f"Existing updates.json read warning: {exc}")
    return []


def is_older_than_days(date_str: str, max_days: int, today: datetime.date) -> bool:
    try:
        item_date = datetime.date.fromisoformat(date_str[:10])
        return (today - item_date).days > max_days
    except Exception:
        return False


def main() -> None:
    existing = load_existing_items(UPDATES_FILE)
    fetched: list[dict] = []

    for feed in FEEDS:
        xml_bytes = fetch_feed(feed["url"])
        if xml_bytes:
            try:
                fetched.extend(parse_feed(xml_bytes, feed["source"]))
            except ET.ParseError as exc:
                print(f"Feed XML parse error ({feed['url']}): {exc}")

    today = datetime.date.today()
    has_fetched_items = len(fetched) > 0

    filtered_existing: list[dict] = []
    for entry in existing:
        if not isinstance(entry, dict):
            continue
        item_date = normalize_date(str(entry.get("date", "")))
        if has_fetched_items and is_older_than_days(item_date, SEED_MAX_AGE_DAYS, today):
            continue
        filtered_existing.append(entry)

    combined = fetched + filtered_existing
    deduped: list[dict] = []
    seen_links: set[str] = set()

    for entry in combined:
        if not isinstance(entry, dict):
            continue
        title = clean_text(str(entry.get("title", "")))
        source = clean_text(str(entry.get("source", "")))
        date = normalize_date(str(entry.get("date", "")))
        link = clean_text(str(entry.get("link", "")))

        if not title or not link or link in seen_links:
            continue
        if not (link.startswith("https://") or link.startswith("http://")):
            continue

        seen_links.add(link)
        deduped.append(
            {
                "title": title,
                "source": source,
                "date": date,
                "link": link,
            }
        )

    deduped.sort(key=lambda item: item.get("date", ""), reverse=True)
    capped = deduped[:MAX_ITEMS]

    UPDATES_FILE.parent.mkdir(parents=True, exist_ok=True)
    new_content = json.dumps(capped, indent=2, ensure_ascii=False) + "\n"
    old_content = UPDATES_FILE.read_text(encoding="utf-8") if UPDATES_FILE.exists() else ""

    if new_content != old_content:
        UPDATES_FILE.write_text(new_content, encoding="utf-8")
        print(f"Updated {UPDATES_FILE} with {len(capped)} items.")
    else:
        print("No changes to updates/updates.json.")


if __name__ == "__main__":
    main()
