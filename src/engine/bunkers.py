"""
bunkers.py
----------
Bunker (marine fuel) pricing inputs.

Two main grades matter for our model:
    - VLSFO  (Very Low Sulphur Fuel Oil, 0.5% S)
             Default fuel for non-scrubber-fitted vessels since IMO 2020.
    - HSFO   (High Sulphur Fuel Oil, 3.5% S, also called IFO 380)
             Cheaper. Can be burned by scrubber-fitted vessels.

The spread between VLSFO and HSFO is called the "Hi5" spread.
When Hi5 is WIDE, scrubber-fitted ships earn a meaningful economic
advantage — they can burn cheaper HSFO while non-scrubber ships
are forced to pay the VLSFO premium. This is a real trading lever:
it affects relative vessel values and fixing preferences.

Port benchmarks:
    - Singapore : largest bunkering hub globally; default VLSFO price anchor
    - Rotterdam : Atlantic basin anchor
    - Fujairah  : Middle East Gulf anchor

Prices below are current-ish benchmarks as of April 2026.
In production, you would pull these from a live feed
(Ship & Bunker, Platts, Bunker Index).
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class BunkerPrices:
    """
    A snapshot of bunker prices at a given port, $/metric tonne.
    """
    port: str
    vlsfo_usd_per_mt: float
    hsfo_usd_per_mt: float

    @property
    def hi5_spread(self) -> float:
        """VLSFO minus HSFO — the scrubber economics premium."""
        return self.vlsfo_usd_per_mt - self.hsfo_usd_per_mt


# Current benchmark prices (April 2026)
SINGAPORE = BunkerPrices(
    port="Singapore",
    vlsfo_usd_per_mt=721.0,
    hsfo_usd_per_mt=636.0,
)

ROTTERDAM = BunkerPrices(
    port="Rotterdam",
    vlsfo_usd_per_mt=640.0,       # typical Rotterdam discount to Singapore
    hsfo_usd_per_mt=480.0,
)

FUJAIRAH = BunkerPrices(
    port="Fujairah",
    vlsfo_usd_per_mt=735.0,
    hsfo_usd_per_mt=610.0,
)


def get_voyage_bunker_price(
    route_code: str,
    grade: str = "VLSFO",
) -> float:
    """
    Return the $/mt bunker price most appropriate for a given route.

    Logic:
        - TD3C (MEG-China)     → Fujairah (load-area bunker port)
        - TD20 (WAF-UKC)       → Rotterdam (discharge-area) OR a blended midpoint
        - TD7  (NS-Cont)       → Rotterdam
    In a real voyage, a vessel may lift bunkers at multiple ports; we
    simplify here to a single representative port per route.
    """
    grade = grade.upper()
    if grade not in ("VLSFO", "HSFO"):
        raise ValueError(f"Unknown bunker grade: {grade}")

    anchor = {
        "TD3C": FUJAIRAH,
        "TD20": ROTTERDAM,
        "TD7": ROTTERDAM,
        "TD15-Suez": FUJAIRAH,
    }.get(route_code, SINGAPORE)

    return (
        anchor.vlsfo_usd_per_mt
        if grade == "VLSFO"
        else anchor.hsfo_usd_per_mt
    )
