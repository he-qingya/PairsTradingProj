"""News tracker: a forward-only DEMO with fictional data. Owner: Qingya; integrated by Lincoln.

Same content as analyst2/dashboard.py's news page. It never affects any trade or result.
"""
import streamlit as st

from app.lib.ui import page_header

page_header(
    "News tracker (forward-only demo)",
    "Qingya (integrated by Lincoln)",
    "An idea for future work: flag news that might break a pair's relationship (for example a fund changing "
    "what it invests in). **Demo only, with fictional data.** It calls no AI model, fetches no articles and "
    "changes no trades or results.",
)
st.info("Proposed policy: warnings for human review only. No position changes.")
pair = st.selectbox("Pair", ["DEMO_A / DEMO_B", "DEMO_C / DEMO_D"])
if pair == "DEMO_C / DEMO_D":
    st.info("No mock evidence records for this pair. That does not mean the relationship is safe.")
    st.stop()
st.subheader("Example evidence record")
st.json({"article_id": "fictional-article-1", "source": "Synthetic fixture, not a publisher",
         "url": None, "published_at": "2023-06-01T15:00:00Z", "first_seen_at": "2023-06-01T15:10:00Z",
         "title": "Fictional fund changes its investment mandate", "evidence_status": "unverified_demo"})
st.write("Illustrative review note: a mandate change could alter the relationship between the funds. Verify the "
         "original article and affected holdings before drawing a conclusion.")
st.error("No verified article URL is available. This example is not an evidence-backed alert and cannot trigger "
         "action.")
st.caption("To make this real: an approved news source, publication and first-seen timestamps, links, a mapping "
           "from news to ETFs, and a reviewed action policy. Testing it on history needs point-in-time news "
           "archives, which we don't have.")
