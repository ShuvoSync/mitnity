"""What a ticket may cost."""

from django.conf import settings

from events.exceptions import InvalidPriceError
from events.models import Currency

# Lower prices would be refused by the payment company or eaten by its fee.
MIN_PRICE = {
    Currency.AED: 5,
    Currency.BDT: 100,
    Currency.CAD: 1,
    Currency.EUR: 1,
    Currency.GBP: 1,
    Currency.INR: 100,
    Currency.PKR: 300,
    Currency.USD: 1,
}


def check_price(price, currency):
    if not price:
        return
    if not settings.FEATURES["payments"]:
        raise InvalidPriceError("Paid tickets are not available yet.")
    if not currency:
        raise InvalidPriceError("Set the currency of the event first.")
    if price < MIN_PRICE[currency]:
        raise InvalidPriceError(f"The lowest price is {MIN_PRICE[currency]} {currency}.")
