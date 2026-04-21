"""
routes.py
---------
Defines the three benchmark tanker routes used in this model.

A "route" in tanker trading is not just two ports — it's a round-trip
voyage with:
    - a LADEN leg (ship carries cargo from load port to discharge port)
    - a BALLAST leg (ship returns empty to the next load area)
    - optional canal transits (Suez, Panama) with fees and time
    - port days at load and discharge

The Baltic Exchange publishes standardised distances (nautical miles) for
each benchmark route. We use those here. Real distances vary by weather,
routing decisions, and piracy avoidance — but the benchmark figure is
what the market prices against.

Why round-trip?
    A spot voyage quoted in the market is one-way (e.g. "MEG to China").
    But the vessel still has to get back to a load area to earn again.
    TCE is always calculated on the full round trip so the economics
    reflect the ship's real earnings cycle.

A note on canals:
    - Suez: typically saves ~14 days vs Cape of Good Hope on MEG-Europe
      and WAF-Med routes. Fees are substantial (~$400k+ for a loaded VLCC)
      but usually worth paying.
    - Panama: not relevant for the three routes we're modelling here.

Worldscale flat rates:
    Worldscale is the pricing convention for tanker spot voyages.
    Every year, the Worldscale Association publishes a "flat rate" for
    every port-pair — this is the $/tonne cost of moving oil on that
    route at a standard vessel, speed, and bunker price. Spot deals are
    then quoted as a PERCENTAGE of that flat rate (e.g. "WS 120" means
    120% of flat).
    
    Flat rates for 2026 referenced below are approximate benchmarks
    used in this model. In practice, you'd pull the exact figure from
    the Worldscale Book (annual publication).
"""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Route:
    """
    A round-trip tanker voyage definition.

    Attributes
    ----------
    code : str
        Baltic route code (TD3C, TD20, TD7).
    name : str
        Human-readable description.
    laden_distance_nm : int
        Distance of the laden (loaded) leg, in nautical miles.
    ballast_distance_nm : int
        Distance of the ballast (empty return) leg, in nautical miles.
        On a simple round trip, this usually equals laden distance.
    uses_suez_laden : bool
        Whether the laden leg transits Suez.
    uses_suez_ballast : bool
        Whether the ballast leg transits Suez.
    suez_fee_laden_usd : float
        Suez Canal fee for the laden transit (higher because loaded).
    suez_fee_ballast_usd : float
        Suez Canal fee for the ballast transit (lower — empty ship).
    port_dues_usd : float
        Total port charges for one round trip (load + discharge).
    worldscale_flat_rate : float
        The Worldscale flat rate for this route, in $/metric tonne.
        This is the 100% reference rate for Worldscale quotes.
    """
    code: str
    name: str
    laden_distance_nm: int
    ballast_distance_nm: int
    uses_suez_laden: bool = False
    uses_suez_ballast: bool = False
    suez_fee_laden_usd: float = 0.0
    suez_fee_ballast_usd: float = 0.0
    port_dues_usd: float = 0.0
    worldscale_flat_rate: float = 0.0
    alternative_distance_nm_cape: int = 0   # for Cape of Good Hope reroute analysis


# ---------------------------------------------------------------------------
# TD3C — Middle East Gulf → China (VLCC, 270kt)
# Typical: Ras Tanura / Fujairah → Ningbo / Dalian
# Route does NOT use Suez (it's Pacific-bound).
# ---------------------------------------------------------------------------
TD3C = Route(
    code="TD3C",
    name="MEG → China (VLCC)",
    laden_distance_nm=6_300,
    ballast_distance_nm=6_300,
    uses_suez_laden=False,
    uses_suez_ballast=False,
    port_dues_usd=250_000,
    worldscale_flat_rate=22.50,   # approx WS2026 flat for MEG-China
)

# ---------------------------------------------------------------------------
# TD20 — West Africa → UK/Continent (Suezmax, 130kt)
# Typical: Bonny / Qua Iboe → Rotterdam
# No canal transit on this route (it's Atlantic direct).
# ---------------------------------------------------------------------------
TD20 = Route(
    code="TD20",
    name="WAF → UK/Cont (Suezmax)",
    laden_distance_nm=4_700,
    ballast_distance_nm=4_700,
    uses_suez_laden=False,
    uses_suez_ballast=False,
    port_dues_usd=180_000,
    worldscale_flat_rate=18.20,   # approx WS2026 flat for WAF-UKC
)

# ---------------------------------------------------------------------------
# TD7 — North Sea → Continent (Aframax, 80kt)
# Typical: Sullom Voe / Hound Point → Wilhelmshaven / Rotterdam
# Very short intra-regional run.
# ---------------------------------------------------------------------------
TD7 = Route(
    code="TD7",
    name="North Sea → Continent (Aframax)",
    laden_distance_nm=450,
    ballast_distance_nm=450,
    uses_suez_laden=False,
    uses_suez_ballast=False,
    port_dues_usd=90_000,
    worldscale_flat_rate=6.10,    # approx WS2026 flat for intra-NWE
)


# ---------------------------------------------------------------------------
# A hypothetical WAF → China variant kept alongside for Week 3 Cape-routing
# sensitivity analysis (TD15 equivalent). Suez is an option for WAF-Asia.
# ---------------------------------------------------------------------------
TD15_VIA_SUEZ = Route(
    code="TD15-Suez",
    name="WAF → China via Suez (VLCC)",
    laden_distance_nm=10_700,
    ballast_distance_nm=10_700,
    uses_suez_laden=False,        # WAF-China laden typically does NOT use Suez (goes via Cape)
    uses_suez_ballast=True,       # but ballast CAN return via Suez
    suez_fee_ballast_usd=350_000,
    port_dues_usd=280_000,
    worldscale_flat_rate=26.00,
    alternative_distance_nm_cape=12_400,
)


ALL_ROUTES = {
    "TD3C": TD3C,
    "TD20": TD20,
    "TD7": TD7,
}
