#!/usr/bin/env python3
import argparse
import re
import urllib.request


def fetch_readme(url):
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (custom-profile url extractor)"},
    )
    with urllib.request.urlopen(req, timeout=30) as response:
        charset = response.headers.get_content_charset() or "utf-8"
        return response.read().decode(charset, errors="replace")


def extract_section(markdown, start_marker, end_marker):
    pattern = re.compile(
        rf"{re.escape(start_marker)}(.*?){re.escape(end_marker)}",
        re.DOTALL,
    )
    match = pattern.search(markdown)
    if not match:
        raise ValueError("Section markers not found in README.")
    return match.group(1)


def extract_urls(section):
    links = re.findall(r"\((https?://[^)\s]+)\)", section)
    urls = []
    seen = set()
    for link in links:
        if link not in seen:
            urls.append(link)
            seen.add(link)
    return urls


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--readme", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--start", default="<!-- BLOG-LINKS:START -->")
    parser.add_argument("--end", default="<!-- BLOG-LINKS:END -->")
    args = parser.parse_args()

    markdown = fetch_readme(args.readme)
    section = extract_section(markdown, args.start, args.end)
    urls = extract_urls(section)

    with open(args.output, "w", encoding="utf-8") as handle:
        for url in urls:
            handle.write(url + "\n")


if __name__ == "__main__":
    main()
