"""
vessels.py
----------
Defines tanker vessel classes used across the three benchmark routes.

A "vessel class" in tanker trading is not just a size bucket — it implies
a set of physical characteristics that drive voyage economics:
    - DWT (deadweight tonnage) = max cargo + bunkers + stores the ship can carry
    - Cargo intake = typical cargo quantity loaded (usually slightly less than DWT)
    - Bunker consumption = tonnes of fuel burned per day at a given speed
    - Port time = days spent loading / discharging (not steaming)

Bunker consumption is the single most leveraged variable in a voyage model.
It scales roughly with speed^3 (cube law), which is why slow steaming is the
first lever a charterer pulls when bunker prices spike.

We encode three Baltic-benchmark vessel classes:
    - VLCC      (Very Large Crude Carrier) ~ TD3C
    - Suezmax                               ~ TD20
    - Aframax                               ~ TD7
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Vessel:
    """
    A tanker vessel specification.

    Attributes
    ----------
    name : str
        Vessel class name (VLCC, Suezmax, Aframax).
    dwt : int
        Deadweight tonnage — the max weight of cargo + fuel + stores the
        ship can carry, in metric tonnes.
    cargo_intake_mt : int
        Typical cargo quantity loaded on the benchmark route, in metric
        tonnes. Used as the multiplier in the Worldscale freight formula.
    laden_consumption_mt_per_day : float
        Bunker consumption (VLSFO) when loaded, at design speed, in mt/day.
    ballast_consumption_mt_per_day : float
        Bunker consumption when empty (ballast leg), in mt/day.
        Ballast consumption is lower because the ship sits higher in the
        water and has less drag.
    design_speed_knots : float
        The speed at which the above consumptions are quoted. This is the
        reference point — if we slow steam, we recompute consumption using
        the cube law.
    port_days : float
        Total days spent in port per round trip (load + discharge).
    """
    name: str
    dwt: int
    cargo_intake_mt: int
    laden_consumption_mt_per_day: float
    ballast_consumption_mt_per_day: float
    design_speed_knots: float
    port_days: float

    def consumption_at_speed(self, speed_knots: float, laden: bool) -> float:
        """
        Scale bunker consumption for a non-design speed using the cube law.

        Physical intuition:
            Power required to push a hull through water ~ speed^3
            Fuel burned per hour ~ power
            Fuel burned per DAY = hourly burn * 24

        So if we drop from 14 knots to 11 knots, fuel/day drops by
        roughly (11/14)^3 = 0.485 — a 3-knot reduction cuts daily
        bunker burn nearly in half. But we also take longer to complete
        the voyage, so total bunker consumed on the voyage falls less
        dramatically. This is the core tension in slow steaming.
        """
        base = (
            self.laden_consumption_mt_per_day
            if laden
            else self.ballast_consumption_mt_per_day
        )
        return base * (speed_knots / self.design_speed_knots) ** 3


# ---------------------------------------------------------------------------
# Benchmark vessel definitions
# Sources: industry-standard specs for Baltic-benchmark reference vessels.
# Port days are round-trip totals (approx. 2 days load + 2 days discharge).
# ---------------------------------------------------------------------------

VLCC = Vessel(
    name="VLCC",
    dwt=300_000,
    cargo_intake_mt=270_000,      # Baltic TD3C benchmark
    laden_consumption_mt_per_day=75.0,
    ballast_consumption_mt_per_day=65.0,
    design_speed_knots=14.0,
    port_days=4.0,
)

SUEZMAX = Vessel(
    name="Suezmax",
    dwt=160_000,
    cargo_intake_mt=130_000,      # Baltic TD20 benchmark
    laden_consumption_mt_per_day=55.0,
    ballast_consumption_mt_per_day=48.0,
    design_speed_knots=14.0,
    port_days=4.0,
)

AFRAMAX = Vessel(
    name="Aframax",
    dwt=115_000,
    cargo_intake_mt=80_000,       # Baltic TD7 benchmark
    laden_consumption_mt_per_day=42.0,
    ballast_consumption_mt_per_day=36.0,
    design_speed_knots=14.0,
    port_days=3.0,                # shorter intra-regional runs
)
