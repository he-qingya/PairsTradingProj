"""Saved-data Analyst 2 screener and forward-looking news demo."""
from pathlib import Path

import pandas as pd
import streamlit as st

from common.config import load_config

st.set_page_config(page_title='Pairs Research — Analyst 2', layout='wide')
st.title('Pairs research workspace')
page = st.sidebar.radio('Page', ['Live screener', 'News tracker'])
if page == 'Live screener':
    st.header('ETF pairs screener — frozen research snapshot')
    source = Path(__file__).resolve().parents[1] / 'results' / 'phase5' / 'screener.csv'
    if not source.exists():
        st.info('The final-test screener snapshot has not been generated yet.')
    else:
        frame = pd.read_csv(source)
        st.warning(f'Historical adjusted prices through {frame.as_of_date.iloc[0]}; no live update or new trade is available.')
        st.caption(load_config()['label']['display_name'] + '. Blank means no active scored signal, not zero probability.')
        options = sorted(frame.status.dropna().unique().tolist())
        selected = st.multiselect('Position status', options, default=options)
        stretched = st.checkbox('Only stretched pairs')
        frame = frame[frame.status.isin(selected)]
        if stretched:
            frame = frame[frame.stretched]
        st.dataframe(frame, hide_index=True, width='stretch')
        st.caption('All positions were force-closed at the end of the trading window. Probabilities belong to the last active crossing, not a new order.')
else:
    st.header('News tracker — forward-looking demo only')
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
