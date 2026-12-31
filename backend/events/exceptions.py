from rest_framework import status
from rest_framework.exceptions import APIException


class EventError(APIException):
    """A rule was broken. DRF turns this into a JSON response."""
    status_code = status.HTTP_409_CONFLICT
    default_detail = "This is not possible for this event."
    default_code = "event_error"


class EventLimitError(EventError):
    status_code = status.HTTP_403_FORBIDDEN
    default_detail = "You have reached your event limit."
    default_code = "event_limit"


class EventClosedError(EventError):
    default_detail = "This event is not open for guests."
    default_code = "event_closed"


class EventFullError(EventError):
    default_detail = "This event is full."
    default_code = "event_full"


class EventNotFullError(EventError):
    default_detail = "There are free places. Please join instead."
    default_code = "event_not_full"


class AlreadyCheckedInError(EventError):
    default_detail = "This ticket was already used."
    default_code = "already_checked_in"


class InvalidTicketError(EventError):
    status_code = status.HTTP_404_NOT_FOUND
    default_detail = "This ticket is not valid for this event."
    default_code = "invalid_ticket"


class TicketNotSentError(EventError):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_detail = "We could not send your ticket. Please try again shortly."
    default_code = "ticket_not_sent"


class InvalidOrderError(EventError):
    status_code = status.HTTP_404_NOT_FOUND
    default_detail = "This link is not valid or has expired. Please order again."
    default_code = "invalid_order"


class TooManyTicketsError(EventError):
    default_detail = "One email address can have at most 10 tickets for an event."
    default_code = "too_many_tickets"


class InvalidPriceError(EventError):
    status_code = status.HTTP_400_BAD_REQUEST
    default_code = "invalid_price"
