# Real-data test of the NEXUS method

`nexus_calibration.py` fits a baseline model of the IIIT-Delhi Academic block on 2016 meter data, tests it on 2017 against ASHRAE Guideline 14, and applies four NEXUS levers hour by hour to 2017.

## Get the data (all open)

| Dataset | Where | Files used |
| --- | --- | --- |
| I-BLEND (IIIT-Delhi, Rashid et al., 2019) | figshare, "I-BLEND" collection | `energy_dataset/` (acad_build_mains, all_buildings_power, all_transformer_power), `IIITD_occupancy_dataset/ACB.csv`, `iiitd_calender_schedule/` 2016–2017 |
| Open-Meteo historical weather | https://archive-api.open-meteo.com/v1/archive?latitude=28.5459&longitude=77.2732&start_date=2014-01-01&end_date=2017-12-31&hourly=temperature_2m,relative_humidity_2m&timezone=Asia%2FKolkata&format=csv | saved in the data folder as `open-meteo-*.csv` |

Put them in one folder with the same sub-folders as the I-BLEND downloads.

## Run

```bash
pip install -r requirements.txt
python nexus_calibration.py --data /path/to/Nexus_Data --out results
```

Outputs `results/baseline_validation.csv`, `results/savings_by_lever_2017.csv` and `results/summary.json`. The committed `results/` folder holds the values reported in our submission. `METHODOLOGY.md` explains every step, assumption and limit.
