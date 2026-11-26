"""Live flow separated from the educational swarm simulation."""
import json
import streamlit as st
from core.live_audit import LivePriceAudit, AuditError


def render_live():
    st.title('AlphaPulse · Live price cross-check')
    st.write('Compare a fresh Telegraph crypto price with Binance, flag discrepancies and retain the provider receipt. No trades are executed.')
    st.caption('Anjoman escrow route · up to 0.26 USDC reserved per click; used provider calls are billed. Use your testnet account.')
    symbol = st.selectbox('Live asset', ['BTC', 'ETH', 'SOL'])
    threshold = st.number_input('Discrepancy threshold (%)', min_value=0.1, max_value=100.0, value=1.0)
    if st.button('Check available balance (free)'):
        try:
            st.json(LivePriceAudit().check_balance())
        except AuditError as exc:
            st.error(str(exc))
    if st.button('Purchase price and run audit', type='primary'):
        st.session_state.pop('live_audit', None)
        try:
            with st.spinner('Requesting fresh intelligence through Telegraph…'):
                st.session_state.live_audit = LivePriceAudit().run(symbol, threshold)
        except AuditError as exc:
            st.error(str(exc))
    record = st.session_state.get('live_audit')
    if record:
        st.subheader(f"Last completed audit: {record['symbol']}")
        st.caption(record['received_at'])
        a, b, c = st.columns(3)
        a.metric('Telegraph price (USD)', f"${record['provider_price_usd']:,.2f}")
        b.metric('Binance price (USDT)', f"{record['reference']['price']:,.2f}")
        c.metric('Discrepancy', f"{record['discrepancy_pct']:.3f}%")
        st.write(record['decision'])
        st.info(record['limitation'])
        st.subheader('Returned payment evidence')
        st.json(record['receipt'])
        st.caption('Receipt returned by the service. Independent ledger/settlement verification is still required; no evaluator score is invented.')
        st.download_button('Download audit evidence', json.dumps(record, indent=2), file_name=f"alphapulse-{record['id']}.json", mime='application/json')
