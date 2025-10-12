from fastapi import APIRouter
from app.schemas.calc import SettlementInput, SettlementOutput, BearingCapacityInput, BearingCapacityOutput
from app.services.calc_service import calc_service

router = APIRouter()

@router.post("/settlement", response_model=SettlementOutput)
def calculate_settlement(
    data: SettlementInput,
):
    """
    Calculates the immediate settlement of a footing.
    """
    settlement = calc_service.calculate_settlement(data)
    return SettlementOutput(settlement=settlement)


@router.post("/bearing_capacity", response_model=BearingCapacityOutput)
def calculate_bearing_capacity(
    data: BearingCapacityInput,
):
    """
    Calculates the ultimate bearing capacity of a shallow foundation using Terzaghi's equation.
    """
    capacity = calc_service.calculate_bearing_capacity(data)
    return BearingCapacityOutput(ultimate_bearing_capacity=capacity)


