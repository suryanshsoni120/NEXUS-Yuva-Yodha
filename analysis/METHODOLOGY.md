# NEXUS Round 2: calibrating the prototype on real meter data

**What this is.** The NEXUS levers tested on two years of real minute-by-minute meter data from the Academic block at IIIT-Delhi. The block has 5 floors, a gross area of about 5,696 m² and central HVAC. The baseline model is fitted on 2016 and tested, out of sample, on 2017.

## Data used
| Input | Source | Use |
|---|---|---|
| Academic block mains, 1-min kW and power factor, 2016–2017 | I-BLEND (IIIT-Delhi), `acad_build_mains.csv` | Load to model; kVAh via the measured PF |
| All-building and transformer meters | I-BLEND, `all_buildings_power.csv`, `all_transformer_power.csv` | Estimate of the unmetered central plant |
| Wi-Fi occupancy counts (10-min) | I-BLEND, `ACB.csv` | Occupancy levers; check of timestamps |
| Working day / activity period | IIIT-Delhi calendar, 2016–2017 | Model inputs |
| Hourly temperature and RH | Open-Meteo archive (28.58 N, 77.29 E) | Model inputs |
| AHU share of block load (≈31%) | COMBED, Academic block, June 2014 | Size of the ventilation lever |

## Data cleaning
- Timestamps were converted to Asia/Kolkata. Absolute PF was clipped to 0.5–1.0, and hours with fewer than 45 valid minutes were dropped.
- **Clock fault found.** From 10 Jul to 28 Nov 2017 the meter's timestamps run about 5 h early: weekday load peaks appear at 04:00–06:00.
  - Cross-correlating the meter against the occupancy counts moves the best-match lag from about −1 h (Jan–Jun 2017) to −5.75 h (Aug–Oct 2017).
  - The occupancy series itself does not shift.
  - Shifting that window +5 h gave the best fit (4.5, 5, 5.5 and 6 h were tried), and that correction is applied.

## Baseline model (measurement and verification yardstick)
- **Method:** ordinary least squares with 63 terms:
  - hour of week, split by working and non-working day;
  - piecewise-linear temperature (knots 15/22/27/32/37 °C), separate for occupied hours (working day, 08:00–19:59) and other hours;
  - high-activity period;
  - relative humidity in occupied hours.
- **Fit and test:** fitted on 2016, then applied unchanged to 2017.

| Set | Resolution | n | CV(RMSE) % | NMBE % | R² |
|---|---|---|---|---|---|
| Train 2016 | hourly | 8,768 | 18.6 | 0.0 | 0.83 |
| Test 2017 | hourly | 8,593 | 21.0 | 4.6 | 0.81 |
| Test 2017 | daily | 362 | 13.0 | 4.6 | 0.76 |
| Test 2017 | monthly | 12 | 8.1 | 4.7 | 0.78 |
| Test 2017, fault window excluded | hourly | 5,277 | 20.4 | 0.8 | 0.78 |

ASHRAE Guideline 14 calibration criteria: hourly CV(RMSE) ≤ 30% and NMBE ±10%; monthly CV(RMSE) ≤ 15% and NMBE ±5%. The model passes all four on unseen 2017 data. Without the clock correction the 2017 hourly CV(RMSE) is 39.6%, a fail.

## Levers applied to 2017, hour by hour
1. **After-hours scheduling.** Applies in unoccupied hours: off-schedule, and either fewer than 25 people or no count. NEXUS removes 60% of load above 1.1 × that month's 5th-percentile hourly load.
2. **Occupancy-based ventilation.** Applies in occupied hours that have a count.
   - AHU load is taken as 31% of block load.
   - Fan speed follows occupancy ÷ design occupancy, where design occupancy is 246 people (the 2016 95th percentile). Speed is never below 60%, which keeps minimum fresh air.
   - Fan power ∝ speed^2.5, and 50% of that saving is assumed realised.
3. **Power-factor correction** to 0.99 (APFC). Under kVAh billing this cuts billed kVAh at the same kWh. The 2017 energy-weighted PF is 0.936.
4. **Peak-demand cap.** Each month's peak kVA is capped at 92% of its post-lever value by shifting load in time, with no energy cut. The most that has to move in any day is 8.9% of that day's AHU energy.

Tariff: Delhi non-domestic, ₹8.50/kVAh and ₹250/kVA/month. This is the FY2021-22 schedule; Delhi has issued no retail tariff order since. PPAC, duty and surcharges are left out, which is conservative.

## Results (2017, Academic block meter only)
| Lever | kWh saved | kVAh saved | ₹/yr |
|---|---|---|---|
| After-hours scheduling | 6,364 | 6,860 | 58,305 |
| Occupancy-based ventilation | 13,702 | 14,584 | 1,23,965 |
| Power-factor correction | – | 14,377 | 1,22,206 |
| Peak-demand cap (114 kVA-months) | – | – | 28,561 |
| **Total** | **20,066 (7.5%)** | **35,821 (12.5%)** | **3,33,038 (12.6% of ₹26.5 lakh)** |

- Average monthly peak falls from 70.4 to 60.9 kVA (−13.5%).
- **Sensitivity:**

| Case | After-hours removed | Fan saving realised | Minimum fan speed | Saving |
|---|---|---|---|---|
| Cautious | 40% | 30% | 70% | 9.7%, ₹2.57 lakh |
| Central | 60% | 50% | 60% | 12.6%, ₹3.33 lakh |
| Optimistic | 80% | 70% | 50% | 15.7%, ₹4.17 lakh |

## Central chiller plant (kept out of the headline)
- The block meter excludes the campus chiller plant. Its metered EPI is 47 kWh/m²/yr.
- Campus transformer load minus all building meters gives a change-point model, fitted on daily data with January excluded: 81 kW base + 12.1 kW per °C above 20 °C (R² 0.49). That is about 635 MWh/yr of weather-driven load in 2017.
- If 24% (this block's share of all metered buildings) to 74% (its share of the academic buildings) of the plant serves this block:
  - EPI with the plant would be 73–130 kWh/m²/yr;
  - a 3–6% plant saving would add ₹0.4–2.6 lakh/yr.

## Limits
- This is an academic building in 2016–2017, not a Grade-A office; the reference-building simulation in the prototype stays separate.
- Lever realisation rates, the 31% AHU share (from a single month in 2014) and the occupancy threshold are assumptions, shown in the sensitivity table.
- Wi-Fi counts over-count people with several devices. Occupancy is missing for Feb, parts of Mar, Nov and Dec 2017; in those hours the ventilation lever is set to zero.
- The peak-demand saving is priced on this block's own maximum, not its share of the campus billing demand.
- Comfort is protected by rule (minimum fan speed, occupied hours untouched by after-hours scheduling), not measured: the data set has no indoor temperatures.

## AI assistance
This analysis was prepared with help from Claude (Anthropic), which wrote and ran the analysis code under the team's direction. All inputs are public data sets listed above; every number here was computed from them in recorded runs.
