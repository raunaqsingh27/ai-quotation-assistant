import streamlit as st

from quotation.llm import extract
from quotation.pricing import RATES, price
from quotation.schema import QuoteRequest

st.set_page_config(page_title="AI Quotation Assistant", layout="wide")
st.title("AI Quotation Assistant")
state = st.session_state

text = st.text_area("Paste the client's requirement", height=180)
if st.button("Extract", type="primary") and text.strip():
    try:
        with st.spinner("Reading the requirement..."):
            state.result, state.provider = extract(text)
        state.text = text
        state.run = state.get("run", 0) + 1
    except RuntimeError as exc:
        state.pop("result", None)
        st.error(str(exc))

if "result" not in state:
    st.stop()

result, run = state.result, state.run
st.subheader("Review")
st.caption(f"Extracted by {state.provider}. Fill blanks and correct mistakes.")
client = st.text_input("Client", result.client, key=f"client{run}")
number = st.column_config.NumberColumn(min_value=1, step=1)
rows = st.data_editor(
    [s.model_dump() for s in result.servers],
    num_rows="dynamic", key=f"servers{run}",
    column_config={"qty": number, "vcpu": number, "ram_gb": number, "storage_gb": number,
                   "os": st.column_config.SelectboxColumn(options=["linux", "windows"])},
)
for s in result.servers:
    if " ".join(s.source.split()) not in " ".join(state.text.split()):
        st.warning(f"{s.role}: source text not found in the document. Check this row.")

options = list(RATES["bandwidth_annual"])
bandwidth = st.selectbox("Bandwidth", options, index=options.index(result.bandwidth), key=f"bw{run}")
discount = st.number_input("Discount %", 0, RATES["max_discount_percent"], 0, key=f"disc{run}")

try:
    servers = [{k: v for k, v in row.items() if v is not None} for row in rows]
    quote = price(QuoteRequest(client=client, servers=servers, bandwidth=bandwidth), discount)
except ValueError as exc:
    st.error(f"Cannot price yet: {exc}")
    st.stop()

st.subheader("Annual quotation (INR)")
st.dataframe(quote["lines"])
for label in ("subtotal", "discount", "bandwidth", "gst"):
    st.write(f"{label.upper() if label == 'gst' else label.title()}: ₹{quote[label]:,}")
st.metric("Total", f"₹{quote['total']:,}")
