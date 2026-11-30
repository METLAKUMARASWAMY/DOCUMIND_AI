from pathlib import Path
from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import create_app
from app.models.schemas import SignupRequest, UserRole
from app.services.auth import auth_service

FIXTURES = Path(__file__).resolve().parents[3] / "demo_data" / "procurement"


def test_case_versions_review_and_supplier_isolation():
    client = TestClient(create_app())

    def isolated_user(role):
        identity = uuid4().hex
        email = f"{identity}@documind.test"
        password = f"Test-{uuid4().hex}-Aa1!"
        auth_service.create_bootstrap_user(
            SignupRequest(
                name="Procurement test",
                email=email,
                password=password,
                organisation_name=identity,
                role=role,
            )
        )
        response = client.post("/api/v1/auth/login", json={"email": email, "password": password})
        assert response.status_code == 200
        return {"Authorization": "Bearer " + response.json()["data"]["access_token"]}

    headers = isolated_user(UserRole.reviewer)
    paths = sorted(FIXTURES.glob("*.txt"))

    def upload(path, content=None):
        response = client.post(
            "/api/v1/documents/upload",
            headers=headers,
            files={"files": (path.name, content or path.read_bytes(), "text/plain")},
        )
        assert response.status_code == 200
        return response.json()["data"]["document_ids"][0]

    order, invoice = [upload(path) for path in paths[:2]]
    url = f"/api/v1/procurement/{invoice}"

    def finding(suffix=""):
        response = client.get(url + suffix, headers=headers)
        assert response.status_code == 200, response.text
        return response.json()["data"]

    missing = finding()
    assert missing["state"] == "needs_review"
    assert missing["received"] is None
    receipt_a, receipt_b = [upload(path) for path in paths[2:4]]
    upload(
        paths[3],
        paths[3]
        .read_bytes()
        .replace(b"SUP-174", b"SUP-175")
        .replace(b"Indigo Parts Limited", b"Indigo Part Limited"),
    )
    opened = finding()
    assert (opened["ordered"], opened["billed"], opened["received"], opened["excess"]) == (
        "100",
        "100",
        "80",
        "20",
    )
    assert opened["exposure"] == "20,000.00"
    assert {row["document_id"] for row in opened["rows"]} == {order, invoice, receipt_a, receipt_b}
    assert all(row["bounding_boxes"] and row["document_version"] for row in opened["rows"])
    ask = client.post(
        "/api/v1/ask",
        headers=headers,
        json={"question": "Why was this invoice flagged?", "document_id": invoice},
    ).json()["data"]
    assert ask["procurement_case"] == {"invoice_id": invoice, "version": opened["version"]}
    assert len(ask["citations"]) == 4
    review_url = f"/api/v1/reviews/{opened['review_id']}"
    decision = client.post(
        review_url + "/reject",
        headers=headers,
        json={
            "decision": "REJECTED",
            "comment": "Pending receipt evidence.",
            "procurement_finding_version": opened["version"],
        },
    )
    assert decision.status_code == 200, decision.text
    assert finding()["version"] == opened["version"]
    upload(paths[4])
    latest = finding()
    assert latest["version"] == opened["version"] + 1
    assert latest["state"] == "cleared" and latest["received"] == "100"
    upload(paths[4])
    assert finding()["version"] == latest["version"]
    assert finding()["received"] == "100"
    historical = finding(f"?version={opened['version']}")
    assert historical["rows"] == opened["rows"]
    assert historical["decisions"][0]["comment"] == "Pending receipt evidence."
    other = isolated_user(UserRole.viewer)
    assert client.get(url, headers=other).status_code == 404
    assert client.get(url + f"?version={opened['version']}", headers=other).status_code == 404
    source_url = f"/api/v1/documents/{receipt_a}/pages/1/image"
    assert client.get(source_url, headers=other).status_code == 404

    def second(path, quantity):
        content = (
            path.read_text()
            .replace("SUP-174", "SUP-175")
            .replace("Indigo Parts", "Indigo Part")
            .replace("PO-8172", "PO-9123")
            .replace("INV-8172", "INV-9123")
        )
        content = content.replace(
            "Quantity: 100" if path in paths[:2] else "Quantity: 40",
            f"Quantity: {quantity}",
        ).replace("INR 1000", "INR 250")
        return upload(path, content.encode())

    second(paths[0], 60)
    second_invoice = second(paths[1], 50)
    second(paths[2], 35)
    response = client.get(f"/api/v1/procurement/{second_invoice}", headers=headers)
    assert response.status_code == 200
    second_case = response.json()["data"]
    assert (second_case["ordered"], second_case["billed"], second_case["received"]) == (
        "60",
        "50",
        "35",
    )
    assert second_case["exposure"] == "3,750.00"
    assert len(second_case["rows"]) == 3
    assert finding()["received"] == "100"
