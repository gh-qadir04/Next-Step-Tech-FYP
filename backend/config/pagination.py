"""Pagination that honours ?page_size= (max 100), so Kanban/search can
load more than the default 10 rows. The v2 settings key
PAGE_SIZE_QUERY_PARAM was not a real DRF setting and was ignored."""
from rest_framework.pagination import PageNumberPagination


class StandardPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = "page_size"
    max_page_size = 100
