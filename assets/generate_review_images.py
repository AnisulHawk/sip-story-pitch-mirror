#!/usr/bin/env python3
"""
Generates the 2 placeholder images for the Creative Asset Review section
(Key visual - TBD route, Slush cup + cone packaging) using OpenAI's image
API, then overlays the real Sip Story logo on each.

Usage:
    export OPENAI_API_KEY="sk-..."
    python3 generate_review_images.py

Reads the key only from the environment - never hardcode it in this file.
"""
import base64
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

ASSETS_DIR = Path(__file__).parent
LOGO_PATH = ASSETS_DIR / "ig-logo.jpg"

PROMPTS = [
    {
        "name": "review-key-visual.png",
        "size": "1024x1536",
        "prompt": (
            "Professional product photography, a plain clear plastic iced "
            "drink cup with a dome lid and straw, condensation beads on the "
            "cup, sitting on a rustic wooden table outdoors in warm golden "
            "hour daylight, blurred green foliage bokeh background, shallow "
            "depth of field, vivid but natural colors. No text, no logos, "
            "no labels, no brand marks of any kind, no hands, no people, "
            "no faces."
        ),
    },
    {
        "name": "review-packaging.png",
        "size": "1536x1024",
        "prompt": (
            "Professional studio product photography, flat-lay style: a "
            "plain blank clear plastic cup with a dome lid filled with a "
            "green slushy drink, next to a plain blank yellow paper cone "
            "filled with fried snacks, both on a bright cobalt-blue "
            "background with hard graphic shadows, overhead angled "
            "composition, vivid color-block studio lighting. No text, no "
            "logos, no labels, no brand marks of any kind, no hands, no "
            "people, no faces."
        ),
    },
]


def call_openai(api_key: str, prompt: str, size: str) -> bytes:
    req = urllib.request.Request(
        "https://api.openai.com/v1/images/generations",
        data=json.dumps(
            {
                "model": "gpt-image-2",
                "prompt": prompt,
                "size": size,
                "n": 1,
            }
        ).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        print(f"OpenAI API error {e.code}: {body}", file=sys.stderr)
        raise

    result = payload["data"][0]
    if "b64_json" in result:
        return base64.b64decode(result["b64_json"])
    with urllib.request.urlopen(result["url"], timeout=120) as resp:
        return resp.read()


def overlay_logo(image_path: Path, logo_path: Path) -> None:
    from PIL import Image

    base = Image.open(image_path).convert("RGBA")
    logo = Image.open(logo_path).convert("RGBA")
    target = int(min(base.size) * 0.16)
    logo = logo.resize((target, target))
    margin = int(target * 0.35)
    pos = (base.width - logo.width - margin, base.height - logo.height - margin)
    base.alpha_composite(logo, pos)
    base.convert("RGB").save(image_path)


def main() -> None:
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        print("Set OPENAI_API_KEY in your environment first.", file=sys.stderr)
        sys.exit(1)

    for item in PROMPTS:
        print(f"Generating {item['name']}...")
        image_bytes = call_openai(api_key, item["prompt"], item["size"])
        out_path = ASSETS_DIR / item["name"]
        out_path.write_bytes(image_bytes)
        overlay_logo(out_path, LOGO_PATH)
        print(f"  saved {out_path}")

    print("Done. Both images are in site/assets/.")


if __name__ == "__main__":
    main()
