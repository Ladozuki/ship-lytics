# Voyage Estimator — Build Log, Sprint 1 (Week 1–2)

**Date:** 21 April 2026
**Project:** Python-based Voyage Estimator for tanker TCE
**Scope this sprint:** Working calculator for TD3C, TD20, TD7 at parameterised inputs

---

## What I actually built

A small Python package (five modules, ~350 lines total) that takes vessel, route, Worldscale, speed, and bunker price as inputs and produces a full TCE breakdown: time, bunker consumption, expenses, revenue, and the TCE itself. Every intermediate number is inspectable — the output is deliberately verbose because in a real fixture discussion, you need to defend each line item, not just the final figure.

Against recent Baltic Exchange TCE prints, the model produces numbers in the right zone:

| Route | Model TCE | Recent Baltic range |
|---|---|---|
| TD3C (MEG–China VLCC) | ~$115k/day | $96k–$200k |
| TD20 (WAF–UKC Suezmax) | ~$83k/day | $70k–$76k |
| TD7 (NS–Cont Aframax) | ~$91k/day | ~$90k |

That calibration matters more than any single feature. A voyage model that produces plausible numbers against published benchmarks is a model I can use to reason forward; one that doesn't is a toy.

---

## The terms that need to be reflex-level, not lookup-level

Some of these I already knew from the ICS and Vitol prep. Writing them down properly while building the code forces them from recognition into working knowledge — the difference between "I've heard of Worldscale" and "I can do the WS arithmetic in my head while a broker reads a fixture over the phone".

### Worldscale

The global pricing convention for tanker spot voyages. Every year, the Worldscale Association publishes a *flat rate* — the $/tonne cost of moving oil on a given port-pair, calculated for a standard reference vessel at a reference speed and reference bunker price. That flat rate is called **WS100**.

Actual spot deals are quoted as a **percentage of flat**. If the flat rate is $22.50/mt and a VLCC fixes at WS115, the freight rate is $22.50 × 1.15 = $25.88/mt. Multiply by cargo tonnes → gross freight. That's literally the first line of every TCE calculation.

Worldscale is elegant because it separates **route economics** (the flat rate, updated annually to reflect current bunker and port cost assumptions) from **market pricing** (the WS points, which move daily with supply and demand). When bunker prices spike mid-year, flat rates don't adjust — only WS points do. So in a tight market, you'll see WS200+ prints.

### TCE (Time Charter Equivalent)

The common currency of tanker spot trading. It converts a voyage (paid per tonne) into an equivalent **daily earning number**. Without TCE, you can't compare:

- A long MEG-China voyage (more tonnes, more days) with
- A short cross-Med voyage (fewer tonnes, fewer days), or
- A spot voyage with
- A six-month time charter fixed at $X/day.

Formula:

```
TCE = (Freight Revenue − Voyage Expenses) / Round Trip Days
```

Three things worth internalising:

1. **It's always round-trip.** A one-way voyage is revenue, but the ship still has to get back to a load area before it can earn again. TCE bakes that in.
2. **It's pre-OpEx.** TCE is what the voyage earns *before* deducting the ship's running costs (crew, insurance, maintenance, finance). So TCE > OpEx ≠ profit alone — it's the gross margin before fixed costs.
3. **It's assumption-sensitive.** The same voyage can produce a 20% different TCE depending on speed and bunker price assumptions. When you see a Baltic TCE print, you're seeing the Baltic's assumptions, not ground truth.

### Laden vs. ballast

A **laden** leg is loaded with cargo. A **ballast** leg is empty — the ship is returning to pick up another cargo. Ballast legs exist because oil flows are directional: crude moves from producing regions (MEG, WAF) to consuming regions (Asia, Europe, US). Ships have to get back.

Ballast bunker consumption is lower than laden (ship sits higher in the water, less drag). In this model: VLCC burns 75 mt/day laden vs 65 mt/day ballast at design speed. That delta matters.

### Cube law (speed and fuel)

The physical relationship that makes slow steaming economic:

```
Fuel consumption per day ~ speed³
```

Drop from 14 knots to 11 knots: (11/14)³ = 0.485 — you've cut daily burn nearly in half. But you're also spending more days at sea, so total bunkers burned on the voyage falls less dramatically (roughly linearly with speed).

This is the core mechanism behind every slow-steaming decision: fewer days = less operating cost per voyage, but also less revenue per year because you complete fewer voyages. The optimum depends on bunker price and freight rate. I'll model this explicitly in Sprint 2.

### VLSFO vs HSFO (the bunker grade trade)

- **VLSFO** (Very Low Sulphur Fuel Oil, 0.5% S): the default marine fuel since IMO 2020. All non-scrubber-fitted vessels must burn this on the open sea.
- **HSFO** (High Sulphur Fuel Oil, 3.5% S, also called IFO 380): cheaper. Only burnable by vessels fitted with scrubbers (which clean the sulphur out of exhaust).

The spread — **VLSFO minus HSFO** — is called the **Hi5**. As of 16 April 2026, Singapore VLSFO is $721/mt vs HSFO $636/mt, a Hi5 of $85/mt. That's tight historically; it's been over $500 during tight fuel-oil markets.

Why it matters commercially: when Hi5 widens, scrubber-fitted ships earn a structural advantage (cheaper fuel). That feeds through to relative ship values (scrubber-fitted VLCCs trade at a premium) and to fixing preferences. A trader asked "how does the VLCC market look?" will often answer partly in Hi5 terms.

### Port dues, canal fees, extras

Non-bunker voyage costs:

- **Port dues:** pilotage, tug, berthing, agency fees at load and discharge. Varies massively by port — Rotterdam is expensive, Fujairah moderate, Sullom Voe cheap.
- **Canal fees:** Suez Canal is the relevant one for tanker routes. A loaded VLCC transit is ~$400k+. Ballast transits are cheaper. Route choice (Suez vs Cape of Good Hope) is a real optimisation: Suez saves ~14 days but costs $400k+. Worth paying almost always — but at Cape rates of $40k/day in weak markets, not always.
- **Extras:** brokerage commission (usually 2.5–3.75% of freight), war risk insurance, security transit, agency fees.

---

## The mechanisms I can already feel

This is the start of the **market mechanism map**. Target by end of Sprint 2: 15 entries. I've logged 6 from building this sprint. The structure is [cause] → [intermediate] → [effect], because that's the shape a trader needs to reason in real time.

1. **Higher bunker price → higher voyage expenses → lower TCE (at constant WS).** Cushion: WS points should adjust upward to compensate, but there's a lag. The lag is where bunker traders make money hedging fuel exposure for shipowners.

2. **Slower speed → fewer days burning fuel at high rate → less total bunker cost per voyage, BUT also more days at sea → more round-trip days → lower TCE from the denominator.** The trade-off resolves in favour of slow steaming when bunker prices are high and freight rates are low. When both are high, you run full speed.

3. **Longer route → more days → denominator grows → TCE falls for the same WS points.** This is why WS points cannot be compared across routes — WS120 on TD3C (long) is very different from WS120 on TD7 (short). TCE is the unifier.

4. **Canal closed / Cape routing → ~14 extra days at sea → more bunkers burned → fewer voyages per year → effective tonne-mile demand goes up.** This is the tanker market's structural bullish catalyst: any disruption that forces longer routes tightens supply. Red Sea re-routing 2024–2025 is the case study.

5. **Scrubber fitted → can burn HSFO not VLSFO → saves $85/mt × ~2,400 mt per VLCC round trip = ~$200k/voyage.** On a 43-day round trip that's ~$4,700/day of free TCE upside. This is why scrubber-fitted VLCCs sell at premiums of several million dollars over non-scrubber sisters.

6. **Port dues are fixed per voyage → as voyage length shortens, port dues become a larger % of expenses.** TD7 (6-day round trip) has port dues at 60% of total expenses. TD3C has them at 12%. This is why small ships on short routes are port-cost-sensitive in a way big ships on long routes aren't.

I'll add more in Sprint 2 — especially around breakeven logic, scrubber economics, and the Cape-vs-Suez switch.

---

## Where continuity lies — what the next sprint builds on

The code is structured so Sprint 2 is additive, not rewrite:

- **Sensitivity layer:** add a `sensitivity.py` module that loops over `VoyageInputs` with perturbations (bunker ±10%, speed 11–14 knots, routing via Cape). Plots TCE curves.
- **Breakeven:** invert the TCE formula to solve for the WS points that make TCE = $0. That's "the rate below which the owner loses money before even paying crew."
- **Cape vs Suez switch:** `routes.py` already carries `alternative_distance_nm_cape` on the TD15 route. Just need to pipe it through the TCE function behind a flag.

The structural decision that pays off here is having `VoyageInputs` as a dataclass: every sensitivity is just "clone the inputs, change one field, re-run." No re-plumbing.

### Gaps I'm aware of (breadcrumb for later)

Claude flagged and I'm logging:

- **Worldscale flat rates are hardcoded approximations.** In a real job, I'd want to source the current year's Worldscale book. The flat rates in the code (TD3C ~$22.50, TD20 ~$18.20, TD7 ~$6.10) are reasonable 2026 proxies but not exact.
- **Single bunker port assumption.** Real voyages lift fuel at multiple ports (load-port stem + potential intermediate bunkering). I'm simplifying to one representative port per route. Upgrade path exists in `bunkers.py`.
- **No OpEx yet.** TCE is pre-OpEx by definition, but for a proper P&L on a voyage I'd need to subtract daily OpEx (~$9k/day for a modern VLCC). Next level up.
- **No demurrage.** Port delays past the allowed laytime trigger demurrage payments from charterer to owner — a real voyage P&L line item. ICS territory; worth coding after the May 14 exam.
- **Deterministic inputs.** A trader doesn't see one TCE — they see a distribution. Sprint 3 candidate: Monte Carlo over bunker and WS distributions.

### How this connects to the wider goal

This build threads into three of my active tracks:

1. **Trading house applications (Vitol primary).** A candidate who has *built* a voyage model is categorically different from one who can recite the formula. The Vitol assessment flagged voyage economics as a gap; this is the concrete repair.
2. **ICS Economics of Sea Transport (14 May).** Every term in this build is on the syllabus. Building forces retention in a way reading doesn't.
3. **Berthos Tier 1 (bunker sample coordination).** Understanding bunker pricing and the VLSFO/HSFO split structurally informs the bunker testing value proposition — surveyors (Bureau Veritas, Intertek, SGS) exist because the $85/mt Hi5 premium creates quality-risk incentives. I can now talk about that from the inside.

---

## What I want from Sprint 2 (Week 3–4)

1. `sensitivity.py` that produces a clean matrix: TCE as a function of (speed, bunker price, WS points) for each route.
2. `breakeven.py` with WS breakeven rates per route at current bunker levels.
3. Cape-vs-Suez flip implemented end to end and documented as a mechanism.
4. Mechanism map to 15+ entries.
5. A plot (matplotlib) for at least the bunker-sensitivity curve — because visuals beat tables in interviews.

Working file paths:

- Code: `/outputs/voyage_estimator/`
- Modules: `vessels.py`, `routes.py`, `bunkers.py`, `tce.py`, `main.py`

Run: `python main.py` from the `voyage_estimator/` directory.
