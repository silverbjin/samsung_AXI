"""Bounded execution budgets; no change to safety freshness or physical gates."""
from dataclasses import dataclass,asdict
@dataclass(frozen=True)
class TimingPolicy:
    scope:str
    nav_wall_s:int
    mission_wall_s:int
    startup_phase_s:int
    supervisor_wall_s:int
    def receipt(self):
        return asdict(self)|{"safety_timing":"UNCHANGED","motion_authorization":"NONE"}
CI=TimingPolicy("CI_STRICT",240,650,45,950)
OWNER=TimingPolicy("OWNER_WSL2_BOUNDED_WALL_V1",480,1600,90,1900)
def policy(*,owner_verified):
    if type(owner_verified) is not bool:raise ValueError("E_TIMING_OWNER_SCOPE")
    return OWNER if owner_verified else CI
