from enum import Enum
from typing import TypeVar

from pydantic import BaseModel, Field
from sqlalchemy import Select, asc, desc, or_

ModelT = TypeVar("ModelT")


class SortOrder(str, Enum):
    ASC = "asc"
    DESC = "desc"


class FilterSortParams(BaseModel):
    search: str | None = Field(default=None, min_length=1, max_length=100)
    sort_by: str | None = Field(default=None)
    sort_order: SortOrder = Field(default=SortOrder.DESC)


def apply_search_and_sort(
    query: Select[tuple[ModelT]],
    model: type[ModelT],
    params: FilterSortParams,
    searchable_fields: tuple[str, ...] = (),
    allowed_sort_fields: tuple[str, ...] = (),
) -> Select[tuple[ModelT]]:
    """Apply case-insensitive search and safe column sorting to a select query."""
    if params.search and searchable_fields:
        pattern = f"%{params.search.strip()}%"
        conditions = [
            getattr(model, field_name).ilike(pattern)
            for field_name in searchable_fields
            if hasattr(model, field_name)
        ]
        if conditions:
            query = query.where(or_(*conditions))

    if params.sort_by and params.sort_by in allowed_sort_fields:
        column = getattr(model, params.sort_by, None)
        if column is not None:
            order_fn = asc if params.sort_order == SortOrder.ASC else desc
            query = query.order_by(order_fn(column))

    return query