# /// script
# requires-python = ">=3.10"
# dependencies = ["httpx", "pillow", "beautifulsoup4"]
# ///
"""Fetch the highest-resolution favicon for every tool in tools.json into icons/.

Usage: uv run fetch_icons.py [--force]
"""

import asyncio
import hashlib
import io
import json
import re
import sys
from pathlib import Path
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup
from PIL import Image

ROOT = Path(__file__).parent
ICONS_DIR = ROOT / "icons"
TOOLS_JSON = ROOT / "tools.json"
MAX_RASTER = 64
MAX_SVG_BYTES = 120_000
CONCURRENCY = 40
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,image/avif,image/webp,image/png,image/svg+xml,*/*;q=0.8",
}


def slug_for(tool: dict) -> str:
    return re.sub(r"[^a-z0-9]+", "-", tool["cleanTitle"].lower()).strip("-")


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def is_usable_svg(data: bytes) -> bool:
    if not data or len(data) > MAX_SVG_BYTES:
        return False
    try:
        text = data.decode("utf-8", errors="ignore")
    except Exception:
        return False
    low = text.lower()
    if "<svg" not in low or "<script" in low or "onload=" in low:
        return False
    # Reject wide wordmark logos (aspect ratio > 2.0) when viewBox is declared
    m = re.search(r'viewBox\s*=\s*["\']\s*([-\d.]+)[,\s]+([-\d.]+)[,\s]+([\d.]+)[,\s]+([\d.]+)', text, re.I)
    if m:
        w, h = float(m.group(3)), float(m.group(4))
        if w <= 0 or h <= 0 or max(w, h) / min(w, h) > 2.0:
            return False
    return True


def decode_best_raster(data: bytes) -> tuple[Image.Image, int] | None:
    if not data or len(data) < 32:
        return None
    try:
        im = Image.open(io.BytesIO(data))
        best = im
        # Multi-resolution ICO: pick the largest square-ish frame
        if getattr(im, "format", "") == "ICO" and hasattr(im, "ico") and im.ico:
            sizes = sorted(im.ico.sizes(), key=lambda s: max(s[0], s[1]), reverse=True)
            for sz in sizes:
                if min(sz) > 0 and max(sz) / min(sz) <= 2.0:
                    best = im.ico.getimage(sz)
                    break
        best.load()
        w, h = best.size
        if w < 12 or h < 12 or max(w, h) / min(w, h) > 2.0:
            return None
        rgba = best.convert("RGBA")
        # Reject completely transparent or single-color blank icons
        alpha = rgba.getchannel("A")
        if alpha.getbbox() is None:
            return None
        return rgba, max(w, h)
    except Exception:
        return None


def save_raster(im: Image.Image, dest: Path) -> None:
    w, h = im.size
    side = min(max(w, h), MAX_RASTER)
    if w != h:
        canvas = Image.new("RGBA", (max(w, h), max(w, h)), (0, 0, 0, 0))
        canvas.paste(im, ((max(w, h) - w) // 2, (max(w, h) - h) // 2))
        im = canvas
    if im.size[0] > MAX_RASTER:
        im = im.resize((side, side), Image.Resampling.LANCZOS)
    im.save(dest, format="PNG", optimize=True)


def parse_size_hint(sizes_attr: str | None) -> int:
    if not sizes_attr:
        return 0
    if "any" in sizes_attr.lower():
        return 512
    nums = [int(n) for n in re.findall(r"(\d+)\s*[xX]\s*\d+", sizes_attr)]
    return max(nums) if nums else 0


def extract_icon_links(html: str, base_url: str) -> list[tuple[int, str, bool]]:
    soup = BeautifulSoup(html, "html.parser")
    out: list[tuple[int, str, bool]] = []
    seen: set[str] = set()
    for link in soup.find_all("link"):
        rels = [r.lower() for r in (link.get("rel") or [])]
        if not any(r in ("icon", "shortcut", "apple-touch-icon", "apple-touch-icon-precomposed") for r in rels):
            continue
        href = (link.get("href") or "").strip()
        if not href or href.startswith("data:"):
            # Support inline SVG data URIs
            if href.startswith("data:image/svg+xml"):
                out.append((600, href, True))
            continue
        url = urljoin(base_url, href)
        if url in seen:
            continue
        seen.add(url)
        typ = (link.get("type") or "").lower()
        is_svg = "svg" in typ or urlparse(url).path.lower().endswith(".svg")
        hint = parse_size_hint(link.get("sizes"))
        if is_svg:
            score = 500
        elif "apple-touch-icon" in rels or "apple-touch-icon-precomposed" in rels:
            score = max(hint, 180)
        else:
            score = hint or (32 if url.lower().endswith(".png") else 16)
        out.append((score, url, is_svg))
    out.sort(key=lambda x: x[0], reverse=True)
    return out


async def fetch_bytes(client: httpx.AsyncClient, url: str) -> tuple[bytes, str] | None:
    if url.startswith("data:image/svg+xml"):
        from urllib.parse import unquote
        import base64
        head, _, payload = url.partition(",")
        raw = base64.b64decode(payload) if ";base64" in head else unquote(payload).encode("utf-8")
        return raw, "image/svg+xml"
    try:
        r = await client.get(url, follow_redirects=True, timeout=8.0)
        if r.status_code != 200 or not r.content:
            return None
        return r.content, (r.headers.get("content-type") or "").lower()
    except Exception:
        return None


async def fetch_one(
    client: httpx.AsyncClient,
    sem: asyncio.Semaphore,
    tool: dict,
    bad_hashes: set[str],
    force: bool,
) -> tuple[str, str, int]:
    slug = slug_for(tool)
    svg_path = ICONS_DIR / f"{slug}.svg"
    png_path = ICONS_DIR / f"{slug}.png"
    if not force:
        if svg_path.exists():
            return slug, "svg", 999
        if png_path.exists():
            with Image.open(png_path) as im:
                if max(im.size) >= 32:
                    return slug, "png", max(im.size)

    url = tool["url"]
    parsed = urlparse(url)
    origin = f"{parsed.scheme}://{parsed.netloc}"
    host = parsed.netloc.lower()

    async with sem:
        best_svg: bytes | None = None
        best_raster: tuple[Image.Image, int] | None = None
        if png_path.exists() and not force:
            with Image.open(png_path) as im:
                im.load()
                best_raster = (im.convert("RGBA"), max(im.size))

        # 1. Inspect page HTML for declared icons
        candidates: list[tuple[int, str, bool]] = []
        try:
            r = await client.get(url, follow_redirects=True, timeout=8.0)
            if r.status_code == 200 and "html" in (r.headers.get("content-type") or "").lower():
                candidates = extract_icon_links(r.text[:200_000], str(r.url))
        except Exception:
            pass

        cand_urls = {u for _, u, _ in candidates}
        for score, path in ((150, "/apple-touch-icon.png"), (15, "/favicon.ico")):
            u = origin + path
            if u not in cand_urls:
                candidates.append((score, u, False))

        for _, cand_url, is_svg_hint in candidates[:6]:
            got = await fetch_bytes(client, cand_url)
            if not got:
                continue
            data, ctype = got
            if sha256(data) in bad_hashes:
                continue
            if is_svg_hint or "svg" in ctype or data.lstrip()[:20].startswith((b"<svg", b"<?xml")):
                if is_usable_svg(data):
                    best_svg = data
                    break
            res = decode_best_raster(data)
            if res and (best_raster is None or res[1] > best_raster[1]):
                best_raster = res
                if best_raster[1] >= 128:
                    break

        # 2. Fallback / upgrade via Google, DuckDuckGo, favicon.im, and icon.horse if missing or < 48px
        if best_svg is None and (best_raster is None or best_raster[1] < 48):
            fallbacks = [
                f"https://www.google.com/s2/favicons?domain_url={url}&sz=128",
                f"https://www.google.com/s2/favicons?domain={host}&sz=128",
                f"https://icons.duckduckgo.com/ip3/{host}.ico",
                f"https://favicon.im/{host}?larger=true",
                f"https://icon.horse/icon/{host}",
            ]
            for fb in fallbacks:
                got = await fetch_bytes(client, fb)
                if not got:
                    continue
                data, ctype = got
                if sha256(data) in bad_hashes:
                    continue
                if "svg" in ctype or data.lstrip()[:20].startswith((b"<svg", b"<?xml")):
                    if is_usable_svg(data):
                        best_svg = data
                        break
                res = decode_best_raster(data)
                if res and (best_raster is None or res[1] > best_raster[1]):
                    best_raster = res
                    if best_raster[1] >= 64:
                        break

        for old in (svg_path, png_path):
            if old.exists():
                old.unlink()
        if best_svg is not None:
            svg_path.write_bytes(best_svg)
            return slug, "svg", 999
        if best_raster is not None:
            save_raster(best_raster[0], png_path)
            return slug, "png", best_raster[1]
        return slug, "missing", 0


async def run(force: bool) -> None:
    ICONS_DIR.mkdir(exist_ok=True)
    tools = json.loads(TOOLS_JSON.read_text(encoding="utf-8"))["tools"]
    slugs = [slug_for(t) for t in tools]
    assert len(slugs) == len(set(slugs)), "Duplicate icon slugs detected"

    sem = asyncio.Semaphore(CONCURRENCY)
    limits = httpx.Limits(max_connections=CONCURRENCY + 10, max_keepalive_connections=20)
    async with httpx.AsyncClient(headers=HEADERS, limits=limits, verify=False) as client:
        # Capture placeholder hashes (even on 404 responses) so we never save default globes
        bad_hashes: set[str] = set()
        for probe in (
            "https://www.google.com/s2/favicons?domain=nonexistent-domain-xyz-999999.invalid&sz=128",
            "https://www.google.com/s2/favicons?domain=nonexistent-domain-xyz-999999.invalid&sz=64",
            "https://icons.duckduckgo.com/ip3/nonexistent-domain-xyz-999999.invalid.ico",
            "https://favicon.im/nonexistent-domain-xyz-999999.invalid?larger=true",
            "https://icon.horse/icon/nonexistent-domain-xyz-999999.invalid",
        ):
            try:
                r = await client.get(probe, follow_redirects=True, timeout=6.0)
                if r.content:
                    bad_hashes.add(sha256(r.content))
            except Exception:
                pass
        print(f"Captured {len(bad_hashes)} placeholder hashes; fetching icons for {len(tools)} tools...")
        tasks = [fetch_one(client, sem, t, bad_hashes, force) for t in tools]
        results = await asyncio.gather(*tasks)

    svg_n = sum(1 for _, kind, _ in results if kind == "svg")
    ge64 = sum(1 for _, kind, sz in results if kind == "png" and sz >= 64)
    ge32 = sum(1 for _, kind, sz in results if kind == "png" and 32 <= sz < 64)
    lt32 = sum(1 for _, kind, sz in results if kind == "png" and 0 < sz < 32)
    miss = [slug for slug, kind, _ in results if kind == "missing"]
    total_bytes = sum(p.stat().st_size for p in ICONS_DIR.iterdir() if p.is_file())
    print(f"Done! Stored {len(results) - len(miss)}/{len(results)} icons ({total_bytes / 1024:.0f} KB total):")
    print(f"  SVG:     {svg_n}")
    print(f"  >=64px:  {ge64}")
    print(f"  32-63px: {ge32}")
    print(f"  12-31px: {lt32}")
    print(f"  Missing: {len(miss)}")
    if miss:
        print("  Sample missing:", miss[:20])


if __name__ == "__main__":
    asyncio.run(run("--force" in sys.argv))
