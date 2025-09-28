"""
Calculation API Request/Response Schemas
"""
from pydantic import BaseModel
from typing import Optional, Dict, Any


class SettlementRequest(BaseModel):
    load: float  # kN
    young_modulus: float  # kPa
    description: Optional[str] = ""


class SettlementResponse(BaseModel):
    calculation_type: str
    method: str
    inputs: Dict[str, Any]
    results: Dict[str, Any]
    formula: str
    trace: list


class BearingCapacityRequest(BaseModel):
    footing_diameter: float  # m
    unit_weight: float  # kN/m³
    footing_depth: float  # m
    friction_angle: float  # degrees
    description: Optional[str] = ""


class BearingCapacityResponse(BaseModel):
    calculation_type: str
    method: str
    inputs: Dict[str, Any]
    bearing_capacity_factors: Dict[str, float]
    results: Dict[str, Any]
    formula: str
    trace: list