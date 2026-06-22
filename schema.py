from pydantic import BaseModel,Field,field_validator
from typing import Optional


def clean_no(v)->float|None:
    if v is None or isinstance(v,(int,float)):
        return v
    cleaned = str(v).replace(',','').replace('$','')
    try:
        return float(cleaned)
    except ValueError:
        return None

class LineItem(BaseModel):
    name: str = Field(description="Item Name")
    quantity : Optional[float] = Field(default=None,description="item quantity")
    unit_price : Optional[float] = Field(default=None,description="Per Unit Price")
    price:Optional[float] = Field(default=None,description='Line Total')


class Receipt(BaseModel):
    merchant : Optional[str] = Field(default=None,description="Store")
    items : list[LineItem] = Field(default_factory=list)
    subtotal: Optional[float] = Field(default=None)
    tax : Optional[float] =Field(default=None)
    service_charge: Optional[float] = Field(default=None)
    total : Optional[float] =Field(default=None)
    
    @field_validator('subtotal','tax','service_charge','total',mode='before')
    @classmethod
    def _coerce_number(cls,v):
        return clean_no(v)
