from pydantic import BaseModel
from typing import Dict
from .bearing_capacity_input import BearingCapacityInput

class BearingCapacityResult(BaseModel):
    ultimate_bearing_capacity: float  # q_ult (kPa)
    bearing_capacity_factors: Dict[str, float]  # Nc, Nq, Nr
    input_parameters: BearingCapacityInput
    calculation_method: str
    trace: list
