"""
tce.py
------
The core Time Charter Equivalent (TCE) calculation engine.

TCE is the single most important number in tanker spot trading. It
converts a voyage (which is paid per-tonne of cargo) into an equivalent
daily earning number — so owners can compare:
    - spot voyages vs. time charter contracts
    - different routes against each other
    - different speeds on the same route
    
The formula:

    TCE = (Freight Revenue - Voyage Expenses) / Round Trip Days

Where:
    Freight Revenue = WS_flat_rate × WS_points/100 × cargo_mt
    Voyage Expenses = bunker cost + port dues + canal fees + extras
    Round Trip Days = steaming days (laden + ballast) + port days
                      + canal transit days

Worldscale explained in one paragraph:
    WS100 means "exactly the published flat rate". WS150 means the
    deal was done at 150% of the flat rate. WS50 means 50% of flat.
    So if the flat rate is $22.50/mt and you fix at WS120, the
    freight is $27.00/mt. Multiply by cargo tonnes → gross freight
    revenue.

One subtlety: "TCE" numbers you see in the press (Baltic TCE) are
already computed on a round-trip basis, assuming a reference speed
and reference bunker price. We are computing OUR OWN TCE using
OUR OWN assumptions — so we can interrogate the sensitivities.
"""

from dataclasses import dataclass

from src.engine.vessels import Vessel
from src.engine.routes import Route


# Standard canal transit times
SUEZ_TRANSIT_DAYS = 1.0


@dataclass
class VoyageInputs:
    """User-editable parameters for a voyage estimate."""
    vessel: Vessel
    route: Route
    worldscale_points: float           # e.g. 120 means WS120
    speed_knots: float                 # actual voyage speed (can differ from design)
    bunker_price_usd_per_mt: float     # VLSFO price at relevant bunker port
    extra_costs_usd: float = 0.0       # brokerage commissions, war risk, etc.


@dataclass
class VoyageResult:
    """Output of a TCE calculation — broken down so every number is inspectable."""
    # Inputs echoed for reference
    route_code: str
    vessel_name: str
    worldscale_points: float
    speed_knots: float
    bunker_price: float

    # Time breakdown (days)
    laden_steaming_days: float
    ballast_steaming_days: float
    canal_days: float
    port_days: float
    round_trip_days: float

    # Consumption (mt)
    laden_bunker_consumption_mt: float
    ballast_bunker_consumption_mt: float
    total_bunker_consumption_mt: float

    # Cost breakdown (USD)
    bunker_cost: float
    canal_fees: float
    port_dues: float
    extras: float
    total_voyage_expenses: float

    # Revenue & TCE
    freight_rate_per_mt: float
    freight_revenue: float
    tce_usd_per_day: float

    def pretty(self) -> str:
        """A human-readable one-page summary."""
        lines = [
            f"╔══════════════════════════════════════════════════════════════╗",
            f" {self.route_code}  —  {self.vessel_name}",
            f"╚══════════════════════════════════════════════════════════════╝",
            f" WS points        : {self.worldscale_points:>10.2f}",
            f" Speed            : {self.speed_knots:>10.1f}  knots",
            f" Bunker price     : ${self.bunker_price:>9,.0f}  /mt",
            f"",
            f" TIME",
            f"   Laden steaming : {self.laden_steaming_days:>7.2f}  days",
            f"   Ballast steam  : {self.ballast_steaming_days:>7.2f}  days",
            f"   Canal transit  : {self.canal_days:>7.2f}  days",
            f"   Port           : {self.port_days:>7.2f}  days",
            f"   Round trip     : {self.round_trip_days:>7.2f}  days",
            f"",
            f" BUNKERS",
            f"   Laden          : {self.laden_bunker_consumption_mt:>7.0f}  mt",
            f"   Ballast        : {self.ballast_bunker_consumption_mt:>7.0f}  mt",
            f"   Total          : {self.total_bunker_consumption_mt:>7.0f}  mt",
            f"",
            f" EXPENSES",
            f"   Bunkers        : ${self.bunker_cost:>12,.0f}",
            f"   Canal fees     : ${self.canal_fees:>12,.0f}",
            f"   Port dues      : ${self.port_dues:>12,.0f}",
            f"   Extras         : ${self.extras:>12,.0f}",
            f"   TOTAL          : ${self.total_voyage_expenses:>12,.0f}",
            f"",
            f" REVENUE",
            f"   Freight rate   : ${self.freight_rate_per_mt:>9.2f}  /mt",
            f"   Gross freight  : ${self.freight_revenue:>12,.0f}",
            f"",
            f" ─────────────────────────────────────────────────────────────",
            f" TCE              : ${self.tce_usd_per_day:>12,.0f}  /day",
            f" ─────────────────────────────────────────────────────────────",
        ]
        return "\n".join(lines)


def calculate_tce(inputs: VoyageInputs) -> VoyageResult:
    """
    Core TCE calculator. Pure function — same inputs → same outputs.

    Walks through the voyage step by step so every number is auditable.
    This matters because in a real fixture discussion, a charterer or
    broker will challenge specific line items ("your port costs look
    high") and you need to be able to defend each figure individually.
    """
    v = inputs.vessel
    r = inputs.route

    # ─── 1.  Time ─────────────────────────────────────────────────
    # Distance / (speed × 24) = days at sea
    # (a knot is 1 nautical mile per hour)
    laden_days = r.laden_distance_nm / (inputs.speed_knots * 24)
    ballast_days = r.ballast_distance_nm / (inputs.speed_knots * 24)

    canal_days = 0.0
    if r.uses_suez_laden:
        canal_days += SUEZ_TRANSIT_DAYS
    if r.uses_suez_ballast:
        canal_days += SUEZ_TRANSIT_DAYS

    round_trip_days = laden_days + ballast_days + canal_days + v.port_days

    # ─── 2.  Bunker consumption (cube-law adjusted) ───────────────
    # Consumption rates scale with speed^3; apply separately to laden/ballast.
    laden_burn_rate = v.consumption_at_speed(inputs.speed_knots, laden=True)
    ballast_burn_rate = v.consumption_at_speed(inputs.speed_knots, laden=False)

    laden_bunkers_mt = laden_burn_rate * laden_days
    ballast_bunkers_mt = ballast_burn_rate * ballast_days
    total_bunkers_mt = laden_bunkers_mt + ballast_bunkers_mt

    # ─── 3.  Costs ────────────────────────────────────────────────
    bunker_cost = total_bunkers_mt * inputs.bunker_price_usd_per_mt

    canal_fees = 0.0
    if r.uses_suez_laden:
        canal_fees += r.suez_fee_laden_usd
    if r.uses_suez_ballast:
        canal_fees += r.suez_fee_ballast_usd

    total_expenses = (
        bunker_cost
        + canal_fees
        + r.port_dues_usd
        + inputs.extra_costs_usd
    )

    # ─── 4.  Revenue ──────────────────────────────────────────────
    freight_rate_per_mt = (
        r.worldscale_flat_rate * inputs.worldscale_points / 100
    )
    freight_revenue = freight_rate_per_mt * v.cargo_intake_mt

    # ─── 5.  TCE ──────────────────────────────────────────────────
    tce = (freight_revenue - total_expenses) / round_trip_days

    return VoyageResult(
        route_code=r.code,
        vessel_name=v.name,
        worldscale_points=inputs.worldscale_points,
        speed_knots=inputs.speed_knots,
        bunker_price=inputs.bunker_price_usd_per_mt,
        laden_steaming_days=laden_days,
        ballast_steaming_days=ballast_days,
        canal_days=canal_days,
        port_days=v.port_days,
        round_trip_days=round_trip_days,
        laden_bunker_consumption_mt=laden_bunkers_mt,
        ballast_bunker_consumption_mt=ballast_bunkers_mt,
        total_bunker_consumption_mt=total_bunkers_mt,
        bunker_cost=bunker_cost,
        canal_fees=canal_fees,
        port_dues=r.port_dues_usd,
        extras=inputs.extra_costs_usd,
        total_voyage_expenses=total_expenses,
        freight_rate_per_mt=freight_rate_per_mt,
        freight_revenue=freight_revenue,
        tce_usd_per_day=tce,
    )
