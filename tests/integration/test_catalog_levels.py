"""Two levels of catalogue, coverage and cross-source comparison, on invented product files."""

import json

import httpx
import pytest
from pydantic import ValidationError
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from cadran.analytics.comparison import Verdict, compare_new_watches, summary
from cadran.analytics.coverage import coverage_snapshot, identities_by_source, overlaps, source_coverage
from cadran.catalog.candidates import Candidate, CandidateCatalog, extract_candidates, load_candidates
from cadran.catalog.models import Catalog
from cadran.config.settings import PROJECT_ROOT
from cadran.contracts.models import SourceContract
from cadran.contracts.registry import ContractRegistry
from cadran.storage.schema import ListingRow
from tests.conftest import NOW
from tests.integration.conftest import Harness

TODAY = NOW.date()
# Valid check digits, invented products.
GTIN_1, GTIN_2, GTIN_3 = "2000000000015", "2000000000022", "2000000000039"
LIST_PRICES = f"""marque;modele;collection;reference;ean;style;diametre_mm;prix_public_eur;prix_public_verifie;fiche
Casio;Un;Vintage;X100W-1;{GTIN_1};digital;33,2;100;2026-01-14;https://example.invalid/1
Casio;Deux;Vintage;X200W-1;{GTIN_2};digital;33;200;2026-01-14;https://example.invalid/2
Casio;Trois;Vintage;X300W-1;;digital;30;300;2026-01-14;https://example.invalid/3
Casio;Quatre;Vintage;X400W-1;;digital;;;;https://example.invalid/4
Citizen;Tsuyosa;Tsuyosa;NJ0150-81E;;casual;40;299;2026-01-14;https://example.invalid/5
Festina;Hors cible;;F1;;casual;40;50;2026-01-14;https://example.invalid/6
"""
OFFERS = f"""reference,ean_gtin13,marque,titre,diametre_cadran_mm,prix_public_ttc_eur,prix_promo_ttc_eur,url_fiche
X100W-1EF,{GTIN_1},Casio,Montre Casio X100W-1EF,33.0,100,80.00,https://example.invalid/a
X200W-1EF,{GTIN_3},Casio,Montre Casio X200W-1EF,33.0,200,150.00,https://example.invalid/b
X300W-1EF,,Casio,Montre Casio X300W-1EF,34.0,300,250.00,https://example.invalid/c
X500W-1EF,{GTIN_3},Casio,Montre Casio X500W-1EF,34.0,300,250.00,https://example.invalid/d
NJ0150-81E,,Citizen,Montre Citizen NJ0150-81E,40.0,299,223.80,https://example.invalid/e
295-5100,,Citizen,Batterie Citizen 295-5100,,24.60,,https://example.invalid/f
"""


@pytest.fixture
def two_files(harness: Harness) -> Harness:
    files = {"/mywatchprices.csv": LIST_PRICES, "/galerie_des_montres.csv": OFFERS}

    def answer(request: httpx.Request) -> httpx.Response | None:
        text = files.get(request.url.path)
        return httpx.Response(200, text=text) if text else None

    harness.run(answer)
    return harness


def altered(contracts: ContractRegistry, code: str, **changes: object) -> ContractRegistry:
    return contracts.including(SourceContract.model_validate(contracts[code].model_dump() | changes))


# --- Candidates


def test_candidates_are_leads_with_named_reasons(
    two_files: Harness, contracts: ContractRegistry, catalog: Catalog
) -> None:
    with Session(two_files.engine) as session:
        extracted = extract_candidates(session, contracts, catalog.watches, TODAY)
    found = {candidate.candidate_id: candidate for candidate in extracted.candidates}
    # NJ0150-81E is already verified, Festina is not a target, a battery is not a watch, a lot is not a product file.
    assert set(found) == {f"casio-x{n}00w1" for n in range(1, 6)}
    sure = found["casio-x100w1"]
    assert (sure.confidence, sure.conflicts) == (0.95, ())
    assert set(sure.reasons) == {
        "second_source",
        "same_gtin_in_two_sources",
        "valid_gtin",
        "diameters_agree",
        "reference_shape",
    }
    assert {source.published_reference for source in sure.sources} == {"X100W-1", "X100W-1EF"}
    assert found["casio-x200w1"].conflicts == ("gtin_differs", "gtin_shared_with_another_reference")
    assert found["casio-x300w1"].conflicts == ("diameters_differ",)
    assert found["casio-x400w1"].confidence == 0.5
    assert max(candidate.confidence for candidate in extracted.candidates) < 1
    assert len(extracted.attributions) == 2


def test_candidates_come_only_from_files_that_may_be_redistributed(
    two_files: Harness, contracts: ContractRegistry, catalog: Catalog
) -> None:
    closed = altered(contracts, "galerie_des_montres", redistribution_allowed="denied")
    with Session(two_files.engine) as session:
        extracted = extract_candidates(session, closed, catalog.watches, TODAY)
    assert {source.source_id for candidate in extracted.candidates for source in candidate.sources} == {"mywatchprices"}


def test_a_score_cannot_be_edited_by_hand() -> None:
    text = (PROJECT_ROOT / "data" / "catalog" / "candidates.json").read_text(encoding="utf-8")
    candidate = json.loads(text)["candidates"][0]
    Candidate.model_validate(candidate)
    for changes in ({"confidence": 0.95 if candidate["confidence"] != 0.95 else 0.9}, {"candidate_id": "casio-other"}):
        with pytest.raises(ValidationError):
            Candidate.model_validate(candidate | changes)


def test_the_published_candidates_never_overlap_the_verified_level(catalog: Catalog) -> None:
    candidates = load_candidates(PROJECT_ROOT / "data" / "catalog" / "candidates.json")
    assert isinstance(candidates, CandidateCatalog)
    assert candidates.level == "candidate"
    assert "en attente de vérification" in candidates.warning
    identifiers = [candidate.candidate_id for candidate in candidates.candidates]
    assert len(identifiers) == len(set(identifiers))
    assert not set(identifiers) & {watch.watch_id for watch in catalog.watches}


# --- Coverage


def test_coverage_counts_watches_and_not_accessories(two_files: Harness) -> None:
    with Session(two_files.engine) as session:
        rows = {row.source_id: row for row in source_coverage(session)}
        identities = identities_by_source(session, ["mywatchprices", "galerie_des_montres"])
        counts = coverage_snapshot(session)
    offers = rows["galerie_des_montres"]
    assert (offers.listings, offers.watches, offers.brands, offers.references, offers.priced) == (6, 5, 2, 5, 5)
    prices = rows["mywatchprices"]
    assert (prices.references, prices.priced, prices.filled["gtin"]) == (6, 5, round(2 / 6, 4))
    (shared,) = overlaps(identities)
    assert (shared.brands, shared.references) == (2, 4)  # the market suffix of Casio does not hide them
    assert counts["references_in_several_sources"] == 4


# --- Comparison


def test_a_gap_is_given_only_when_the_watch_is_the_same(two_files: Harness) -> None:
    with Session(two_files.engine) as session:
        compared = compare_new_watches(session, ["mywatchprices", "galerie_des_montres"], TODAY, 45)
        # The asking price of a pre-owned watch never enters, even when the source is allowed.
        everything = compare_new_watches(
            session, ["mywatchprices", "galerie_des_montres", "ebay", "partner-synthetic"], TODAY, 45
        )
    assert everything == compared
    verdicts = {item.reference: (item.verdict, item.gap_ratio) for item in compared}
    assert {key: (verdict, None if gap is None else float(gap)) for key, (verdict, gap) in verdicts.items()} == {
        "X100W-1": (Verdict.COMPARABLE, -0.2),
        "X200W-1": (Verdict.GTIN_CONFLICT, None),
        "X300W-1": (Verdict.DIAMETER_CONFLICT, None),
        "NJ0150-81E": (Verdict.COMPARABLE, -0.2515),
    }
    assert summary(compared, 5) == {("mywatchprices", "galerie_des_montres"): {"references": 2}}
    assert float(summary(compared, 2)["mywatchprices", "galerie_des_montres"]["median_gap_ratio"]) == -0.2258


def test_an_old_or_withdrawn_price_is_not_compared(two_files: Harness) -> None:
    with Session(two_files.engine) as session:
        assert compare_new_watches(session, ["mywatchprices", "galerie_des_montres"], TODAY.replace(month=6), 45) == []
        session.execute(update(ListingRow).values(state="missing").where(ListingRow.reference_key == "X100W1"))
        compared = compare_new_watches(session, ["mywatchprices", "galerie_des_montres"], TODAY, 45)
        assert "X100W-1" not in {item.reference for item in compared}
        assert session.scalar(select(ListingRow.id).where(ListingRow.reference_key == "X100W1")) is not None
