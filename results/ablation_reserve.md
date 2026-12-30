# Reserve-forecast ablation (plan amendment 3, exploratory)

Change = MAE without the two reserve forecasts relative to the full model (+ = removing reserves hurts).
DM: HAC lag 7 on daily-mean absolute errors. Rule: reserves matter if +1 % and p<0.05 in both windows.

| window | model | target | MAE full | MAE no reserves | change % | DM z | p |
|---|---|---|---|---|---|---|---|
| main | lear | DA | 75.34 | 68.16 | -9.5 | -2.11 | 0.035 |
| main | lear | RT | 116.95 | 116.40 | -0.5 | -2.53 | 0.012 |
| main | lear | S | 84.23 | 84.51 | +0.3 | 1.29 | 0.196 |
| main | xgb | DA | 65.09 | 65.95 | +1.3 | 1.06 | 0.288 |
| main | xgb | RT | 108.25 | 111.43 | +2.9 | 2.85 | 0.004 |
| main | xgb | S | 84.25 | 87.92 | +4.3 | 2.54 | 0.011 |
| second | lear | DA | 56.83 | 56.16 | -1.2 | -3.16 | 0.002 |
| second | lear | RT | 66.80 | 71.95 | +7.7 | 1.88 | 0.060 |
| second | lear | S | 51.96 | 51.99 | +0.1 | 0.47 | 0.638 |
| second | xgb | DA | 44.18 | 45.17 | +2.2 | 1.72 | 0.086 |
| second | xgb | RT | 59.74 | 61.66 | +3.2 | 1.66 | 0.096 |
| second | xgb | S | 50.84 | 49.84 | -2.0 | -2.78 | 0.005 |
