"""
download_font.py
Helper script to download Noto Sans TC font for PDF Chinese rendering.
Run this once before starting the app: python download_font.py
"""

import os
import urllib.request
from pathlib import Path

ASSETS_DIR = Path(__file__).parent / "assets"
ASSETS_DIR.mkdir(exist_ok=True)

FONT_DEST = ASSETS_DIR / "NotoSansTC-Regular.ttf"

# Multiple mirror URLs to try
FONT_URLS = [
    # GitHub Releases - NotoSansCJK OTF subset TC
    "https://github.com/googlefonts/noto-cjk/releases/download/Sans2.004R/14_NotoSansCJKtc-Regular.otf",
    # jsDelivr CDN (GitHub raw mirror, very reliable)
    "https://cdn.jsdelivr.net/gh/googlefonts/noto-cjk@main/Sans/OTF/TraditionalChinese/NotoSansCJKtc-Regular.otf",
    # Another CDN
    "https://fonts.gstatic.com/ea/notosanstc/v1/NotoSansTC-Regular.otf",
]


def try_download():
    if FONT_DEST.exists():
        print(f"[✓] Font already exists at {FONT_DEST} ({FONT_DEST.stat().st_size // 1024} KB)")
        return True

    print(f"[◈] Downloading Noto Sans TC font to {FONT_DEST}...")
    for url in FONT_URLS:
        try:
            print(f"  Trying: {url[:80]}...")
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=30) as response:
                data = response.read()
            FONT_DEST.write_bytes(data)
            print(f"[✓] Downloaded successfully ({len(data) // 1024} KB)")
            return True
        except Exception as e:
            print(f"  [✗] Failed: {e}")

    print("\n[!] Could not download font. The app will use Windows system fonts as fallback.")
    print("[!] For best results, manually copy a CJK TTF/OTF font to:")
    print(f"    {FONT_DEST}")
    return False


if __name__ == "__main__":
    try_download()
