"""Record the real dashboard in MOCK mode: 40 + 40 + 40 + 35 seconds."""
import json
import subprocess
import time
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'demo_alphapulse_automated.mp4'


def record_automated_demo():
    run_dir = ROOT / 'demo_output' / time.strftime('%Y%m%d-%H%M%S')
    run_dir.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            record_video_dir=str(run_dir),
            record_video_size={'width': 1920, 'height': 1080},
            viewport={'width': 1920, 'height': 1080}, color_scheme='dark')
        page = context.new_page()
        video = page.video
        recording_start = time.monotonic()
        page.goto('http://localhost:8501', wait_until='domcontentloaded')
        page.get_by_role('tab', name='Market Telemetry', exact=True).wait_for(timeout=90000)
        page.wait_for_timeout(2500)
        # Persistent disclosure: signatures are local, no network purchase is claimed.
        page.evaluate('''() => {
          const badge = document.createElement('div');
          badge.textContent = 'TECHNICAL DEMO | MOCK network & evaluators | Local EIP-712 signature | Simulated backtest';
          badge.style.cssText = 'position:fixed;bottom:0;left:0;width:100%;z-index:999999;background:#102033;color:#e2e8f0;padding:10px;text-align:center;font:16px monospace;pointer-events:none';
          document.body.appendChild(badge);
        }''')
        start = time.monotonic()
        trim_start = start - recording_start

        def until(seconds):
            remaining = start + seconds - time.monotonic()
            if remaining < -2:
                raise RuntimeError(f'Demo missed scheduled timestamp {seconds}s')
            page.wait_for_timeout(max(0, remaining) * 1000)

        def tab(name):
            page.get_by_role('tab', name=name, exact=True).click()
            page.locator('[data-testid="stMain"]').evaluate('(el) => el.scrollTo({top:0,behavior:"smooth"})')

        def scroll(y):
            page.locator('[data-testid="stMain"]').evaluate('(el, y) => el.scrollTo({top:y,behavior:"smooth"})', y)

        def shot(name):
            page.screenshot(path=str(run_dir / f'{name}.png'))

        print('[0:00] Overview / BTC audit', flush=True)
        page.get_by_role('button', name='Execute Swarm Audit').click()
        until(10)
        shot('01_btc')
        page.get_by_role('combobox', name='Target Asset').click()
        page.get_by_role('option', name='ETH/USDT', exact=True).click()
        page.get_by_role('button', name='Execute Swarm Audit').click()
        until(23)
        if 'ETH/USDT' not in page.locator('[data-testid="stMetric"]').first.inner_text():
            raise RuntimeError('ETH audit did not complete')
        shot('02_eth')
        tab('Swarm Reasoning')
        until(33)
        scroll(330)
        until(40)

        print('[0:40] WASM evaluator scores and slashing', flush=True)
        tab('WASM Evaluators')
        panel = page.get_by_role('tabpanel', name='WASM Evaluators')
        for detail in panel.locator('details').all():
            if detail.get_attribute('open') is None:
                detail.locator('summary').click()
        until(49)
        scroll(330)
        until(58)
        shot('03_ranking')
        panel.get_by_text('REJECTED / SLASHED', exact=True).first.scroll_into_view_if_needed()
        until(69)
        shot('04_slashing')
        scroll(900)
        until(80)

        print('[1:20] EIP-712 signature and Solidity verifier', flush=True)
        tab('EIP-712 Attestation')
        until(90)
        scroll(340)
        until(100)
        shot('05_signature')
        panel = page.get_by_role('tabpanel', name='EIP-712 Attestation')
        panel.get_by_text('SOLIDITY ON-CHAIN VERIFIER CONTRACT', exact=True).scroll_into_view_if_needed()
        until(110)
        shot('06_solidity')
        scroll(1100)
        until(120)

        print('[2:00] 60-period quantitative backtest', flush=True)
        tab('Quantitative Benchmark')
        until(132)
        shot('07_metrics')
        scroll(350)
        until(144)
        shot('08_equity')
        scroll(0)
        until(155.5)
        context.close()
        source = video.path()  # Exact recording from this run, never a stale WebM.
        browser.close()

    subprocess.run([
        'ffmpeg', '-hide_banner', '-loglevel', 'warning', '-y',
        '-ss', str(trim_start), '-i', source, '-t', '155',
        '-vf', 'scale=1920:1080,fps=30', '-c:v', 'libx264', '-preset', 'fast',
        '-crf', '20', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(OUTPUT)
    ], check=True)
    probe = json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-show_format', '-show_streams', '-of', 'json', str(OUTPUT)
    ]))
    stream = next(s for s in probe['streams'] if s['codec_type'] == 'video')
    duration = float(probe['format']['duration'])
    assert 150 <= duration <= 180, duration
    assert (stream['width'], stream['height'], stream['avg_frame_rate']) == (1920, 1080, '30/1')
    (run_dir / 'verification.json').write_text(json.dumps(probe, indent=2))
    print(f'Verified: {OUTPUT} | {duration}s | 1920x1080 | 30fps', flush=True)


if __name__ == '__main__':
    record_automated_demo()
