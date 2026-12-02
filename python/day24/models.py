"""
类型注解进阶与Pydantic实战
"""
from typing import List

from pydantic import BaseModel, Field


class User(BaseModel):
    name:str = Field(min_length=2, max_length=20)
    email:str


class Product(BaseModel):
    product_name:str
    price:float = Field(gt=0)

class Order(BaseModel):
    order_id:int
    user:User
    products:list[Product]

