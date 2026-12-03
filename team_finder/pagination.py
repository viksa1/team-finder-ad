from django.core.paginator import Paginator

DEFAULT_PAGE_NUMBER = 1


def get_page(queryset, page_number, per_page):
    return Paginator(queryset, per_page).get_page(page_number)
