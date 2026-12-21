"""How a list is read a page at a time (§ The API contract).

By cursor, not by page number: the lists here grow while they are being read,
and an offset makes a row appear twice or disappear when something is written
during the scroll. The price is having no total count, which nothing here needs.
"""

from rest_framework import pagination


class CursorPagination(pagination.CursorPagination):
    """The one pagination every list uses, ordered by what each list declares.

    A list subclasses this and sets ``ordering`` to a field that is unique, or
    close to it, because the cursor is a position in that ordering. DRF's
    default, ``-created``, names a field no model here has, so a list that
    forgot to choose fails on its first request — which its tests make.
    The client cannot choose the page size, which keeps the cost of one request
    something the server decided.
    """

    page_size = 50
