from fastapi import APIRouter, HTTPException
from typing import Optional, Dict, Any
import logging

from tools.settlement import calculate_settlement
from tools.bearing_capacity import calculate_bearing_capacity
from .schemas.calculation_schemas import (
    SettlementRequest,
    SettlementResponse,
    BearingCapacityRequest,
    BearingCapacityResponse
)

logger = logging.getLogger(__name__)

router = APIRouter()

# @router.post("/settlement", response_model=SettlementResponse)
# async def calculate_settlement_endpoint(request: SettlementRequest):
#     """
#     Calculate immediate settlement using simplified elastic method
#     
#     Formula: settlement = load / Young's modulus
#     """
#     try:
#         logger.info(f"Settlement calculation request: load={request.load}, modulus={request.young_modulus}")
#         
#         result = calculate_settlement(
#             load=request.load,
#             young_modulus=request.young_modulus,
#             description=request.description
#         )
#         
#         return SettlementResponse(**result)
#         
#     except ValueError as e:
#         logger.error(f"Settlement calculation validation error: {e}")
#         raise HTTPException(status_code=400, detail=str(e))
#     except Exception as e:
#         logger.error(f"Settlement calculation error: {e}")
#         raise HTTPException(status_code=500, detail=f"Calculation failed: {str(e)}")

# @router.post("/bearing-capacity", response_model=BearingCapacityResponse)
# async def calculate_bearing_capacity_endpoint(request: BearingCapacityRequest):
#     """
#     Calculate ultimate bearing capacity using Terzaghi method for cohesionless soils
#     
#     Formula: q_ult = γ*Df*Nq + 0.5*γ*B*Nr
#     """
#     try:
#         logger.info(f"Bearing capacity calculation request: B={request.footing_diameter}, γ={request.unit_weight}, Df={request.footing_depth}, φ={request.friction_angle}")
#         
#         result = calculate_bearing_capacity(
#             footing_diameter=request.footing_diameter,
#             unit_weight=request.unit_weight,
#             footing_depth=request.footing_depth,
#             friction_angle=request.friction_angle,
#             description=request.description
#         )
#         
#         return BearingCapacityResponse(**result)
#         
#     except ValueError as e:
#         logger.error(f"Bearing capacity calculation validation error: {e}")
#         raise HTTPException(status_code=400, detail=str(e))
#     except Exception as e:
#         logger.error(f"Bearing capacity calculation error: {e}")
#         raise HTTPException(status_code=500, detail=f"Calculation failed: {str(e)}")

# @router.get("/settlement/example")
# async def settlement_example():
#     """Get an example of settlement calculation input/output"""
#     return {
#         "description": "Example settlement calculation",
#         "input": {
#             "load": 1000.0,
#             "young_modulus": 50000.0,
#             "description": "Example foundation load"
#         },
#         "expected_output": {
#             "immediate_settlement_mm": 20.0,
#             "method": "Immediate Settlement - Simplified Elastic Method"
#         }
#     }

# @router.get("/bearing-capacity/example")
# async def bearing_capacity_example():
#     """Get an example of bearing capacity calculation input/output"""
#     return {
#         "description": "Example bearing capacity calculation",
#         "input": {
#             "footing_diameter": 2.0,
#             "unit_weight": 18.0,
#             "footing_depth": 1.5,
#             "friction_angle": 30.0,
#             "description": "Example circular footing"
#         },
#         "expected_factors": {
#             "Nc": 30.14,
#             "Nq": 18.40,
#             "Nr": 22.40
#         }
#     }

@router.get("/health")
async def calculations_health():
    """Health check for calculation tools"""
    try:
        # Test settlement calculation
        test_settlement = calculate_settlement(100.0, 10000.0, "health check")
        
        # Test bearing capacity calculation
        test_bearing = calculate_bearing_capacity(1.0, 18.0, 1.0, 30.0, "health check")
        
        return {
            "status": "healthy",
            "settlement_calculator": "working",
            "bearing_capacity_calculator": "working",
            "test_results": {
                "settlement_mm": test_settlement["results"]["immediate_settlement_mm"],
                "bearing_capacity_kPa": test_bearing["results"]["ultimate_bearing_capacity_kPa"]
            }
        }
    except Exception as e:
        logger.error(f"Calculations health check failed: {e}")
        return {"status": "unhealthy", "error": str(e)}
