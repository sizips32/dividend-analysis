from typing import List, Optional
from dataclasses import dataclass, asdict

@dataclass
class DDMConfig:
    """
    Stores default parameters for the Dividend Discount Model (DDM) and performs input validation.

    This dataclass is used to configure growth assumptions, stage transitions, and discounting behavior.
    """
    g: float = 0.0
    g_strategy: str = 'fixed'
    years: int = 10
    switch_year1: int = 3
    switch_year2: int = 7
    scale_g2: float = 0.6
    scale_g3: float = 0.3
    custom_growths: Optional[List[float]] = None
    cost_discount_rate: float = 0.0
    demand_return: float = 0.05

    def __post_init__(self):
        self.validate()

    def to_dict(self):
        return asdict(self)

    def validate(self):
        if self.demand_return <= 0:
            raise ValueError("demand_return must be greater than 0")
        if self.g_strategy == 'two_stage' and self.switch_year1 >= self.years:
            raise ValueError("switch_year1 must be less than years")
        if self.g_strategy == 'three_stage':
            if self.switch_year1 >= self.switch_year2 or self.switch_year2 >= self.years:
                raise ValueError("Invalid switch years")
        if self.g_strategy == 'custom_list':
            if not self.custom_growths or len(self.custom_growths) != self.years:
                raise ValueError("Custom growth list length mismatch")
