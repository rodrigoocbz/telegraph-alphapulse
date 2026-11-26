"""Record a single paid LIVE Telegraph audit for the submission video."""
import json
import os
import subprocess
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "demo_alphapulse_live.mp4"


def main():
    run_dir = ROOT / "demo_output" / time.strftime("%Y%m%d-%H%M%S-live")
    run_dir.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        context = browser.new_context(
            record_video_dir=str(run_dir),
            record_video_size={"width": 1920, "height": 1080},
            viewport={"width": 1920, "height": 1080},
            color_scheme="dark",
        )
        page = context.new_page()
        started = time.monotonic()
        page.goto("http://localhost:8501", wait_until="domcontentloaded")
        page.get_by_text("Network Mode", exact=True).wait_for(timeout=90000)
        page.get_by_text("LIVE_SEASON_II_API", exact=True).click()
        page.get_by_text("Live price cross-check", exact=False).wait_for(timeout=90000)
        page.evaluate("""() => {
          const badge = document.createElement('div');
          badge.textContent = 'LIVE TESTNET | Telegraph CRYPTO_PRICE_USD | One paid request | No trade executed';
          badge.style.cssText = 'position:fixed;bottom:0;left:0;width:100%;z-index:999999;background:#102033;color:#e2e8f0;padding:10px;text-align:center;font:16px monospace;pointer-events:none';
          document.body.appendChild(badge);
        }""")
        page.get_by_role("button", name="Check available balance (free)").click()
        page.wait_for_timeout(3000)
        page.screenshot(path=str(run_dir / "01_balance.png"))
        page.get_by_role("button", name="Purchase price and run audit").click()
        page.get_by_text("Returned payment evidence", exact=True).wait_for(timeout=120000)
        page.screenshot(path=str(run_dir / "02_receipt.png"))
        page.wait_for_timeout(max(0, 125 - (time.monotonic() - started)) * 1000)
        video = page.video
        context.close()
        source = video.path()
        browser.close()
    subprocess.run([
        "ffmpeg", "-hide_banner", "-loglevel", "warning", "-y",
        "-i", source, "-t", "125", "-vf", "scale=1920:1080,fps=30",
        "-c:v", "libx264", "-preset", "fast", "-crf", "20",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(OUTPUT)
    ], check=True)
    probe = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(OUTPUT)
    ]))
    stream = next(item for item in probe["streams"] if item["codec_type"] == "video")
    duration = float(probe["format"]["duration"])
    assert 120 <= duration <= 180
    assert (stream["width"], stream["height"], stream["avg_frame_rate"]) == (1920, 1080, "30/1")
    (run_dir / "verification.json").write_text(json.dumps(probe, indent=2))
    print(f"Verified: {OUTPUT} | {duration}s | 1920x1080 | 30fps")


if __name__ == "__main__":
    main()
