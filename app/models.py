from typing import List, Dict, Any
from pydantic import BaseModel, Field

class HealthOut(BaseModel):
    ok: bool = True
    db: bool

class TablesOut(BaseModel):
    tables: List[str]

class SchemaColumn(BaseModel):
    column_name: str
    data_type: str
    is_nullable: str

class SchemaOut(BaseModel):
    table: str
    columns: List[SchemaColumn]

class PreviewOut(BaseModel):
    table: str
    rows: List[Dict[str, Any]] = Field(default_factory=list)

class ChatIn(BaseModel):
    messages: List[Dict[str, str]] = Field(default_factory=list)

class ChatOut(BaseModel):
    role: str = "assistant"
    content: str
