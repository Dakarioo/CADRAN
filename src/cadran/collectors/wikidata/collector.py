"""Brand and model metadata from Wikidata (CC0), through the official SPARQL endpoint.

Wikidata describes model lines, not commercial references: it enriches the catalogue and never
validates a reference.
"""

from typing import Any

from pydantic import BaseModel, ConfigDict

from cadran.collectors.base import HttpFetcher, MalformedResponseError

SPARQL_URL = "https://query.wikidata.org/sparql"

BRAND_ENTITIES = {
    "Rolex": "Q62288",
    "Omega": "Q659224",
    "Tudor": "Q3541852",
    "Seiko": "Q322601",
    "Tissot": "Q659530",
}

_BRANDS_QUERY = """
SELECT ?brand ?brandLabel ?countryLabel ?inception ?headquartersLabel ?website WHERE {
  VALUES ?brand { %s }
  OPTIONAL { ?brand wdt:P17 ?country }
  OPTIONAL { ?brand wdt:P571 ?inception }
  OPTIONAL { ?brand wdt:P159 ?headquarters }
  OPTIONAL { ?brand wdt:P856 ?website }
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en,fr". }
}
"""

# Museums describe individual watches in Wikidata. Requiring a linked article leaves those pieces
# out and keeps model lines.
_MODELS_QUERY = """
SELECT DISTINCT ?brand ?model ?modelLabel ?modelDescription WHERE {
  VALUES ?brand { %s }
  ?model wdt:P176|wdt:P1716 ?brand .
  ?article schema:about ?model .
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en,fr". }
}
"""


class BrandMetadata(BaseModel):
    model_config = ConfigDict(frozen=True)

    brand: str
    wikidata_id: str
    label: str
    countries: tuple[str, ...]
    inception_year: int | None
    headquarters: tuple[str, ...]
    website: str | None


class ModelMetadata(BaseModel):
    model_config = ConfigDict(frozen=True)

    brand: str
    wikidata_id: str
    label: str
    description: str | None


class WikidataCollector:
    def __init__(self, http: HttpFetcher) -> None:
        self._http = http

    def fetch_brands(self) -> list[BrandMetadata]:
        return parse_brands(self._query(_BRANDS_QUERY))

    def fetch_models(self) -> list[ModelMetadata]:
        return parse_models(self._query(_MODELS_QUERY))

    def _query(self, template: str) -> Any:
        entities = " ".join(f"wd:{entity}" for entity in BRAND_ENTITIES.values())
        return self._http.get_json(
            SPARQL_URL,
            params={"query": template % entities},
            headers={"Accept": "application/sparql-results+json"},
        )


def _rows(payload: Any) -> list[dict[str, str]]:
    try:
        return [{name: cell["value"] for name, cell in binding.items()} for binding in payload["results"]["bindings"]]
    except (KeyError, TypeError, AttributeError) as error:
        raise MalformedResponseError("Wikidata: unexpected SPARQL result structure") from error


def _entity(uri: str) -> str:
    return uri.rsplit("/", 1)[-1]


def parse_brands(payload: Any) -> list[BrandMetadata]:
    """Merge the rows of each brand: a property with several values yields several rows."""
    rows = _rows(payload)
    brands = []
    for brand, entity in BRAND_ENTITIES.items():
        own = [row for row in rows if _entity(row.get("brand", "")) == entity]
        if not own:
            continue
        years = sorted({int(row["inception"][:4]) for row in own if row.get("inception", "")[:4].isdigit()})
        websites = sorted({row["website"] for row in own if "website" in row})
        brands.append(
            BrandMetadata(
                brand=brand,
                wikidata_id=entity,
                label=own[0].get("brandLabel", brand),
                countries=tuple(sorted({row["countryLabel"] for row in own if "countryLabel" in row})),
                # Several founding dates contradict each other: keep none rather than pick one.
                inception_year=years[0] if len(years) == 1 else None,
                headquarters=tuple(sorted({row["headquartersLabel"] for row in own if "headquartersLabel" in row})),
                website=websites[0] if websites else None,
            )
        )
    if not brands:
        raise MalformedResponseError("Wikidata: none of the expected brands was returned")
    return brands


def parse_models(payload: Any) -> list[ModelMetadata]:
    names = {entity: brand for brand, entity in BRAND_ENTITIES.items()}
    models: dict[str, ModelMetadata] = {}
    for row in _rows(payload):
        brand = names.get(_entity(row.get("brand", "")))
        if brand is None or "model" not in row:
            continue
        entity = _entity(row["model"])
        if row.get("modelLabel", entity) == entity:  # no label in the requested languages
            continue
        models[entity] = ModelMetadata(
            brand=brand,
            wikidata_id=entity,
            label=row["modelLabel"],
            description=row.get("modelDescription"),
        )
    return sorted(models.values(), key=lambda model: (model.brand, model.label, model.wikidata_id))
