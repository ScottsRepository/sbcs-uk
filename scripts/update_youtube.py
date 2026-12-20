import datetime
import html
import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT_DIR = Path(__file__).resolve().parent.parent
OUTPUT_FILE = ROOT_DIR / "data" / "latest-video.json"
CHANNEL_ID = "UCspkZteLYXsuK5F8_2ZS76A"
FEED_URL = f"https://www.youtube.com/feeds/videos.xml?channel_id={CHANNEL_ID}"
LONDON_TZ = ZoneInfo("Europe/London")

FALLBACK_DATA = {
    "channel_id": CHANNEL_ID,
    "timezone": "Europe/London",
    "updated_at": "2026-12-19",
    "latest_video": {
        "video_id": "TLQXHLrf86U",
        "title": "Small Business Cyber Myths: The Series Small Businesses Actually Need",
        "date": "2026-12-17",
        "watch_url": "https://youtu.be/TLQXHLrf86U",
        "thumbnail_url": "https://i.ytimg.com/vi/TLQXHLrf86U/hqdefault.jpg",
        "kind": "long_form",
    },
    "latest_short": {
        "video_id": "Q0QZf0hpk7Q",
        "title": "Relax this weekend. Keep the basics on.",
        "date": "2026-12-19",
        "watch_url": "https://youtube.com/shorts/Q0QZf0hpk7Q",
        "thumbnail_url": "https://i.ytimg.com/vi/Q0QZf0hpk7Q/hqdefault.jpg",
        "kind": "short",
    },
}


def clean_text(raw: str) -> str:
    if not raw:
        return ""
    text = html.unescape(raw)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def local_name(tag: str) -> str:
    return tag.split("}", 1)[-1].lower() if "}" in tag else tag.lower()


def to_london_date(iso_str: str) -> str:
    value = clean_text(iso_str)
    if not value:
        return datetime.datetime.now(LONDON_TZ).date().isoformat()
    try:
        normalized = value.replace("Z", "+00:00")
        dt = datetime.datetime.fromisoformat(normalized)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=datetime.timezone.utc)
        return dt.astimezone(LONDON_TZ).date().isoformat()
    except Exception:
        match = re.match(r"^(\d{4}-\d{2}-\d{2})", value)
        return match.group(1) if match else datetime.datetime.now(LONDON_TZ).date().isoformat()


def fetch_feed(url: str) -> bytes | None:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "SmallBusinessCyberSolutionsBot/1.0 (+https://sbcs.uk/)",
            "Accept": "application/atom+xml, application/xml, text/xml, */*",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            if resp.status != 200:
                return None
            return resp.read()
    except Exception as exc:
        print(f"YouTube feed fetch skipped: {exc}")
        return None


def is_short_entry(title: str, link_href: str) -> bool:
    href_lower = link_href.lower()
    title_lower = title.lower()
    return "/shorts/" in href_lower or "#shorts" in title_lower or " shorts " in f" {title_lower} "


def parse_entries(xml_bytes: bytes) -> list[dict]:
    root = ET.fromstring(xml_bytes)
    entries: list[dict] = []

    for elem in root.iter():
        if local_name(elem.tag) != "entry":
            continue

        video_id = ""
        title = ""
        published = ""
        link_href = ""
        thumbnail_url = ""

        for child in elem:
            tag = local_name(child.tag)
            if tag == "videoid" and child.text:
                video_id = clean_text(child.text)
            elif tag == "title" and child.text:
                title = clean_text(child.text)
            elif tag == "published" and child.text:
                published = clean_text(child.text)
            elif tag == "link":
                href = clean_text(child.attrib.get("href") or "")
                if href:
                    link_href = href
            elif tag == "group":
                for sub in child:
                    if local_name(sub.tag) == "thumbnail":
                        url = clean_text(sub.attrib.get("url") or "")
                        if url:
                            thumbnail_url = url

        if not video_id and link_href:
            m = re.search(r"(?:v=|/shorts/)([A-Za-z0-9_-]{6,})", link_href)
            if m:
                video_id = m.group(1)

        if not video_id or not title:
            continue

        kind = "short" if is_short_entry(title, link_href) else "long_form"
        watch_url = (
            f"https://youtube.com/shorts/{video_id}"
            if kind == "short"
            else f"https://youtu.be/{video_id}"
        )
        if not thumbnail_url:
            thumbnail_url = f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg"

        entries.append(
            {
                "video_id": video_id,
                "title": title,
                "date": to_london_date(published),
                "watch_url": watch_url,
                "thumbnail_url": thumbnail_url,
                "kind": kind,
                "_published": published,
            }
        )

    entries.sort(key=lambda item: item.get("_published", ""), reverse=True)
    return entries


def load_existing(path: Path) -> dict:
    if not path.exists():
        return FALLBACK_DATA
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return data
    except Exception as exc:
        print(f"Existing latest-video.json read warning: {exc}")
    return FALLBACK_DATA


def main() -> None:
    existing = load_existing(OUTPUT_FILE)
    xml_bytes = fetch_feed(FEED_URL)

    latest_video = existing.get("latest_video") or FALLBACK_DATA["latest_video"]
    latest_short = existing.get("latest_short") or FALLBACK_DATA["latest_short"]

    if xml_bytes:
        try:
            entries = parse_entries(xml_bytes)
            long_forms = [e for e in entries if e["kind"] == "long_form"]
            shorts = [e for e in entries if e["kind"] == "short"]

            if long_forms:
                top_long = dict(long_forms[0])
                top_long.pop("_published", None)
                latest_video = top_long

            if shorts:
                top_short = dict(shorts[0])
                top_short.pop("_published", None)
                latest_short = top_short
        except ET.ParseError as exc:
            print(f"YouTube XML parse error: {exc}")

    today_london = datetime.datetime.now(LONDON_TZ).date().isoformat()
    result = {
        "channel_id": CHANNEL_ID,
        "timezone": "Europe/London",
        "updated_at": today_london,
        "latest_video": {
            "video_id": latest_video.get("video_id", ""),
            "title": latest_video.get("title", ""),
            "date": latest_video.get("date", ""),
            "watch_url": latest_video.get("watch_url", ""),
            "thumbnail_url": latest_video.get("thumbnail_url", ""),
            "kind": "long_form",
        },
        "latest_short": {
            "video_id": latest_short.get("video_id", ""),
            "title": latest_short.get("title", ""),
            "date": latest_short.get("date", ""),
            "watch_url": latest_short.get("watch_url", ""),
            "thumbnail_url": latest_short.get("thumbnail_url", ""),
            "kind": "short",
        },
    }

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    new_content = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
    old_content = OUTPUT_FILE.read_text(encoding="utf-8") if OUTPUT_FILE.exists() else ""

    if new_content != old_content:
        OUTPUT_FILE.write_text(new_content, encoding="utf-8")
        print(f"Updated {OUTPUT_FILE}.")
    else:
        print("No changes to data/latest-video.json.")


if __name__ == "__main__":
    main()
