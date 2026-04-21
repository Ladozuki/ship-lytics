"""
main.py
-------
Entry point: compute TCE for the three benchmark routes at current market levels.

Current benchmark inputs used (April 2026):
    - Singapore VLSFO : $721 /mt
    - Fujairah  VLSFO : $735 /mt
    - Rotterdam VLSFO : $640 /mt

Market-level Worldscale points used are rough recent prints:
    TD3C ~ WS 115
    TD20 ~ WS 160
    TD7  ~ WS 140

These are NOT static — in production you'd pull them from a data feed.
They're encoded here so you can see the model producing plausible
TCE numbers against recent Baltic TCE publications.
"""

from src.engine.vessels import VLCC, SUEZMAX, AFRAMAX
from src.engine.routes import TD3C, TD20, TD7
from src.engine.bunkers import get_voyage_bunker_price
from src.engine.tce import VoyageInputs, calculate_tce


def run_baseline():
    """Compute and print baseline TCE for all three benchmark routes."""

    scenarios = [
        VoyageInputs(
            vessel=VLCC,
            route=TD3C,
            worldscale_points=115.0,
            speed_knots=13.5,
            bunker_price_usd_per_mt=get_voyage_bunker_price("TD3C"),
        ),
        VoyageInputs(
            vessel=SUEZMAX,
            route=TD20,
            worldscale_points=160.0,
            speed_knots=13.5,
            bunker_price_usd_per_mt=get_voyage_bunker_price("TD20"),
        ),
        VoyageInputs(
            vessel=AFRAMAX,
            route=TD7,
            worldscale_points=140.0,
            speed_knots=13.0,
            bunker_price_usd_per_mt=get_voyage_bunker_price("TD7"),
        ),
    ]

    results = []
    for scenario in scenarios:
        result = calculate_tce(scenario)
        results.append(result)
        print(result.pretty())
        print()

    # Summary table
    print("═" * 65)
    print(" SUMMARY — BASELINE TCE (today's market proxy)")
    print("═" * 65)
    print(f" {'Route':<8} {'Vessel':<10} {'WS':>6} {'Speed':>7} {'RTDays':>8} {'TCE $/day':>14}")
    print("-" * 65)
    for r in results:
        print(
            f" {r.route_code:<8} {r.vessel_name:<10} "
            f"{r.worldscale_points:>6.1f} {r.speed_knots:>6.1f}k "
            f"{r.round_trip_days:>7.1f}  "
            f"${r.tce_usd_per_day:>12,.0f}"
        )
    print("═" * 65)


if __name__ == "__main__":
    run_baseline()
