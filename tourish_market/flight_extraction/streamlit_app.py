import streamlit as st
import tempfile
import json
from main import process_files

st.set_page_config(
    page_title="Flight Document Extractor",
    layout="centered"
)

st.title("Flight Document Extraction")

st.write(
    """
Upload PDF files (boarding pass, invoice, ticket, etc.).

If the documents belong to **multiple flights**,  
the system will automatically **separate them into multiple outputs**.
"""
)

uploaded_files = st.file_uploader(
    "Upload PDF files",
    type=["pdf"],
    accept_multiple_files=True
)

if uploaded_files:
    st.info(f"{len(uploaded_files)} file(s) uploaded")

if st.button("Process Documents", disabled=not uploaded_files):
    try:
        with st.spinner("Processing documents..."):
            temp_paths = []

            for uploaded in uploaded_files:
                with tempfile.NamedTemporaryFile(
                    delete=False, suffix=".pdf"
                ) as tmp:
                    tmp.write(uploaded.read())
                    temp_paths.append(tmp.name)

            results = process_files(temp_paths)

        st.success(f"Extraction completed — {len(results)} flight(s) detected")

        # 🔁 Show one section per flight
        for idx, flight in enumerate(results, start=1):
            st.subheader(f" Flight {idx}")

            flight_id = flight.get("flightIdentity", {})
            st.markdown(
                f"""
**PNR:** `{flight_id.get("pnr", "N/A")}`  
**Flight Number:** `{flight_id.get("flightNumber", "N/A")}`
"""
            )

            st.json(flight)

            # Download per flight
            st.download_button(
                label=f"Download Flight {idx} JSON",
                data=json.dumps(flight, indent=4).encode("utf-8"),
                file_name=f"flight_{idx}.json",
                mime="application/json",
                key=f"download_{idx}"
            )

        # Optional: download all flights together
        st.divider()
        st.subheader("⬇️ Download All Flights")

        st.download_button(
            label="Download All Flights JSON",
            data=json.dumps(results, indent=4).encode("utf-8"),
            file_name="all_flights.json",
            mime="application/json"
        )

    except Exception as e:
        st.error("❌ Processing failed")
        st.exception(e)
