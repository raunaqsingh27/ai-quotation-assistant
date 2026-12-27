import streamlit as st

from quotation.ingest import check_length, read_document
from quotation.llm import extract
from quotation.pricing import RATES, price
from quotation.schema import QuoteRequest, ServerItem
from quotation.sizing import questions, suggest

st.set_page_config(page_title="AI Quotation Assistant", layout="wide")
st.title("AI Quotation Assistant")
state = st.session_state

pasted = st.text_area("Paste the client's requirement", height=180)
upload = st.file_uploader("Or upload a file (used instead of the pasted text)", type=["pdf", "xlsx"])
if st.button("Extract", type="primary") and (upload or pasted.strip()):
    state.pop("result", None)
    try:
        text = read_document(upload.name, upload.getvalue()) if upload else check_length(pasted)
        with st.spinner("Reading the requirement..."):
            state.result, state.provider = extract(text)
        state.text = text
        state.notes = []
        state.run = state.get("run", 0) + 1
    except (RuntimeError, ValueError) as exc:
        st.error(str(exc))

if "result" not in state:
    st.stop()

result, run = state.result, state.run
st.subheader("Review")
st.caption(f"Extracted by {state.provider}. Fill blanks and correct mistakes.")
with st.expander("Text sent to the model"):
    st.text(state.text)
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
    servers = [ServerItem(**{k: v for k, v in row.items() if v is not None and v == v})
               for row in rows]
except ValueError as exc:
    st.error(f"Check the table: {exc}")
    st.stop()

asks = [q for server in servers for q in questions(server)]
if bandwidth == "none":
    asks.append("How much internet bandwidth do you need?")
if asks:
    st.subheader("Questions for the client")
    st.code("\n".join(f"- {q}" for q in asks), language=None)
if any(server.missing() for server in servers) and st.button("Suggest missing specs"):
    try:
        with st.spinner("Searching the sizing guide..."):
            sized = [suggest(x, state.text) if x.missing() else (x, None) for x in servers]
        state.result = QuoteRequest(client=client, bandwidth=bandwidth,
                                    servers=[x for x, _ in sized])
        state.notes = [note for _, note in sized if note]
        state.run += 1
        st.rerun()
    except (RuntimeError, ValueError) as exc:
        st.error(str(exc))
for note in state.get("notes", []):
    st.info(f"Assumed, please confirm. {note}")

try:
    quote = price(QuoteRequest(client=client, servers=servers, bandwidth=bandwidth), discount)
except ValueError as exc:
    st.error(f"Cannot price yet: {exc}")
    st.stop()

st.subheader("Annual quotation (INR)")
st.dataframe(quote["lines"])
for label in ("subtotal", "discount", "bandwidth", "gst"):
    st.write(f"{label.upper() if label == 'gst' else label.title()}: ₹{quote[label]:,}")
st.metric("Total", f"₹{quote['total']:,}")
