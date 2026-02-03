import json
import re
from pathlib import Path
import fitz
import boto3

# ===============================
# AWS CLIENT
# ===============================
REGION = "ap-south-1"
bedrock = boto3.client("bedrock-runtime", region_name=REGION)


# ===============================
# TEXT CLEAN
# ===============================
def normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


# ===============================
# BEDROCK EXTRACTION (ONE PAGE)
# ===============================
def extract_json_bedrock(text: str) -> dict:
    prompt = f"""
You are a boarding pass extraction expert.

This text belongs to EXACTLY ONE passenger boarding pass.

Extract the following fields and return ONLY valid JSON.

Fields:
- airline
- passengerName
- flightNumber
- pnr
- from
- to
- travelDate (YYYY-MM-DD)
- boardingTime (HH:MM)
- departureTime (HH:MM)
- boardingZone
- seatNumber
- gate
- arrivalTerminal
- services

Rules:
- Each field must be a STRING, not a list
- If missing, return empty string
- Do NOT hallucinate
- Output JSON only

Text:
<<<{text}>>>
"""

    body = {
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": 1000,
        "temperature": 0,
        "messages": [
            {"role": "user", "content": prompt}
        ]
    }

    response = bedrock.invoke_model(
        modelId="anthropic.claude-3-haiku-20240307-v1:0",
        body=json.dumps(body),
        contentType="application/json",
        accept="application/json"
    )

    output = json.loads(response["body"].read())
    return json.loads(output["content"][0]["text"])


# ===============================
# MAIN CONTROLLER (PAGE-WISE)
# ===============================
def process_boarding_pass_pdf(pdf_path: str):
    pdf_path = str(Path(pdf_path).resolve())
    doc = fitz.open(pdf_path)

    results = []

    for page_index in range(doc.page_count):
        page = doc[page_index]
        text = normalize_text(page.get_text("text"))

        if len(text) < 50:
            continue  # skip empty / noise pages

        print(f"\n--- Processing Page {page_index + 1} ---")

        extracted = extract_json_bedrock(text)
        extracted["source"] = "FITZ + Bedrock"
        extracted["page"] = page_index + 1

        results.append(extracted)

    return results


# ===============================
# CLI
# ===============================
if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        print("Usage: python3 boarding_pass_extractor_multi.py <pdf>")
        sys.exit(1)

    output = process_boarding_pass_pdf(sys.argv[1])
    print(json.dumps(output, indent=4))
