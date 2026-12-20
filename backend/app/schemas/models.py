from datetime import date
from typing import Literal
from pydantic import BaseModel, Field, PrivateAttr, model_validator

CATEGORIES = ['Invoice', 'Receipt', 'Resume / CV', 'Contract / Legal Document', 'Bank Statement', 'Medical Report', 'Academic Document', 'General Report', 'Other']
class Filters(BaseModel):
    _owner: str | None = PrivateAttr(default=None)
    category: str | None = Field(None, max_length=80)
    name: str | None = Field(None, max_length=200)
    reference: str | None = Field(None, max_length=100)
    date_from: date | None = None
    date_to: date | None = None
    amount_min: float | None = None
    amount_max: float | None = None
    document_ids: list[str] | None = Field(None, max_length=500)
    @model_validator(mode='after')
    def ranges(self):
        if self.category and self.category not in CATEGORIES: raise ValueError('Unknown category')
        if self.date_from and self.date_to and self.date_from > self.date_to: raise ValueError('Date range is reversed')
        if self.amount_min is not None and self.amount_max is not None and self.amount_min > self.amount_max: raise ValueError('Amount range is reversed')
        return self
class SearchRequest(Filters):
    query: str = Field('', max_length=1000)
    mode: Literal['keyword', 'semantic'] = 'keyword'
    page: int = Field(1, ge=1, le=10000)
    page_size: int = Field(12, ge=1, le=100)
class ChatRequest(Filters):
    question: str = Field(min_length=1, max_length=2000)
    conversation_id: str = Field(min_length=1, max_length=100, pattern=r'^[a-zA-Z0-9-]+$')
    operation: Literal['answer', 'count', 'invoice_total'] = 'answer'
class FieldUpdate(BaseModel):
    value: str = Field(min_length=1, max_length=2000)
