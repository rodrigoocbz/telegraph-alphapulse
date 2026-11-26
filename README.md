# AlphaPulse — Telegraph price cross-check

A financial data audit tool for Telegraph Protocol Season II (Apps & Agents).
The live workflow purchases `CRYPTO_PRICE_USD` through Telegraph using the
Anjoman API-key escrow route, compares the returned price with Binance BTC/USDT,
ETH/USDT or SOL/USDT, and flags discrepancies for human review. It executes no trades.

**Current validation:** automated fixture tests cover the live adapter and error
handling. A real paid end-to-end call and its receipt have **not yet been verified**
in this checkout. Do not present fixtures or the old video as purchase evidence.

## Run locally

Use Python 3.12:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
streamlit run dashboard/app.py
```

The default **MOCK_SIMULATION** screen runs the educational swarm. To use the
real workflow, select **LIVE_SEASON_II_API**. Create an API key at
https://anjoman.ai/dashboard/api-keys and set `TELEGRAPH_API_KEY` in `.env`.
Use a testnet account, claim test tokens at https://anjoman.ai/dashboard/faucet,
and deposit through Anjoman if the account has no available escrow balance.
Never commit the key or paste it into a demo recording.

Click **Check available balance (free)**, then **Purchase price and run audit**.
Each click makes at most one paid HTTP request, with no automatic retry. Changing
widgets or reloading the page does not purchase. Anjoman's routed endpoint reserves
up to **0.26 USDC per request**, bills used provider calls (commonly 0.01 each),
and releases unused escrow. At least 0.26 available is required by this client.
This is a per-request reservation, not a daily budget; each new click is another
purchase. Verify the account's testnet status before funding it.

CLI equivalent (one purchase):

```bash
python main.py --mode LIVE --asset BTC --scenario NORMAL
```

Expected output: actual provider price, reference price and observation time,
percentage difference, `WITHIN_THRESHOLD` or `REVIEW_PRICE_DISCREPANCY`, and the
service's receipt. A USD/USDT basis difference, venue difference or timing can
explain a discrepancy: this is neither proof of manipulation nor trading advice.
The default threshold is 1%; the dashboard allows changing it.

## Evidence and failure handling

Live attempts are stored separately in `evidence/live_audits.sqlite3` (gitignored).
The dashboard exports successful audits as JSON. Records retain the exact request,
returned result, provider identity, signal hash and receipt, including receipt hash,
epoch and amount where supplied. They do not contain API keys or authorization headers.
A receipt is server-returned evidence; it is **not independently verified on-chain**.

No usable verdict is produced for missing receipts, malformed prices, partial
fulfillment, wrong intents, timeouts or service errors. A failed reference price
request or insufficient balance prevents the purchase. After a timeout, inspect
account spending before retrying: the server may have completed the call.
Invalid paid responses are retained for inspection; an unusable answer may still
have incurred a charge. No synthetic price replaces a failed live answer.

For independent verification, inspect the signal through
`GET https://devnode.telegraphprotocol.com/engine/v1/signal/{signal_hash}` and the
epoch delivery through `GET /v1/blocks/{epoch_id}/deliveries/{receipt_hash}` at the
node root. An open epoch can legitimately return 404. Do not claim final settlement
until its evidence is available and checked.

## Simulation and limitations

The separate educational dashboard contains three deterministic agents, synthetic
miner answers and evaluator scores, synthetic stress scenarios, a synthetic-return
benchmark and locally signed EIP-712 reports. These are **not live LLM calls,
executed WASM evaluators, protocol attestations, historical performance or trades**.
Some reference market quotes/candles use Binance, with a synthetic fallback only
in the simulation. The WebSocket module is experimental and not wired into the live audit.

`demo_alphapulse_automated.mp4` is the earlier simulation walkthrough. Replace it
with a 2–5 minute recording of the real purchase before submission.
`scripts/deploy_contract.py` only demonstrates local signature recovery: it does
not deploy a contract or submit a transaction. The Telegram bot uses the simulation.
Do not expose the dashboard publicly with a funded key: it has no user authentication.

## Tests

```bash
python -m unittest discover -s tests -v
```

Tests use HTTP fixtures and temporary SQLite databases; they do not spend funds,
contact miners or alter the existing audit vault. CI is in `.github/workflows/ci.yml`.
A passing suite proves the tested local behavior, not a successful live purchase.

Docker: copy `.env.example` to `.env`, configure as needed, then
`docker compose up --build terminal`. The optional `sentinel` service needs Telegram
credentials. Persist live evidence using the mounted `evidence` directory.

## Submission

Deadline: **1 December 2026, 23:59 UTC** (2 December, 00:59 Madrid).
Submit through https://hackathon.telegraphprotocol.com/ . Registration and final
submission must be checked in the participant account; neither is established by this repo.

Before submitting:

- Complete a paid live audit, inspect its result and retain real evidence.
- Record a 2–5 minute demo with input, request, provider, cost, result and a failure case.
- Supply reproducible instructions, access, limitations and a short commercial summary.
- Confirm the required star on `telegraphprotocol/bounties` and participant details.
- Include genuine public progress/tutorial links and independent testing, if available.

Primary references (checked 26 November 2026):
- [Rules](https://hackathon.telegraphprotocol.com/rules)
- [API keys](https://anjoman.ai/docs/using/api-keys)
- [Engine request and response](https://anjoman.ai/docs/using/engine-ask)
- [Escrow and receipts](https://anjoman.ai/docs/using/escrow-inference)

MIT License.
