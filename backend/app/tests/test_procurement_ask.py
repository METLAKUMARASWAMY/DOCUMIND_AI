from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.services.vision.service_parts.retrieval import RetrievalMixin
from app.tests.auth_helpers import auth_headers


@pytest.fixture(scope="module")
def uploaded_agreement():
    client = TestClient(create_app())
    headers = auth_headers(client)
    response = client.post(
        "/api/v1/documents/upload",
        headers=headers,
        files={
            "files": (
                "agreement.txt",
                b"SUPPLY AGREEMENT\nSupplier: Indigo Parts Limited\n"
                b"Payment Terms: Net 30 days\nPurchase Order Number: PO-8172\n"
                b"Delivery Location: Hyderabad\n",
                "text/plain",
            )
        },
    )
    response.raise_for_status()
    return client, headers, response.json()["data"]["document_ids"]


@pytest.mark.parametrize(
    ("question", "source"),
    [
        ("What are the payment terms?", "Payment Terms: Net 30 days"),
        ("How long does the buyer have to settle the bill?", "Payment Terms: Net 30 days"),
        ("How many days does the purchaser have to pay the invoice?", "Payment Terms: Net 30 days"),
        ("What is the delivery location?", "Delivery Location: Hyderabad"),
        ("Where should the shipment be sent?", "Delivery Location: Hyderabad"),
        ("Where must the goods be delivered?", "Delivery Location: Hyderabad"),
        ("What is the purchase order number?", "Purchase Order Number: PO-8172"),
        ("What is the supplier VAT registration number?", None),
        ("What is the penalty for late payment?", None),
    ],
)
def test_ask_resolves_scoped_business_fields(uploaded_agreement, question, source):
    client, headers, document_ids = uploaded_agreement
    response = client.post(
        "/api/v1/ask",
        headers=headers,
        json={"question": question, "document_ids": document_ids},
    )
    response.raise_for_status()
    answer = response.json()["data"]
    if source is None:
        assert answer["answer_status"] == "not_found"
        assert not answer["citations"]
        return
    assert answer["answer_status"] == "supported"
    assert source.split(": ", 1)[1] in answer["answer"]
    assert [(citation["document_id"], citation["source_text"]) for citation in answer["citations"]] == [
        (document_ids[0], source),
    ]


def test_dense_coverage_does_not_punish_extra_matching_words():
    retrieval = RetrievalMixin()
    retrieval.retrieval_index = SimpleNamespace(embedding=SimpleNamespace(adapter_id="dense-test"))
    question = "payment deadline penalty"
    retained = []
    for passage in ("shipping terms", "payment terms", "payment deadline terms"):
        hit = SimpleNamespace(score=0.90, chunk=SimpleNamespace(text=passage))
        retained.append(bool(retrieval._relevant_semantic_hits(question, [hit])))
    assert retained == [False, False, True]


def test_generator_cannot_support_a_number_with_an_uncited_candidate():
    from app.services.vision.generator_adapters import (
        GroundedGeneratorError,
        validate_grounded_output,
    )

    with pytest.raises(GroundedGeneratorError, match="cited evidence"):
        validate_grounded_output(
            '{"answer":"The amount is INR 200.", "answer_status":"supported",'
            '"citation_ids":["invoice"]}',
            [
                {"id": "invoice", "text": "Invoice amount: INR 100."},
                {"id": "unrelated", "text": "Credit limit: INR 200."},
            ],
        )


def test_invoice_paraphrases_use_the_selected_document(uploaded_agreement):
    client, headers, _ = uploaded_agreement
    upload = client.post(
        "/api/v1/documents/upload",
        headers=headers,
        files={
            "files": (
                "invoice.txt",
                "Invoice INV-4520\nSupplier: Cedar Components\n"
                "Payment Terms: Net 45 days\nDelivery Location: Zürich\n".encode(),
                "text/plain",
            )
        },
    )
    upload.raise_for_status()
    selected_ids = upload.json()["data"]["document_ids"]
    for question, value in (
        ("How many days do we have to pay?", "Net 45 days"),
        ("Where must the order be shipped?", "Zürich"),
    ):
        result = client.post(
            "/api/v1/ask",
            headers=headers,
            json={"question": question, "document_ids": selected_ids},
        )
        result.raise_for_status()
        answer = result.json()["data"]
        assert answer["answer_status"] == "supported"
        assert value in answer["answer"]
        assert {citation["document_id"] for citation in answer["citations"]} == set(selected_ids)
