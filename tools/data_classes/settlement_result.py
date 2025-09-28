from pydantic import BaseModel
from .settlement_input import SettlementInput

class SettlementResult(BaseModel):
    immediate_settlement: float  # Settlement in mm
    input_parameters: SettlementInput
    calculation_method: str
    trace: list
