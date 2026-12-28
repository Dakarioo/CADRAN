"""eBay Browse API connector.

The connector is complete but stays closed until three independent conditions are met: the contract
``data/contracts/ebay.json`` is granted, production credentials exist, and
``CADRAN_EBAY_USAGE_APPROVED`` confirms that eBay approved the use in writing. The API licence
forbids modelling prices from eBay content, which is central to CADRAN: see
``docs/data_sources/PHASE_02_SOURCE_RESEARCH.md``.
"""

import logging
from collections.abc import Iterable
from datetime import UTC

from pydantic import SecretStr, ValidationError

from cadran.collectors.base import (
    HttpFetcher,
    MalformedResponseError,
    QuotaExhaustedError,
    SourceNotConfiguredError,
    parse_json,
)
from cadran.collectors.ebay.schemas import ItemSummary, SearchPage, TokenResponse
from cadran.models import CollectedListings, PriceType, RawListing, RejectedRecord
from cadran.utils.clock import Clock, utc_now

logger = logging.getLogger(__name__)

HOSTS = {"production": "https://api.ebay.com", "sandbox": "https://api.sandbox.ebay.com"}
SCOPE = "https://api.ebay.com/oauth/api_scope"
WRISTWATCHES_CATEGORY = "31387"
PAGE_SIZE = 200


class EbayCollector:
    def __init__(
        self,
        http: HttpFetcher,
        *,
        client_id: SecretStr | None,
        client_secret: SecretStr | None,
        usage_approved: bool,
        environment: str = "production",
        marketplace: str = "EBAY_FR",
        max_pages: int = 2,
        clock: Clock = utc_now,
    ) -> None:
        if client_id is None or client_secret is None:
            raise SourceNotConfiguredError("CADRAN_EBAY_CLIENT_ID and CADRAN_EBAY_CLIENT_SECRET are not set")
        if environment == "production" and not usage_approved:
            raise SourceNotConfiguredError(
                "CADRAN_EBAY_USAGE_APPROVED is false: written approval from eBay is required first"
            )
        self._http = http
        self._credentials = (client_id, client_secret)
        self._host = HOSTS[environment]
        self._marketplace = marketplace
        self._max_pages = max_pages
        self._clock = clock
        self._token: str | None = None

    def fetch(self, queries: Iterable[str]) -> CollectedListings:
        """Search each query. When the quota runs out, keep what was collected and say so."""
        listings: dict[str, RawListing] = {}
        rejected: list[RejectedRecord] = []
        truncated = False
        for query in queries:
            try:
                truncated |= self._search(query, listings, rejected)
            except QuotaExhaustedError:
                if not listings:
                    raise
                logger.warning("quota_exhausted", extra={"source": "ebay", "kept": len(listings)})
                truncated = True
                break
        return CollectedListings(
            listings=tuple(listings.values()),
            rejected=tuple(rejected),
            fetched_at=self._clock(),
            truncated=truncated,
        )

    def _search(self, query: str, listings: dict[str, RawListing], rejected: list[RejectedRecord]) -> bool:
        """Follow the pages of one query; return True when results were left behind."""
        for page_number in range(self._max_pages):
            payload = self._http.get_json(
                f"{self._host}/buy/browse/v1/item_summary/search",
                params={
                    "q": query,
                    "category_ids": WRISTWATCHES_CATEGORY,
                    "limit": PAGE_SIZE,
                    "offset": page_number * PAGE_SIZE,
                },
                headers={
                    "Authorization": f"Bearer {self._access_token()}",
                    "X-EBAY-C-MARKETPLACE-ID": self._marketplace,
                },
            )
            try:
                page = SearchPage.model_validate(payload)
            except ValidationError as error:
                raise MalformedResponseError("eBay: unexpected search response structure") from error
            for item in page.item_summaries:
                try:
                    listing = to_raw_listing(ItemSummary.model_validate(item))
                except ValidationError as error:
                    identifier = item.get("itemId")
                    fields = ", ".join(sorted({str(detail["loc"][0]) for detail in error.errors()}))
                    rejected.append(
                        RejectedRecord(
                            external_id=str(identifier) if identifier else None,
                            reason=f"invalid fields: {fields}",
                        )
                    )
                    continue
                listings[listing.external_id] = listing
            if page.next is None:
                return False
        return True

    def _access_token(self) -> str:
        if self._token is None:
            client_id, client_secret = self._credentials
            response = self._http.request(
                "POST",
                f"{self._host}/identity/v1/oauth2/token",
                data={"grant_type": "client_credentials", "scope": SCOPE},
                auth=(client_id.get_secret_value(), client_secret.get_secret_value()),
            )
            try:
                self._token = TokenResponse.model_validate(parse_json(response)).access_token
            except ValidationError:
                # The payload may hold a token: the original error is not chained on purpose.
                raise MalformedResponseError("eBay: unexpected token response structure") from None
        return self._token


def to_raw_listing(item: ItemSummary) -> RawListing:
    is_auction = "AUCTION" in item.buying_options and "FIXED_PRICE" not in item.buying_options
    price = (item.current_bid_price or item.price) if is_auction else item.price
    created = item.item_creation_date
    if created is not None and created.tzinfo is None:
        created = created.replace(tzinfo=UTC)  # the API documents UTC timestamps
    return RawListing(
        external_id=item.item_id,
        title=item.title,
        url=item.item_web_url,
        price_text=price.value if price else None,
        currency_text=price.currency if price else None,
        price_type=PriceType.CURRENT_BID if is_auction else PriceType.ASKING,
        condition_text=item.condition,
        country=item.item_location.country if item.item_location else None,
        listed_at=created,
        category_text=" / ".join(name.category_name for name in item.categories if name.category_name) or None,
    )
