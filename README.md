# NEXUS — AI decision layer for building energy

**Yuva Yodha Energy Tech Hackathon 2026 · Challenge 02: Smart Buildings**
Team: Suryansh Soni, Aniket Satapathy, Dev Diwakar Srivastava

NEXUS sits on top of a building's existing controls. It reads meters, BMS points, occupancy, weather and the DISCOM tariff; detects waste and faults; ranks actions by rupees saved; checks every action against comfort and safety limits; and acts only when a person approves. Savings are measured against a baseline model of the building.

## What is in this repository

| Path | What it is |
| --- | --- |
| `index.html` | The working prototype. A single-page web app; open it in any browser, no install or build step. |
| `analysis/` | Python test of the NEXUS method on two years of real meter data from IIIT-Delhi (I-BLEND open dataset). |
| `docs/NEXUS_Architecture.pdf` | Solution architecture and the nine-stage decision loop. |

## Run the prototype

Open `index.html` in a browser, or enable **GitHub Pages** (Settings → Pages → Deploy from branch → `main` / root) for a live link. Press **Take the tour** for a 16-step walkthrough; every panel also has a **?** pin that explains it.

Features: live load vs baseline with Delhi time-of-day bands · AI copilot · ranked actions with guardrails (IMAC comfort band, ISHRAE CO₂, Tier 1/2/3) · one-tap mobile approval with rollback · zone map · fault detection · maintenance mode with post-repair check · role-based screens (facility manager, technician, energy head, IT admin) · data & devices with data-health checks · annual impact and BEE star rating · proof on real data.

The building in the app (Tower A, 10,000 m² Grade-A office, Delhi NCR, hot May weekday) is **simulated**. The proof page uses **real** data.

## Key results

| | Result |
| --- | --- |
| Simulated hot May weekday, two actions approved | 14.1% less energy, ₹8,290 saved, peak 476 → 359 kW, 100% of occupied rooms in 22–26 °C |
| Reference office, one year (savings model base case) | 13.1% less energy, −20% peak, ₹26.1 lakh saved (12.6% of bill), 167 t CO₂, BEE no star → 1 star |
| Real IIIT-Delhi data, baseline trained on 2016, tested on 2017 | 21.0% hourly CV(RMSE), +4.6% NMBE (ASHRAE Guideline 14 limits: 30%, ±10%) |
| Real IIIT-Delhi data, NEXUS levers on 2017 | 12.6% bill saving (₹3.33 lakh/yr), range 9.7–15.7% |

## Technology

HTML5, CSS, vanilla JavaScript, SVG (prototype) · Python, pandas, NumPy, Matplotlib (analysis) · designed production stack: edge gateway (BACnet, Modbus, MQTT), cloud data platform hosted in India, forecasting and constrained optimisation, hard-coded guardrail engine, language-model copilot that explains but cannot issue commands.

## Data sources

I-BLEND and COMBED (IIIT-Delhi, open data) · Open-Meteo historical weather · DERC Delhi tariff · BEE star-rating schedule for office buildings · BEE / ESMAP end-use shares.

## AI assistance

Claude (Anthropic) was used to help write code, run the analysis and draft documentation, under the team's direction. All results were computed from the public datasets listed above.
