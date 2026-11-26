"""Edit the captured live purchase with readable evidence and reproduction cards.

Uses existing SQLite evidence only; performs no network calls or purchases.
"""
import json
import sqlite3
import subprocess
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / 'demo_output' / 'final-edit'
OUT = ROOT / 'submission'
FONT = '/System/Library/Fonts/Supplemental/Arial.ttf'


def card(name, title, paragraphs):
    canvas = Image.new('RGB', (1920, 1080), '#080e18')
    draw = ImageDraw.Draw(canvas)
    draw.text((100, 70), 'ALPHAPULSE / TELEGRAPH SEASON II', font=ImageFont.truetype(FONT, 25), fill='#00dfa0')
    draw.text((100, 145), title, font=ImageFont.truetype(FONT, 54), fill='white')
    y = 270
    for paragraph in paragraphs:
        for line in textwrap.wrap(paragraph, width=80):
            draw.text((100, y), line, font=ImageFont.truetype(FONT, 33), fill='#d6e2f3')
            y += 49
        y += 30
    draw.text((100, 1010), 'REAL TESTNET EVIDENCE / No trades executed / No API keys included', font=ImageFont.truetype(FONT, 24), fill='#91a3ba')
    path = WORK / (name + '.png')
    canvas.save(path)
    return path


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(exist_ok=True)
    with sqlite3.connect(ROOT / 'evidence/live_audits.sqlite3') as conn:
        records = [json.loads(row[0]) for row in conn.execute('SELECT document FROM live_audits ORDER BY created_at')]
    live = next(r for r in records if r['id'] == 'efc5014b-6272-45a4-97d4-2773a0b288f5')
    failure = next(r for r in records if r['status'] == 'FAILED')
    assert live['status'] == 'COMPLETE'
    (OUT / 'live-audit.json').write_text(json.dumps(live, indent=2) + '\n')
    (OUT / 'insufficient-balance.json').write_text(json.dumps(failure, indent=2) + '\n')
    receipt = live['receipt']
    result = live['response']['result']
    cards = [
        (card('intro', 'A price cross-check with an audit trail', [
            'For analysts checking a crypto quote before relying on it.',
            'AlphaPulse buys CRYPTO_PRICE_USD through Telegraph, compares it with Binance and flags discrepancies above a chosen threshold.',
            'Next: the actual recorded BTC request, followed by its saved result and payment receipt.']), 15),
        (ROOT / 'demo_alphapulse_live.mp4', 25),
        (card('result', 'The recorded purchase completed', [
            f"Recorded at {live['received_at']}",
            f"Provider: {result['miner_name']}. Price: {live['provider_price_usd']:,.2f} USD.",
            f"Binance reference: {live['reference']['price']:,.2f} USDT. Difference: {live['discrepancy_pct']:.3f}%.",
            'Result: WITHIN_THRESHOLD (1%). USD/USDT, venues and timing can explain differences. This does not prove price accuracy or manipulation.']), 25),
        (card('receipt', 'Payment evidence from the recorded call', [
            f"Intent: {receipt['intent']}. Rail: {receipt['rail']}. Cost: {int(receipt['amount_uusdc']) / 1_000_000:.2f} test USDC.",
            f"Receipt: {receipt['receipt_hash']}",
            f"Epoch: {receipt['epoch_id']}. Settlement: epoch accounting. This is not a per-request transaction hash.",
            'Full response and receipt: submission/live-audit.json. Final ledger inclusion is not claimed in this demo.']), 25),
        (card('failure', 'Observed failure: insufficient balance', [
            f"Earlier attempt: {failure['created_at']}",
            'The account had less than 0.26 test USDC available for the routed request reservation.',
            'AlphaPulse stopped before the paid request. The failed attempt was saved, with no fabricated price or receipt.',
            'Evidence: submission/insufficient-balance.json. This card summarizes the stored failure; it is not a new live request.']), 20),
        (card('reproduce', 'Run it and inspect the evidence', [
            'Clone github.com/rodrigoocbz/telegraph-alphapulse and follow README.md.',
            'Install requirements, set your Anjoman testnet API key in .env, then run: streamlit run dashboard/app.py',
            'Select LIVE_SEASON_II_API. Check balance, choose BTC / ETH / SOL, then purchase one audit. Export its JSON evidence.',
            '20 automated tests cover local behavior and failures. MOCK remains an educational simulation.']), 20),
    ]
    segments = []
    for index, (source, duration) in enumerate(cards):
        target = WORK / f'{index:02d}.mp4'
        inputs = ['-loop', '1'] if source.suffix == '.png' else []
        subprocess.run(['ffmpeg', '-v', 'error', '-y', *inputs, '-i', str(source),
                        '-t', str(duration), '-an', '-vf', 'scale=1920:1080,fps=30',
                        '-c:v', 'libx264', '-preset', 'fast', '-crf', '20', '-pix_fmt', 'yuv420p', str(target)], check=True)
        segments.append(target)
    concat = WORK / 'segments.txt'
    concat.write_text(''.join(f"file '{segment}'\n" for segment in segments))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(concat),
                    '-c', 'copy', '-movflags', '+faststart', str(ROOT / 'demo_alphapulse_submission.mp4')], check=True)


if __name__ == '__main__':
    main()
