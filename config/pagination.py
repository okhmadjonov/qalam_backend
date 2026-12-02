from rest_framework.pagination import PageNumberPagination


class StandardPagination(PageNumberPagination):
    """?page=2&page_size=20 ko'rinishida ishlaydi (page_size 100 dan oshmaydi)"""

    page_size = 12
    page_size_query_param = "page_size"
    max_page_size = 100
