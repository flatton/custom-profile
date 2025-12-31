#!/usr/bin/env python3
import argparse
import hashlib
import html
import os
import re
import sys
import urllib.parse
import urllib.request
from html.parser import HTMLParser


class OgParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.og_image = None
        self.og_title = None
        self.title = None
        self._in_title = False

    def handle_starttag(self, tag, attrs):
        attrs_dict = dict(attrs)
        if tag == "meta":
            if attrs_dict.get("property") == "og:image" and not self.og_image:
                self.og_image = attrs_dict.get("content")
            if attrs_dict.get("property") == "og:title" and not self.og_title:
                self.og_title = attrs_dict.get("content")
        if tag == "title":
            self._in_title = True

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._in_title and not self.title:
            self.title = data.strip()


def read_urls(path):
    with open(path, "r", encoding="utf-8") as handle:
        for line in handle:
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            yield stripped


def fetch_html(url):
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (custom-profile blog card generator)"},
    )
    with urllib.request.urlopen(req, timeout=30) as response:
        charset = response.headers.get_content_charset() or "utf-8"
        return response.read().decode(charset, errors="replace")


def fetch_bytes(url):
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (custom-profile blog card generator)"},
    )
    with urllib.request.urlopen(req, timeout=30) as response:
        return response.read(), response.headers.get_content_type()


def sanitize_filename(value):
    value = re.sub(r"[^a-zA-Z0-9_-]+", "-", value).strip("-")
    return value or "card"


def build_card(url, image_url, title, images_dir, base_raw_url):
    slug_source = urllib.parse.urlparse(url).path or url
    slug_hash = hashlib.sha256(url.encode("utf-8")).hexdigest()[:8]
    slug = sanitize_filename(slug_source.split("/")[-1])
    filename = f"{slug}-{slug_hash}"

    if image_url:
        image_url = urllib.parse.urljoin(url, image_url)
        image_bytes, content_type = fetch_bytes(image_url)
        extension = ".jpg"
        if content_type == "image/png":
            extension = ".png"
        elif content_type == "image/webp":
            extension = ".webp"
        elif content_type == "image/svg+xml":
            extension = ".svg"
        image_filename = filename + extension
        image_path = os.path.join(images_dir, image_filename)
        with open(image_path, "wb") as handle:
            handle.write(image_bytes)
        image_raw_url = f"{base_raw_url}/{image_filename}"
    else:
        image_raw_url = ""

    safe_title = html.escape(title or url)
    if image_raw_url:
        return f"[![{safe_title}]({image_raw_url})]({url})"
    return f"[{safe_title}]({url})"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--images-dir", required=True)
    parser.add_argument("--raw-base", required=True)
    parser.add_argument("--columns", type=int, default=2)
    args = parser.parse_args()

    os.makedirs(args.images_dir, exist_ok=True)

    cards = []
    for url in read_urls(args.input):
        html_text = fetch_html(url)
        parser_instance = OgParser()
        parser_instance.feed(html_text)
        title = parser_instance.og_title or parser_instance.title or url
        image_url = parser_instance.og_image
        cards.append(
            build_card(url, image_url, title, args.images_dir, args.raw_base)
        )

    rows = []
    columns = max(1, args.columns)
    for i in range(0, len(cards), columns):
        row_cards = cards[i : i + columns]
        row = " | ".join(row_cards)
        if len(row_cards) < columns:
            row += " |" * (columns - len(row_cards))
        rows.append(row)

    header = " | ".join([" "] * columns)
    separator = " | ".join(["---"] * columns)
    output_lines = [header, separator] + rows

    with open(args.output, "w", encoding="utf-8") as handle:
        handle.write("\n".join(output_lines))
        handle.write("\n")


if __name__ == "__main__":
    sys.exit(main())
