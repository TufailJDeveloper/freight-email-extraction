
import json
import re

# Load files
with open("emails_input.json", "r") as f:
    emails = json.load(f)

with open("port_codes_reference.json", "r") as f:
    ports = json.load(f)

# Build port lookup (name -> code)
port_lookup = {}
for p in ports:
    port_lookup[p["name"].lower()] = p["code"]

INCOTERMS = ["FOB", "CIF", "FCA", "EXW"]

def extract_incoterm(text):
    for term in INCOTERMS:
        if term in text.upper():
            return term
    return None

def extract_cbm(text):
    match = re.search(r"(\d+(?:\.\d+)?)\s*cbm", text.lower())
    return float(match.group(1)) if match else None

def extract_weight(text):
    matches = re.findall(r"(\d+(?:\.\d+)?)\s*(kg|kgs)", text.lower())
    if not matches:
        return None
    # choose the largest number as cargo weight
    values = [float(m[0]) for m in matches]
    return max(values)

def is_dg(text):
    text_upper = text.upper()
    return (
        "UN " in text_upper or
        "UN-" in text_upper or
        "DANGEROUS" in text_upper or
        "FLAMMABLE" in text_upper
    )

def extract_ports(text):
    text_lower = text.lower()

    # Try route pattern: A to B, A -> B, A → B
    route_match = re.search(r"([a-z\s]+)\s*(to|->|→)\s*([a-z\s]+)", text_lower)
    if route_match:
        left = route_match.group(1).strip()
        right = route_match.group(3).strip()

        origin = destination = None
        for name, code in port_lookup.items():
            if name in left:
                origin = code
            if name in right:
                destination = code
        return origin, destination

    # Fallback: detect all mentioned ports
    found = []
    for name, code in port_lookup.items():
        if name in text_lower:
            found.append(code)

    if len(found) >= 2:
        return found[0], found[1]
    elif len(found) == 1:
        return found[0], None

    return None, None

output = []

for email in emails:
    body = email.get("body", "")
    subject = email.get("subject", "")
    text = body + " " + subject

    origin, destination = extract_ports(text)

    # Determine import/export
    product_line = "pl_sea_import_lcl"
    if origin and origin.startswith("IN"):
        product_line = "pl_sea_export_lcl"

    result = {
        "id": email["id"],
        "product_line": product_line,
        "incoterm": extract_incoterm(text),
        "origin_port_code": origin,
        "destination_port_code": destination,
        "cargo_weight_kg": extract_weight(text),
        "cargo_cbm": extract_cbm(text),
        "is_dangerous": is_dg(text)
    }

    output.append(result)

# Write output
with open("output.json", "w") as f:
    json.dump(output, f, indent=2)

print("Extraction completed. Output written to output.json")
