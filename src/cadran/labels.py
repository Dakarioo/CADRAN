"""French wording of the values shown to people. A price is never shown without its nature."""

from cadran.models import PriceType

PRICE_TYPES = {
    PriceType.ASKING: "prix demandé par un vendeur",
    PriceType.CURRENT_BID: "enchère en cours",
    PriceType.RETAIL_LIST: "prix public conseillé par la marque, montre neuve",
    PriceType.RETAIL_OFFER: "prix affiché par un commerçant, montre neuve",
    PriceType.AUCTION_ESTIMATE: "estimation avant enchère",
    PriceType.STARTING_PRICE: "mise à prix",
    PriceType.HAMMER: "prix marteau, frais non compris",
    PriceType.HAMMER_WITH_FEES: "prix adjugé, frais compris",
    PriceType.AUCTION_RESULT: "résultat d'enchère, frais non précisés par la source",
    PriceType.SOLD: "prix de vente confirmé par la source",
    PriceType.PROVIDER_ESTIMATE: "estimation d'un fournisseur",
}
