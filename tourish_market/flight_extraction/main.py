# main.py
import sys
from collections import defaultdict
from text_extraction import extract_text
from document_classifier import classify_document
from extractors.boarding_pass import extract_boarding_pass
from extractors.invoice import extract_invoice
from merger import merge_entities
import validators

EXTRACTOR_MAP = {
    "BOARDING_PASS": extract_boarding_pass,
    "INVOICE": extract_invoice
}

def process_files(pdf_paths: list[str]) -> list[dict]:
    """
    Process multiple PDFs and return one merged output per flight
    """
    flight_groups = defaultdict(list)

    # 1️⃣ Extract + classify + extract entities
    for pdf in pdf_paths:
        text, source = extract_text(pdf)
        doc_type = classify_document(text)

        if doc_type not in EXTRACTOR_MAP:
            continue

        data = EXTRACTOR_MAP[doc_type](text)
        data["source"] = source
        data["documentType"] = doc_type

        flight_key = validators.get_flight_key(data)

        # Fallback for missing PNR/Flight
        if not any(flight_key):
            flight_key = ("UNKNOWN", "UNKNOWN")

        flight_groups[flight_key].append(data)

    # 2️⃣ Merge per flight
    results = []

    for (pnr, flight_no), docs in flight_groups.items():
        merged = merge_entities(docs)

        merged["flightIdentity"] = {
            "pnr": pnr,
            "flightNumber": flight_no
        }

        merged["documentsUsed"] = [
            d.get("documentType") for d in docs
        ]

        results.append(merged)

    return results


def process_uploaded_files(uploaded_files):
    # same behavior for Streamlit
    return process_files(uploaded_files)


if __name__ == "__main__":
    files = sys.argv[1:]
    outputs = process_files(files)
    for idx, out in enumerate(outputs, start=1):
        print(f"\n--- Flight {idx} ---")
        print(out)
