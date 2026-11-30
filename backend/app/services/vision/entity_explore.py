"""Collection exploration from tenant-authorized procurement identity evidence."""

from collections import Counter, defaultdict
from collections.abc import Iterable

from app.models.vision import VisionDocumentRecord
from app.services.vision.procurement import procurement_record

BACKEND = "local-vision-identifier-projection"
PAGE_SIZE = 12


def explore_suppliers(
    documents: Iterable[VisionDocumentRecord],
    query: str,
    supplier: str | None,
    order: str | None,
    page: int,
) -> dict:
    suppliers = defaultdict(list)
    seen = set()
    # This input is already scoped by Vision's document service. Derive every label,
    # count, and evidence card here, before any response is assembled.
    for document in sorted(documents, key=lambda item: (item.created_at, item.document_id)):
        record = procurement_record(document)
        if record and document.file_hash not in seen:
            suppliers[record["supplier"]].append(record)
            seen.add(document.file_hash)

    def identity(identifier, records):
        names = Counter(record["supplier_name"] for record in records)
        aliases = sorted(names, key=lambda name: (-names[name], name.casefold(), name))
        return {
            "id": identifier,
            "name": aliases[0],
            "aliases": aliases,
            "order_count": len({record["order"] for record in records}),
        }

    offset = (page - 1) * PAGE_SIZE
    if supplier is None:
        needle = query.strip().casefold()
        matches = [
            identity(identifier, records)
            for identifier, records in sorted(suppliers.items())
            if needle
            and (
                needle in identifier.casefold()
                or any(needle in record["supplier_name"].casefold() for record in records)
            )
        ]
        return {
            "backend": BACKEND,
            "total": len(matches),
            "suppliers": matches[offset : offset + PAGE_SIZE],
        }

    records = suppliers.get(supplier)
    if not records:
        raise ValueError("Supplier not found")
    orders = defaultdict(list)
    for record in records:
        orders[record["order"]].append(record)
    summary = identity(supplier, records)
    if order is None:
        branches = [
            {"reference": reference, "document_count": len(branch)}
            for reference, branch in sorted(orders.items())
        ]
        return {
            "backend": BACKEND,
            "supplier": summary,
            "total": len(branches),
            "orders": branches[offset : offset + PAGE_SIZE],
        }

    branch = orders.get(order)
    if not branch:
        raise ValueError("Order not found")
    edges = [
        {
            "document_id": record["document"].document_id,
            "reference": record["reference"],
            "kind": record["kind"],
            "observed_name": record["supplier_name"],
            "evidence": [
                record["identity_sources"][key] for key in ("supplier id", "purchase order number")
            ],
        }
        for record in sorted(
            branch,
            key=lambda value: (
                {"order": 0, "invoice": 1, "receipt": 2}[value["kind"]],
                value["reference"],
                value["document"].document_id,
            ),
        )
    ]
    return {
        "backend": BACKEND,
        "supplier": summary,
        "order": order,
        "total": len(edges),
        "edges": edges[offset : offset + PAGE_SIZE],
    }
