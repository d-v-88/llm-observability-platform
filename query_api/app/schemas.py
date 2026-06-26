"""Pydantic response models for the query API."""

from datetime import datetime

from pydantic import BaseModel


class CostPoint(BaseModel):
    ts: datetime
    route: str
    model: str
    cost_usd: float
    span_count: int


class LatencyPoint(BaseModel):
    ts: datetime
    route: str
    model: str
    p50_ms: float
    p95_ms: float
    p99_ms: float
    count: int


class TokenPoint(BaseModel):
    ts: datetime
    route: str
    model: str
    input_tokens: int
    output_tokens: int
    total_tokens: int


class ErrorPoint(BaseModel):
    route: str
    model: str
    total: int
    errors: int
    error_rate: float


class Overview(BaseModel):
    from_ts: datetime
    to_ts: datetime
    span_count: int
    total_cost_usd: float
    total_input_tokens: int
    total_output_tokens: int
    p95_latency_ms: float
    error_rate: float
