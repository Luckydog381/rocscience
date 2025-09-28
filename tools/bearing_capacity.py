import json
from typing import Dict, Any, Tuple
import logging
from pathlib import Path
import numpy as np
from tools.data_classes.bearing_capacity_input import BearingCapacityInput
from tools.data_classes.bearing_capacity_result import BearingCapacityResult

logger = logging.getLogger(__name__)

class TerzaghiBearingCapacityCalculator:
    """
    Terzaghi bearing capacity analysis for cohesionless soils.
    Uses table lookup and interpolation for bearing capacity factors.
    
    Formula: q_ult = γ*Df*Nq + 0.5*γ*B*Nr
    """
    
    def __init__(self):
        self.calculation_method = "Terzaghi Bearing Capacity Analysis (Cohesionless)"
        self.factors_table = self._load_terzaghi_table()
    
    def _load_terzaghi_table(self) -> Dict[str, Any]:
        """Load Terzaghi bearing capacity factors table"""
        try:
            table_path = Path(__file__).parent.parent / "data" / "terzaghi_table.json"
            with open(table_path, 'r') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Error loading Terzaghi table: {e}")
            raise
    
    def _interpolate_factors(self, friction_angle: float) -> Dict[str, float]:
        """
        Interpolate bearing capacity factors for given friction angle
        
        Args:
            friction_angle: Friction angle in degrees
            
        Returns:
            Dictionary with Nc, Nq, Nr values
        """
        angles = self.factors_table["friction_angles"]
        factors = self.factors_table["bearing_capacity_factors"]
        
        # Check if exact match exists
        angle_str = str(int(friction_angle))
        if angle_str in factors:
            return factors[angle_str]
        
        # Find bounding angles for interpolation
        angles_array = np.array(angles)
        
        if friction_angle <= angles[0]:
            return factors[str(angles[0])]
        elif friction_angle >= angles[-1]:
            return factors[str(angles[-1])]
        
        # Linear interpolation
        lower_idx = np.where(angles_array <= friction_angle)[0][-1]
        upper_idx = lower_idx + 1
        
        lower_angle = angles[lower_idx]
        upper_angle = angles[upper_idx]
        
        # Interpolation factor
        t = (friction_angle - lower_angle) / (upper_angle - lower_angle)
        
        lower_factors = factors[str(lower_angle)]
        upper_factors = factors[str(upper_angle)]
        
        interpolated = {}
        for factor in ['Nc', 'Nq', 'Nr']:
            interpolated[factor] = lower_factors[factor] + t * (upper_factors[factor] - lower_factors[factor])
        
        return interpolated
    
    def calculate_bearing_capacity(self, bc_input: BearingCapacityInput) -> BearingCapacityResult:
        """
        Calculate ultimate bearing capacity using Terzaghi method
        
        Args:
            bc_input: Input parameters for bearing capacity calculation
            
        Returns:
            BearingCapacityResult with calculated bearing capacity and trace
        """
        trace = []
        
        try:
            # Validation
            trace.append({"step": "validation", "status": "start"})
            
            if bc_input.footing_diameter <= 0:
                raise ValueError("Footing diameter must be positive")
            if bc_input.unit_weight <= 0:
                raise ValueError("Unit weight must be positive")
            if bc_input.footing_depth < 0:
                raise ValueError("Footing depth cannot be negative")
            if not (0 <= bc_input.friction_angle <= 50):
                raise ValueError("Friction angle must be between 0 and 50 degrees")
            
            trace.append({"step": "validation", "status": "passed"})
            
            # Get bearing capacity factors
            trace.append({
                "step": "factor_lookup",
                "friction_angle": bc_input.friction_angle
            })
            
            factors = self._interpolate_factors(bc_input.friction_angle)
            
            trace.append({
                "step": "bearing_capacity_factors",
                "Nc": factors["Nc"],
                "Nq": factors["Nq"],
                "Nr": factors["Nr"],
                "interpolated": bc_input.friction_angle not in [0, 5, 10, 15, 20, 25, 26, 28, 30, 32, 34, 35, 36, 38, 40, 42, 44, 45, 46, 48, 50]
            })
            
            # Calculate ultimate bearing capacity
            # Formula: q_ult = γ*Df*Nq + 0.5*γ*B*Nr
            # Note: Nc term is omitted as this is for cohesionless soil (c=0)
            
            term1 = bc_input.unit_weight * bc_input.footing_depth * factors["Nq"]
            term2 = 0.5 * bc_input.unit_weight * bc_input.footing_diameter * factors["Nr"]
            
            q_ult = term1 + term2
            
            trace.append({
                "step": "calculation",
                "formula": "q_ult = γ*Df*Nq + 0.5*γ*B*Nr",
                "term1_γDfNq": term1,
                "term2_0.5γBNr": term2,
                "q_ult": q_ult,
                "units": "kPa"
            })
            
            result = BearingCapacityResult(
                ultimate_bearing_capacity=q_ult,
                bearing_capacity_factors=factors,
                input_parameters=bc_input,
                calculation_method=self.calculation_method,
                trace=trace
            )
            
            logger.info(f"Bearing capacity calculation completed: {q_ult:.2f} kPa")
            return result
            
        except Exception as e:
            trace.append({"step": "error", "message": str(e)})
            logger.error(f"Bearing capacity calculation error: {e}")
            raise
    
    def get_calculation_summary(self, result: BearingCapacityResult) -> Dict[str, Any]:
        """Get a summary of the calculation for API response"""
        return {
            "calculation_type": "bearing_capacity",
            "method": result.calculation_method,
            "inputs": {
                "footing_diameter_m": result.input_parameters.footing_diameter,
                "unit_weight_kN_m3": result.input_parameters.unit_weight,
                "footing_depth_m": result.input_parameters.footing_depth,
                "friction_angle_deg": result.input_parameters.friction_angle,
                "description": result.input_parameters.description
            },
            "bearing_capacity_factors": result.bearing_capacity_factors,
            "results": {
                "ultimate_bearing_capacity_kPa": result.ultimate_bearing_capacity,
                "factor_of_safety_note": "Apply appropriate factor of safety for allowable bearing capacity"
            },
            "formula": "q_ult = γ*Df*Nq + 0.5*γ*B*Nr (cohesionless soil)",
            "trace": result.trace
        }

# Convenience function for API usage
def calculate_bearing_capacity(
    footing_diameter: float,
    unit_weight: float,
    footing_depth: float,
    friction_angle: float,
    description: str = ""
) -> Dict[str, Any]:
    """
    Convenience function for bearing capacity calculation
    
    Args:
        footing_diameter: Diameter of footing in meters
        unit_weight: Unit weight of soil in kN/m³
        footing_depth: Depth of footing in meters
        friction_angle: Friction angle in degrees
        description: Optional description of the calculation
        
    Returns:
        Dictionary with calculation results and trace
    """
    calculator = TerzaghiBearingCapacityCalculator()
    bc_input = BearingCapacityInput(
        footing_diameter=footing_diameter,
        unit_weight=unit_weight,
        footing_depth=footing_depth,
        friction_angle=friction_angle,
        description=description
    )
    
    result = calculator.calculate_bearing_capacity(bc_input)
    return calculator.get_calculation_summary(result)
