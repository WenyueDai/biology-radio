
from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path
import xml.etree.ElementTree as ET


SHOW_TITLE = "Today's article about biology"
SHOW_DESC = "Daily auto-radio by Openclaw"
LANG = "zh-cn"

GITHUB_USER = "WenyueDai"
REPO_NAME = "biology-radio"
BASE_URL = f"https://WenyueDai.github.io/biology-radio"
FEED_PATH = Path("feed.xml")
EP_DIR = Path("episodes")

ITUNES_NS = "http://www.itunes.com/dtds/podcast-1.0.dtd"
ATOM_NS = "http://www.w3.org/2005/Atom"

ET.register_namespace("itunes", ITUNES_NS)
ET.register_namespace("atom", ATOM_NS)


def now_rfc2822() -> str:
    return format_datetime(datetime.now(timezone.utc))


def ensure_feed_exists() -> None:
    if FEED_PATH.exists():
        return

    rss = ET.Element("rss", {
        "version": "2.0"
    })
    ch = ET.SubElement(rss, "channel")
    ET.SubElement(ch, "title").text = SHOW_TITLE
    ET.SubElement(ch, "link").text = f"{BASE_URL}/"
    ET.SubElement(ch, "language").text = LANG
    ET.SubElement(ch, "description").text = SHOW_DESC
    ET.SubElement(ch, f"{{{ITUNES_NS}}}author").text = "Eva"
    ET.SubElement(ch, f"{{{ITUNES_NS}}}explicit").text = "false"
    owner = ET.SubElement(ch, f"{{{ITUNES_NS}}}owner")
    ET.SubElement(owner, f"{{{ITUNES_NS}}}name").text = "Eva"
    ET.SubElement(owner, f"{{{ITUNES_NS}}}email").text = "daiwenyueva@gmail.com" 

    ET.SubElement(ch, f"{{{ITUNES_NS}}}image", {"href": f"{BASE_URL}/cover.jpg"})
    ET.SubElement(ch, f"{{{ATOM_NS}}}link", {
        "href": f"{BASE_URL}/feed.xml",
        "rel": "self",
        "type": "application/rss+xml",
    })

    tree = ET.ElementTree(rss)
    tree.write(FEED_PATH, encoding="utf-8", xml_declaration=True)


def load_channel() -> ET.Element:
    tree = ET.parse(FEED_PATH)
    root = tree.getroot()
    ch = root.find("channel")
    if ch is None:
        raise RuntimeError("feed.xml missing <channel>")
    return ch


def existing_guids(channel: ET.Element) -> set[str]:
    out = set()
    for item in channel.findall("item"):
        g = item.findtext("guid")
        if g:
            out.add(g.strip())
    return out


def add_episode(mp3_path: Path, title: str, description: str) -> None:
    ensure_feed_exists()
    tree = ET.parse(FEED_PATH)
    root = tree.getroot()
    ch = root.find("channel")
    if ch is None:
        raise RuntimeError("feed.xml missing <channel>")

    guid_set = existing_guids(ch)

    rel = mp3_path.as_posix()
    url = f"{BASE_URL}/{rel}"
    guid = url

    if guid in guid_set:
        print("Episode already in feed:", guid)
        return

    item = ET.Element("item")
    ET.SubElement(item, "title").text = title
    ET.SubElement(item, "description").text = description
    ET.SubElement(item, "link").text = url
    ET.SubElement(item, "guid").text = guid
    ET.SubElement(item, "pubDate").text = now_rfc2822()
    ET.SubElement(item, "enclosure", {
        "url": url,
	"length": str(mp3_path.stat().st_size),
        "type": "audio/mpeg",
    })

    # 插到最前面：最新在上
    ch.insert(len([x for x in ch if x.tag != "item"]), item)

    tree.write(FEED_PATH, encoding="utf-8", xml_declaration=True)
    print("Added episode:", title)


def main():
    EP_DIR.mkdir(parents=True, exist_ok=True)

    mp3s = sorted(EP_DIR.glob("*.mp3"))
    if not mp3s:
        raise SystemExit("No mp3 found in episodes/")

    latest = mp3s[-1]
    # 你可以把标题和描述做得更聪明：从 txt 或 json 里读
    today = datetime.now().strftime("%Y-%m-%d")
    title = f"{SHOW_TITLE} {today}"
    description = "Biology related article"

    add_episode(latest, title, description)


if __name__ == "__main__":
    main()
