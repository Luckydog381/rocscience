from pydantic import BaseModel

class SettlementInput(BaseModel):
    load: float
    youngs_modulus: float

class SettlementOutput(BaseModel):
    settlement: float

class BearingCapacityInput(BaseModel):
    friction_angle: float
    cohesion: float = 0  # For cohesionless soil
    unit_weight: float
    footing_depth: float
    footing_width: float

class BearingCapacityOutput(BaseModel):
    ultimate_bearing_capacity: float

