from pathlib import Path
import re
from urllib.parse import parse_qs, urlsplit

NEW_BASE_URL = "http://main.light-ott.net"
NEW_MAC = "00:1A:79:1D:12:35"

FORMAT_OPTIONS = [
    {
        "name": "format_1_live_m3u8",
        "enabled": True,
        "template": "{base_url}/live/stablesportstv/asrafulislam/{stream}.m3u8?mac={mac}",
    },
    {
        "name": "format_2_play_php",
        "enabled": False,
        "template": "{base_url}/play/live.php?mac={mac}&stream={stream}&extension=m3u8",
    },
]

ROOT_DIR = Path(".")
SKIP_DIRS = {".git", ".github", "__pycache__", "node_modules"}


def get_active_template(options: list[dict]) -> tuple[str, str]:
    for opt in options:
        if opt.get("enabled") is True and opt.get("template"):
            return opt["name"], opt["template"]
    raise ValueError("No format enabled in FORMAT_OPTIONS.")


def strip_bangla_from_url(text: str) -> str:
    # Remove any Bangla characters (\u0980-\u09FF) from the URL
    return re.sub(r"[\u0980-\u09FF]+", "", text)


def extract_stream_id(raw_url: str) -> str | None:
    parsed = urlsplit(raw_url.strip())
    query_params = parse_qs(parsed.query)

    if "stream" in query_params and query_params["stream"]:
        return query_params["stream"][0].strip()

    match_ext = re.search(r"/([^/?#]+)\.m3u8(?:$|[?#])", raw_url.strip(), re.IGNORECASE)
    if match_ext:
        return match_ext.group(1)

    match_tail = re.search(r"/(\d+)(?:$|[/?#])", raw_url.strip())
    if match_tail:
        return match_tail.group(1)

    return None


def update_stream_url(line: str, new_base_url: str, new_mac: str, template: str) -> str:
    raw_url = line.strip()
    if not (raw_url.startswith("http://") or raw_url.startswith("https://")):
        return line

    stream_id = extract_stream_id(raw_url)
    if not stream_id:
        return line

    clean_base_url = strip_bangla_from_url(new_base_url.strip().rstrip("/"))
    clean_mac = strip_bangla_from_url(new_mac.strip())
    clean_stream_id = strip_bangla_from_url(stream_id)

    formatted_url = template.format(
        base_url=clean_base_url,
        mac=clean_mac,
        stream=clean_stream_id,
    )
    formatted_url = strip_bangla_from_url(formatted_url)

    ending = "\r\n" if line.endswith("\r\n") else ("\n" if line.endswith("\n") else "")
    return f"{formatted_url}{ending}"


def main() -> None:
    active_name, active_template = get_active_template(FORMAT_OPTIONS)
    print(f"Active format: {active_name}")

    updated_files = 0

    for m3u8_path in ROOT_DIR.rglob("*.m3u8"):
        if any(part in SKIP_DIRS for part in m3u8_path.parts):
            continue

        original_text = m3u8_path.read_text(encoding="utf-8", errors="replace")
        lines = original_text.splitlines(keepends=True)
        new_lines = [
            update_stream_url(line, NEW_BASE_URL, NEW_MAC, active_template)
            for line in lines
        ]
        new_text = "".join(new_lines)

        if new_text != original_text:
            m3u8_path.write_text(new_text, encoding="utf-8")
            updated_files += 1
            print(f"Updated: {m3u8_path}")

    print(f"Done. Total files updated: {updated_files}")


if __name__ == "__main__":
    main()
