"""Mock-only Analyst 2 pages. Run: streamlit run dashboard.py"""
import pandas as pd
import streamlit as st

st.set_page_config(page_title='Pairs Research — Analyst 2', layout='wide')
st.title('Pairs research workspace')
st.warning('DEMO ONLY — fictional inputs, no live prices, no trained trading model and no news connection.')
page = st.sidebar.radio('Page', ['Live screener', 'News tracker'])
if page == 'Live screener':
    st.header('Live screener — mock data')
    st.caption('As of 2023-06-01 21:00 UTC (fictional snapshot). Probabilities below are illustrative convergence probabilities, not profit forecasts.')
    frame = pd.DataFrame([
        {'pair': 'DEMO_A / DEMO_B', 'zscore': 2.4, 'half_life': 12, 'probability': 0.68, 'status': 'watching', 'stale': False},
        {'pair': 'DEMO_C / DEMO_D', 'zscore': -1.1, 'half_life': 8, 'probability': 0.42, 'status': 'open', 'stale': False},
        {'pair': 'DEMO_E / DEMO_F', 'zscore': 2.8, 'half_life': 19, 'probability': None, 'status': 'closed', 'stale': True},
    ])
    selected = st.multiselect('Position status', ['watching', 'open', 'closed'], default=['watching', 'open', 'closed'])
    stretched = st.checkbox('Only stretched pairs (absolute z-score ≥ 2)')
    frame['stretched'] = frame.zscore.abs() >= 2
    frame['entry_information'] = frame.apply(lambda row: 'Paused: stale data' if row.stale
        else 'Mock only: no executable signal', axis=1)
    frame = frame[frame.status.isin(selected)]
    if stretched:
        frame = frame[frame.stretched]
    st.dataframe(frame, hide_index=True, width='stretch')
    st.caption('Blank probability means unavailable. Position status comes from the shared engine; it is separate from filter eligibility.')
else:
    st.header('News tracker — mock data')
    st.info('Proposed policy: warnings for review only. No position changes. This page does not call an LLM or retrieve articles.')
    pair = st.selectbox('Pair', ['DEMO_A / DEMO_B', 'DEMO_C / DEMO_D'])
    if pair == 'DEMO_C / DEMO_D':
        st.info('No mock evidence records for this pair. This does not establish that the relationship is safe.')
        st.stop()
    st.subheader('Example evidence record')
    st.json({'article_id': 'fictional-article-1', 'source': 'Synthetic fixture — not a publisher',
             'url': None, 'published_at': '2023-06-01T15:00:00Z', 'first_seen_at': '2023-06-01T15:10:00Z',
             'title': 'Fictional fund changes its investment mandate', 'evidence_status': 'unverified_demo'})
    st.write('Illustrative review note: a mandate change could alter the relationship between the funds. Verify the original article and affected holdings before drawing a conclusion.')
    st.error('No verified article URL is available. This example is not an evidence-backed alert and cannot trigger action.')
    st.caption('Production handoff: approved source, permitted text, publication/first-seen timestamps, source links, ETF mapping and reviewed action policy. Historical use requires point-in-time archives.')
