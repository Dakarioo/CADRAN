import json
from collections import Counter
from pathlib import Path

import pytest

from cadran.catalog.models import Catalog, CatalogError, VerificationMethod, load_catalog
from cadran.config.settings import PROJECT_ROOT
from cadran.normalization.reference import reference_key

OFFICIAL_HOSTS: dict[str, str | tuple[str, ...]] = {
    "Rolex": "rolex.com",
    "Omega": "omegawatches.com",
    "Tudor": "tudorwatch.com",
    "Seiko": "seikowatches.com",
    "Tissot": "tissotwatches.com",
    "Certina": "certina.com",
    "Citizen": "citizenwatch.eu",
    "Timex": "timex.com",
    "LIP": "lip.fr",
    "Laco": "laco.de",
    "Orient": ("orient-watch.com", "orientwatch.co.uk"),
    "Hamilton": "hamiltonwatch.com",
}


def test_the_verified_catalogue_covers_twelve_brands(catalog: Catalog) -> None:
    counts = Counter(watch.brand for watch in catalog.watches)
    assert set(counts) == set(OFFICIAL_HOSTS)
    assert len(catalog.watches) >= 565
    assert min(counts.values()) >= 4


def test_every_reference_quotes_its_manufacturer(catalog: Catalog) -> None:
    for watch in catalog.watches:
        host = watch.source_url.host
        assert host is not None
        assert host.endswith(OFFICIAL_HOSTS[watch.brand]), watch.watch_id


def test_only_sites_open_to_automated_clients_are_declared_as_read_directly(catalog: Catalog) -> None:
    direct = {w.brand for w in catalog.watches if w.verification_method is VerificationMethod.OFFICIAL_PAGE}
    assert direct == set(OFFICIAL_HOSTS) - {"Rolex", "Omega", "Tudor"}


def test_every_reference_added_since_phase_03_has_its_stored_evidence(catalog: Catalog) -> None:
    confirmed = {
        (evidence["brand"], reference_key(evidence["brand"], evidence["published_reference"]), evidence["url"])
        for path in PROJECT_ROOT.glob("reports/phase_0[35]/evidence/*.jsonl")
        for evidence in map(json.loads, path.read_text(encoding="utf-8").splitlines())
        if evidence["confirmed"]
    }
    proven = [w for w in catalog.watches if (w.brand, w.reference_key, str(w.source_url)) in confirmed]
    # The first 53 references were checked by hand in Phase 01.
    assert len(catalog.watches) - len(proven) <= 53


def _write(path: Path, **changes: object) -> Path:
    watch = {
        "watch_id": "rolex-124060",
        "brand": "Rolex",
        "collection": "Submariner",
        "model": "Submariner",
        "reference_number": "124060",
        "display_name": "Rolex Submariner 124060",
        "movement_type": None,
        "case_material": None,
        "case_diameter_mm": None,
        "water_resistance_m": None,
        "release_year": None,
        "discontinued_year": None,
        "source_url": "https://example.invalid/124060",
        "source_verified_at": "2026-01-01",
        "verification_method": "official_page",
        "as_published": {"reference": "m124060-0001", "name": "Submariner"},
    }
    copies = changes.pop("copies", 1)
    path.write_text(json.dumps({"schema_version": 1, "watches": [{**watch, **changes}] * int(str(copies))}))
    return path


def test_unknown_characteristics_may_stay_null(tmp_path: Path) -> None:
    assert load_catalog(_write(tmp_path / "c.json")).watches[0].case_diameter_mm is None


@pytest.mark.parametrize(
    "changes",
    [
        {"copies": 2},
        {"watch_id": "rolex-999999"},
        {"as_published": {"reference": "126610LN", "name": "Submariner"}},
        {"case_diameter_mm": 400},
        {"release_year": 2020, "discontinued_year": 2010},
        {"movement_type": "perpetual"},
        {"unexpected": True},
    ],
)
def test_invalid_catalogues_are_refused(tmp_path: Path, changes: dict[str, object]) -> None:
    with pytest.raises(CatalogError):
        load_catalog(_write(tmp_path / "c.json", **changes))


def test_a_missing_catalogue_is_explained(tmp_path: Path) -> None:
    with pytest.raises(CatalogError, match="not readable"):
        load_catalog(tmp_path / "absent.json")
