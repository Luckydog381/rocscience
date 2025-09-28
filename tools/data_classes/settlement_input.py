from pydantic import BaseModel

class SettlementInput(BaseModel):
    load: float  # Applied load (kN)
    young_modulus: float  # Young's modulus (kPa)
    description: str = ""
