from typing import Dict, Any
import logging
from tools.data_classes.settlement_input import SettlementInput
from tools.data_classes.settlement_result import SettlementResult

logger = logging.getLogger(__name__)

class SettlementCalculator:
    """
    Settlement calculator for immediate settlement calculation.
    Uses the simplified formula: settlement = load / Young's modulus
    """
    
    def __init__(self):
        self.calculation_method = "Immediate Settlement - Simplified Elastic Method"
    
    def calculate_immediate_settlement(self, settlement_input: SettlementInput) -> SettlementResult:
        """
        Calculate immediate settlement using simplified elastic method
        
        Formula: settlement = load / Young's modulus
        
        Args:
            settlement_input: Input parameters for settlement calculation
            
        Returns:
            SettlementResult with calculated settlement and trace
        """
        trace = []
        
        try:
            # Validation
            trace.append({"step": "validation", "status": "start"})
            
            if settlement_input.load <= 0:
                raise ValueError("Load must be positive")
            if settlement_input.young_modulus <= 0:
                raise ValueError("Young's modulus must be positive")
            
            trace.append({"step": "validation", "status": "passed"})
            
            # Calculation
            trace.append({
                "step": "calculation",
                "formula": "settlement = load / young_modulus",
                "load": settlement_input.load,
                "young_modulus": settlement_input.young_modulus
            })
            
            # Immediate settlement calculation (in mm)
            # Note: This assumes load is in kN and modulus in kPa, result in mm
            immediate_settlement = (settlement_input.load / settlement_input.young_modulus) * 1000
            
            trace.append({
                "step": "result",
                "immediate_settlement_mm": immediate_settlement,
                "units": "mm"
            })
            
            result = SettlementResult(
                immediate_settlement=immediate_settlement,
                input_parameters=settlement_input,
                calculation_method=self.calculation_method,
                trace=trace
            )
            
            logger.info(f"Settlement calculation completed: {immediate_settlement:.2f} mm")
            return result
            
        except Exception as e:
            trace.append({"step": "error", "message": str(e)})
            logger.error(f"Settlement calculation error: {e}")
            raise
    
    def get_calculation_summary(self, result: SettlementResult) -> Dict[str, Any]:
        """Get a summary of the calculation for API response"""
        return {
            "calculation_type": "immediate_settlement",
            "method": result.calculation_method,
            "inputs": {
                "load_kN": result.input_parameters.load,
                "young_modulus_kPa": result.input_parameters.young_modulus,
                "description": result.input_parameters.description
            },
            "results": {
                "immediate_settlement_mm": result.immediate_settlement,
                "settlement_m": result.immediate_settlement / 1000
            },
            "formula": "settlement = load / young_modulus",
            "trace": result.trace
        }

# Convenience function for API usage
def calculate_settlement(load: float, young_modulus: float, description: str = "") -> Dict[str, Any]:
    """
    Convenience function for settlement calculation
    
    Args:
        load: Applied load in kN
        young_modulus: Young's modulus in kPa
        description: Optional description of the calculation
        
    Returns:
        Dictionary with calculation results and trace
    """
    calculator = SettlementCalculator()
    settlement_input = SettlementInput(
        load=load,
        young_modulus=young_modulus,
        description=description
    )
    
    result = calculator.calculate_immediate_settlement(settlement_input)
    return calculator.get_calculation_summary(result)
