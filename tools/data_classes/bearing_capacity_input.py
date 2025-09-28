from pydantic import BaseModel

class BearingCapacityInput(BaseModel):
    footing_diameter: float  # B - diameter of footing (m)
    unit_weight: float  # γ - unit weight (kN/m³)
    footing_depth: float  # Df - depth of footing (m)
    friction_angle: float  # φ - friction angle (degrees)
    description: str = ""
