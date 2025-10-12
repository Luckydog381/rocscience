import numpy as np
import math
import re
from app.schemas.calc import SettlementInput, BearingCapacityInput

def evaluate_expression(expression: str) -> float:
    """
    Safely evaluate a mathematical expression.
    Supports: +, -, *, /, **, (), and math functions like sqrt, sin, cos, tan, log, exp
    
    Args:
        expression: Mathematical expression as string
        
    Returns:
        Evaluated result as float
        
    Raises:
        ValueError: If expression is invalid or contains unsafe operations
    """
    # Remove whitespace
    expression = expression.strip()
    
    # Define safe functions
    safe_functions = {
        'sqrt': math.sqrt,
        'sin': math.sin,
        'cos': math.cos,
        'tan': math.tan,
        'log': math.log,
        'log10': math.log10,
        'exp': math.exp,
        'abs': abs,
        'pow': pow,
        'pi': math.pi,
        'e': math.e,
    }
    
    # Check for dangerous patterns
    dangerous_patterns = ['__', 'import', 'exec', 'eval', 'compile', 'open', 'file']
    for pattern in dangerous_patterns:
        if pattern in expression.lower():
            raise ValueError(f"Unsafe expression: contains '{pattern}'")
    
    # Validate characters (only allow math symbols, numbers, letters, parentheses, spaces, dots)
    if not re.match(r'^[0-9+\-*/().,\s\w]+$', expression):
        raise ValueError("Expression contains invalid characters")
    
    try:
        # Create a safe namespace with only math functions
        safe_dict = {"__builtins__": {}}
        safe_dict.update(safe_functions)
        
        # Evaluate the expression
        result = eval(expression, safe_dict)
        
        # Ensure result is numeric
        if isinstance(result, (int, float)):
            return float(result)
        else:
            raise ValueError("Expression did not evaluate to a number")
            
    except SyntaxError as e:
        raise ValueError(f"Invalid syntax in expression: {e}")
    except Exception as e:
        raise ValueError(f"Error evaluating expression: {e}")


class CalculationService:
    def __init__(self):
        # Terzaghi bearing capacity factors for general shear failure
        self.bearing_capacity_factors = {
            0: {"Nc": 5.7, "Nq": 1.0, "Nr": 0.0},
            5: {"Nc": 7.3, "Nq": 1.6, "Nr": 0.5},
            10: {"Nc": 9.6, "Nq": 2.7, "Nr": 1.2},
            15: {"Nc": 12.9, "Nq": 4.4, "Nr": 2.5},
            20: {"Nc": 17.7, "Nq": 7.4, "Nr": 5.0},
            25: {"Nc": 25.1, "Nq": 12.7, "Nr": 9.7},
            30: {"Nc": 37.2, "Nq": 22.5, "Nr": 19.7},
            34: {"Nc": 52.6, "Nq": 36.5, "Nr": 35.0},
            35: {"Nc": 57.8, "Nq": 41.4, "Nr": 42.4},
            40: {"Nc": 95.7, "Nq": 81.3, "Nr": 100.4},
            45: {"Nc": 172.3, "Nq": 173.3, "Nr": 297.5},
            50: {"Nc": 347.5, "Nq": 415.1, "Nr": 1153.2},
        }

    def calculate_settlement(self, data: SettlementInput) -> float:
        """
        Calculates immediate settlement.
        Settlement = Load / Young's Modulus
        """
        if data.youngs_modulus == 0:
            return float('inf')
        return data.load / data.youngs_modulus

    def _get_bearing_capacity_factors(self, friction_angle: float) -> dict:
        """
        Interpolates bearing capacity factors (Nc, Nq, Nr) from the table.
        """
        angles = sorted(self.bearing_capacity_factors.keys())
        
        if friction_angle in self.bearing_capacity_factors:
            return self.bearing_capacity_factors[friction_angle]

        # Find the two closest angles for interpolation
        if friction_angle < angles[0]:
            return self.bearing_capacity_factors[angles[0]]
        if friction_angle > angles[-1]:
            return self.bearing_capacity_factors[angles[-1]]

        for i in range(len(angles) - 1):
            if angles[i] < friction_angle < angles[i+1]:
                phi1, phi2 = angles[i], angles[i+1]
                
                factors1 = self.bearing_capacity_factors[phi1]
                factors2 = self.bearing_capacity_factors[phi2]

                # Linear interpolation for Nc, Nq, Nr
                nc = np.interp(friction_angle, [phi1, phi2], [factors1["Nc"], factors2["Nc"]])
                nq = np.interp(friction_angle, [phi1, phi2], [factors1["Nq"], factors2["Nq"]])
                nr = np.interp(friction_angle, [phi1, phi2], [factors1["Nr"], factors2["Nr"]])
                
                return {"Nc": nc, "Nq": nq, "Nr": nr}
        
        # Should not be reached if logic is correct
        return {}


    def calculate_bearing_capacity(self, data: BearingCapacityInput) -> float:
        """
        Calculates ultimate bearing capacity using Terzaghi's equation for cohesionless soil.
        q_ult = c*Nc + γ*Df*Nq + 0.5*γ*B*Nr
        For cohesionless soil, c=0, so the equation simplifies to:
        q_ult = γ*Df*Nq + 0.5*γ*B*Nr
        """
        factors = self._get_bearing_capacity_factors(data.friction_angle)
        nq = factors.get("Nq", 0)
        nr = factors.get("Nr", 0)

        q_ult = (data.unit_weight * data.footing_depth * nq) + (0.5 * data.unit_weight * data.footing_width * nr)
        return q_ult

calc_service = CalculationService()

