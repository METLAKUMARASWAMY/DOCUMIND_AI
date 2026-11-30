"""Local, durable procurement finding history derived from processed source rows."""

import hashlib
import json
import re
import sqlite3
from contextlib import closing
from decimal import Decimal
from pathlib import Path
from typing import Any

from app.core.config import settings
from app.core.security import utc_now_iso
from app.models.vision import VisionDocumentRecord

HEADINGS = {"purchase order": "order", "invoice": "invoice", "goods receipt": "receipt"}
ROW = re.compile(
    r"^Item\s*:\s*([\w.-]+)\s*\|\s*Quantity\s*:\s*(\d{1,12}(?:\.\d{1,4})?)"
    r"\s*\|\s*Unit\s*:\s*([\w.-]+)"
    r"(?:\s*\|\s*Unit price\s*:\s*([A-Z]{3})\s+(\d{1,12}(?:\.\d{1,4})?))?$",
    re.IGNORECASE,
)
FLAG_QUESTION = re.compile(r"why (?:was|is) (?:this|the) invoice flagged[?.]?", re.I)


def procurement_record(document: VisionDocumentRecord) -> dict | None:
    if not document.ocr_lines:
        return None
    heading = document.ocr_lines[0].text.strip().casefold()
    kind = HEADINGS.get(heading)
    if not kind:
        return None
    labels: dict[str, str] = {}
    lines = []
    identity_sources = {}
    for line in document.ocr_lines[1:]:
        source = line.text.strip()
        key, separator, value = source.partition(":")
        if separator and key.casefold() in {
            "supplier",
            "supplier id",
            "purchase order number",
            "invoice number",
            "receipt number",
        }:
            label = key.strip().casefold()
            text = value.strip()
            labels[label] = (
                (text if label == "supplier" else text.upper()) if label not in labels else ""
            )
            identity_sources[label] = {
                "document_id": document.document_id,
                "filename": document.filename,
                "document_version": document.data_version,
                "page_number": line.page,
                "source_text": source,
                "bounding_boxes": [line.bounding_box.model_dump(mode="json")],
                "evidence_id": line.line_id,
            }
        match = ROW.fullmatch(source)
        if match:
            item, quantity, unit, currency, price = match.groups()
            lines.append(
                {
                    "document_id": document.document_id,
                    "filename": document.filename,
                    "document_version": document.data_version,
                    "content_hash": document.file_hash,
                    "page_number": line.page,
                    "row_id": f"{document.document_id}.{line.line_id}",
                    "bounding_boxes": [line.bounding_box.model_dump(mode="json")],
                    "source_text": source,
                    "kind": kind,
                    "item": item.upper(),
                    "quantity": quantity,
                    "unit": unit.casefold(),
                    "currency": currency.upper() if currency else None,
                    "unit_price": price,
                }
            )
    supplier = labels.get("supplier id")
    order = labels.get("purchase order number")
    reference = labels.get(
        {
            "order": "purchase order number",
            "invoice": "invoice number",
            "receipt": "receipt number",
        }[kind]
    )
    if not supplier or not order or not reference:
        return None
    for row in lines:
        row["reference"] = reference
    return {
        "document": document,
        "kind": kind,
        "supplier": supplier,
        "supplier_name": labels.get("supplier") or supplier,
        "identity_sources": identity_sources,
        "order": order,
        "reference": reference,
        "rows": lines,
    }


def _calculate(invoice: dict, records: list[dict]) -> dict:
    rows = invoice["rows"][:]
    orders = [record for record in records if record["kind"] == "order"]
    receipts = [record for record in records if record["kind"] == "receipt"]
    invoices = [record for record in records if record["kind"] == "invoice"]
    issues = []
    billed = rows[0] if len(rows) == 1 else None
    if billed is None or len(invoices) != 1:
        issues.append("Exactly one identifiable invoice line is required for automatic matching.")
    if len(orders) != 1:
        issues.append("The purchase order is missing or ambiguous.")
    matching = []
    for record in orders + receipts:
        candidates = [
            row
            for row in record["rows"]
            if billed and row["item"] == billed["item"] and row["unit"] == billed["unit"]
        ]
        if len(candidates) != 1:
            issues.append(f"{record['reference']} has no unique matching item and unit.")
        else:
            matching.append(candidates[0])
    rows += matching
    order_row = next((row for row in matching if row["kind"] == "order"), None)
    if (
        order_row
        and billed
        and (
            not billed["currency"]
            or billed["currency"] != order_row["currency"]
            or not billed["unit_price"]
            or not order_row["unit_price"]
            or Decimal(billed["unit_price"]) != Decimal(order_row["unit_price"])
        )
    ):
        issues.append(
            "The purchase order and invoice unit price or currency could not be reconciled."
        )
    if len({record["reference"] for record in receipts}) != len(receipts):
        issues.append("Multiple receipt files have the same receipt number.")
    if not receipts:
        issues.append("No matching receipt evidence is available. Delivery quantity is unknown.")
    received = None
    excess = None
    exposure = None
    formula = None
    if not issues and billed:
        quantities = [Decimal(row["quantity"]) for row in matching if row["kind"] == "receipt"]
        received = sum(quantities, Decimal(0))
        excess = max(Decimal(billed["quantity"]) - received, Decimal(0))
        exposure = excess * Decimal(billed["unit_price"])
        parts = " + ".join(format(quantity, "f") for quantity in quantities)
        formula = (
            f"max(0, {billed['quantity']} - ({parts})) \N{MULTIPLICATION SIGN} {billed['currency']} "
            f"{billed['unit_price']} = {billed['currency']} {exposure:,.2f} pre-tax"
        )
    state = "needs_review" if issues else "open" if excess else "cleared"
    return {
        "state": state,
        "issues": issues,
        "rows": rows,
        "supplier_id": invoice["supplier"],
        "purchase_order": invoice["order"],
        "invoice_number": invoice["reference"],
        "ordered": order_row["quantity"] if order_row else None,
        "billed": billed["quantity"] if billed else None,
        "received": str(received) if received is not None else None,
        "excess": str(excess) if excess is not None else None,
        "exposure": f"{exposure:,.2f}" if exposure is not None else None,
        "currency": billed["currency"] if billed else None,
        "unit": billed["unit"] if billed else None,
        "formula": formula,
        "rule": "procurement-receipt-quantity-v1",
    }


def case_view(
    service: Any, tenant: str, invoice_id: str, version: int | None = None
) -> dict | None:
    document = service.get_document(invoice_id, tenant)
    invoice = procurement_record(document)
    if not invoice or invoice["kind"] != "invoice":
        return None
    path = Path(settings.upload_dir).parent / "vision_state" / "procurement.sqlite3"
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path)) as connection, connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS findings (
                tenant TEXT, invoice TEXT, version INTEGER, fingerprint TEXT, payload TEXT,
                PRIMARY KEY (tenant, invoice, version)
            )
        """)
        connection.execute("BEGIN IMMEDIATE")
        key = (tenant, invoice_id)
        history = connection.execute(
            "SELECT version, fingerprint, payload FROM findings WHERE tenant=? AND invoice=? "
            "ORDER BY version",
            key,
        ).fetchall()
        if version is None:
            # Read under the same writer lock to avoid publishing a stale scan after a newer one.
            records = [
                record
                for candidate in service.list_documents(tenant)
                if (record := procurement_record(candidate))
                and (record["supplier"], record["order"]) == (invoice["supplier"], invoice["order"])
            ]
            records.sort(
                key=lambda record: (
                    record["document"].created_at,
                    record["document"].document_id,
                )
            )
            unique = {}
            for record in records:
                if (
                    record["kind"] != "invoice"
                    or record["document"].file_hash != document.file_hash
                ):
                    unique.setdefault(record["document"].file_hash, record)
            records = sorted(
                [invoice, *unique.values()],
                key=lambda record: (
                    record["reference"],
                    record["document"].document_id,
                ),
            )
            finding = _calculate(invoice, records)
            stable = {
                **finding,
                "rows": [
                    {k: v for k, v in row.items() if k != "document_version"}
                    for row in finding["rows"]
                ],
            }
            fingerprint = hashlib.sha256(json.dumps(stable, sort_keys=True).encode()).hexdigest()
            if not history or fingerprint != history[-1][1]:
                number = history[-1][0] + 1 if history else 1
                finding.update(version=number, created_at=utc_now_iso())
                payload = json.dumps(finding)
                connection.execute(
                    "INSERT INTO findings VALUES (?, ?, ?, ?, ?)",
                    (*key, number, fingerprint, payload),
                )
                history.append((number, fingerprint, payload))
            version = history[-1][0]
        selected = next((json.loads(payload) for n, _, payload in history if n == version), None)
    if selected is None:
        raise ValueError("finding version not found")
    for row in selected["rows"]:
        service.get_document(row["document_id"], tenant)
    decisions = [
        {
            "status": event.message,
            "comment": event.metadata.get("comment", ""),
            "actor": event.actor,
            "timestamp": event.created_at,
        }
        for event in document.audit_events
        if event.metadata.get("procurement_finding_version") == version
    ]
    return {
        **selected,
        "invoice_id": invoice_id,
        "current_version": history[-1][0],
        "versions": [n for n, _, _ in history],
        "decisions": decisions,
        "review_id": document.review_task.review_id if document.review_task else None,
    }
