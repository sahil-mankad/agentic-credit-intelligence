"""Tests for reproducible synthetic fixture generation."""

from src.data_gen.generator import generate_dataset
from src.domain.models import ScenarioName


def test_same_seed_produces_same_fixture_manifest_and_values() -> None:
    first = generate_dataset(seed=7, borrower_count=2, periods=3)
    second = generate_dataset(seed=7, borrower_count=2, periods=3)

    assert first.manifest == second.manifest
    assert first.statements == second.statements
    assert first.documents[0].text == second.documents[0].text
    assert first.documents[0].pdf_bytes.startswith(b"%PDF")


def test_covenant_breach_scenario_is_labeled_and_has_pdf_documents() -> None:
    dataset = generate_dataset(
        seed=11,
        borrower_count=1,
        periods=3,
        scenario=ScenarioName.COVENANT_BREACH,
    )

    assert dataset.manifest.expected_labels["BRW-0001"] == ("covenant_breach",)
    assert len(dataset.documents) == 4
    assert all(document.pdf_bytes.startswith(b"%PDF") for document in dataset.documents)
