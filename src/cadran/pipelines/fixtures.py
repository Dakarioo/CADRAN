"""Offline mode: the real connectors run against synthetic answers stored on disk.

Everything written in this mode goes to its own directory, so that synthetic records can never
reach the real database, the real enrichment file or the real reports.
"""

import json
from pathlib import Path

import httpx
from pydantic import AwareDatetime, BaseModel, ConfigDict, SecretStr

from cadran.config.settings import Settings


class FixtureError(Exception):
    pass


class FixtureManifest(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    synthetic: bool
    description: str
    clock: AwareDatetime


def load_manifest(directory: Path) -> FixtureManifest:
    try:
        manifest = FixtureManifest.model_validate_json((directory / "manifest.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise FixtureError(f"{directory.name}: missing or invalid manifest.json") from error
    if not manifest.synthetic:
        raise FixtureError("a fixture directory must declare itself synthetic")
    return manifest


def fixture_settings(settings: Settings, directory: Path, output: Path) -> Settings:
    """Same configuration, with every output redirected and placeholder credentials."""
    return settings.model_copy(
        update={
            "database_url": f"sqlite:///{(output / 'synthetic.db').as_posix()}",
            "contracts_dir": directory / "contracts",
            "enrichment_dir": output / "enrichment",
            "exports_dir": output / "public",
            "backups_dir": output / "backups",
            "runs_dir": output / "runs",
            "inbox_dir": directory / "inbox",
            "http_min_interval_s": 0.0,
            "ebay_client_id": SecretStr("synthetic-client"),
            "ebay_client_secret": SecretStr("synthetic-secret"),
            "ebay_usage_approved": True,
            "ebay_environment": "production",
        }
    )


def fixture_transport(directory: Path) -> httpx.MockTransport:
    searches: dict[str, object] = json.loads((directory / "ebay_search.json").read_text(encoding="utf-8"))

    def answer(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if request.url.host == "huggingface.co":
            medians = directory / "medians"
            if path.endswith("/tree/main"):
                return httpx.Response(
                    200, json=[{"type": "directory", "path": item.name} for item in medians.iterdir()]
                )
            return _file(medians / "/".join(path.rsplit("/", 2)[-2:]))
        if path.endswith((".xml", ".csv")):
            return _file(directory / path.rsplit("/", 1)[-1])
        if request.url.host == "query.wikidata.org":
            is_models = "?model" in request.url.params["query"]
            return _file(directory / ("wikidata_models.json" if is_models else "wikidata_brands.json"))
        if path.endswith("/oauth2/token"):
            return httpx.Response(200, json={"access_token": "synthetic-token", "expires_in": 7200})
        if path.endswith("/item_summary/search"):
            page = searches.get(request.url.params["q"], {"total": 0, "itemSummaries": []})
            return httpx.Response(200, json=page)
        return httpx.Response(404)

    return httpx.MockTransport(answer)


def _file(path: Path) -> httpx.Response:
    return httpx.Response(200, content=path.read_bytes()) if path.exists() else httpx.Response(404)
