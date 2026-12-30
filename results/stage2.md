# Stage 2: relation between day-ahead and real-time forecasts

Out-of-sample forecasts only. S = DA - RT. XGB = mean of seeds 0-2; TF = day-token Transformer (3 seeds).

## (a) DA and RT forecast errors

| window | model | corr(eDA, eRT) | sd eDA | sd eRT | sd implied-spread error | covariance offset share |
|---|---|---|---|---|---|---|
| main | xgb3 | 0.62 | 96.8 | 183.5 | 145.5 | 0.51 |
| main | tf | 0.62 | 100.9 | 185.7 | 146.3 | 0.52 |
| second | xgb3 | 0.41 | 61.7 | 98.3 | 91.9 | 0.37 |
| second | tf | 0.38 | 60.7 | 100.1 | 95.6 | 0.33 |

Covariance offset share = 2 cov / (var eDA + var eRT): the part of the two error variances cancelled in the difference.

Correlation by hour (XGB):

| window | 00 | 01 | 02 | 03 | 04 | 05 | 06 | 07 | 08 | 09 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 | 22 | 23 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| main | 0.82 | 0.84 | 0.85 | 0.79 | 0.78 | 0.76 | 0.72 | 0.65 | 0.57 | 0.57 | 0.52 | 0.51 | 0.40 | 0.46 | 0.53 | 0.55 | 0.65 | 0.61 | 0.42 | 0.47 | 0.47 | 0.61 | 0.66 | 0.78 |
| second | 0.53 | 0.55 | 0.60 | 0.52 | 0.58 | 0.68 | 0.59 | 0.58 | 0.62 | 0.46 | 0.44 | 0.35 | 0.50 | 0.36 | 0.32 | 0.33 | 0.37 | 0.44 | 0.53 | 0.25 | 0.27 | 0.26 | 0.36 | 0.38 |

Spearman correlation of each error with gate-feasible drivers (XGB):

| window | driver | rho eDA | rho eRT |
|---|---|---|---|
| main | load forecast | -0.39 | -0.34 |
| main | net load forecast | -0.43 | -0.36 |
| main | PV forecast | 0.12 | 0.07 |
| main | wind forecast | 0.18 | 0.09 |
| main | hydro forecast | -0.20 | -0.12 |
| main | reserve up forecast | 0.19 | 0.28 |
| main | maintenance capacity | 0.00 | -0.03 |
| main | DA nodal price D-1 | -0.40 | -0.29 |
| main | spread D-7..D-13 mean | 0.35 | 0.36 |
| second | load forecast | -0.13 | -0.23 |
| second | net load forecast | -0.13 | -0.24 |
| second | PV forecast | 0.09 | -0.03 |
| second | wind forecast | -0.01 | 0.15 |
| second | hydro forecast | 0.09 | -0.05 |
| second | reserve up forecast | -0.02 | -0.20 |
| second | maintenance capacity | -0.40 | -0.19 |
| second | DA nodal price D-1 | -0.30 | -0.21 |
| second | spread D-7..D-13 mean | 0.24 | 0.14 |

## (c) Implied spread versus direct spread model

| window | model | MAE implied | MAE direct | DM p | sd implied | sd direct | sd actual | sign acc implied | sign acc direct | disagree share | implied right when disagree | mean abs S disagree / agree |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| main | xgb3 | 87.87 | 84.37 | 0.000 | 30.8 | 18.4 | 143.3 | 0.573 | 0.589 | 0.21 | 0.46 | 80 / 86 |
| main | tf | 89.17 | 83.49 | 0.000 | 43.8 | 20.2 | 143.3 | 0.570 | 0.592 | 0.27 | 0.46 | 86 / 84 |
| second | xgb3 | 52.61 | 50.15 | 0.000 | 28.3 | 14.6 | 93.0 | 0.623 | 0.634 | 0.18 | 0.47 | 50 / 53 |
| second | tf | 57.50 | 51.87 | 0.000 | 41.0 | 17.5 | 93.0 | 0.614 | 0.608 | 0.19 | 0.51 | 59 / 51 |

## (d) When do DA and RT diverge? (actual spread, test windows)

| window | factor | level | mean S | mean abs S | share DA > RT | n |
|---|---|---|---|---|---|---|
| main | load forecast | low | 18.7 | 51.0 | 0.68 | 1208 |
| main | load forecast | mid | -1.6 | 63.7 | 0.62 | 1208 |
| main | load forecast | high | -36.4 | 139.3 | 0.50 | 1208 |
| main | net load forecast | low | 22.8 | 54.5 | 0.69 | 1208 |
| main | net load forecast | mid | -5.9 | 60.9 | 0.62 | 1208 |
| main | net load forecast | high | -36.1 | 138.6 | 0.50 | 1208 |
| main | PV forecast | low | -17.6 | 64.5 | 0.61 | 1208 |
| main | PV forecast | mid | -7.6 | 96.6 | 0.56 | 1208 |
| main | PV forecast | high | 5.9 | 92.8 | 0.63 | 1208 |
| main | wind forecast | low | 13.2 | 81.5 | 0.60 | 1208 |
| main | wind forecast | mid | -28.7 | 98.8 | 0.56 | 1208 |
| main | wind forecast | high | -3.8 | 73.7 | 0.65 | 1208 |
| main | hydro forecast | low | -9.7 | 60.8 | 0.63 | 1208 |
| main | hydro forecast | mid | -5.6 | 75.2 | 0.59 | 1208 |
| main | hydro forecast | high | -4.0 | 118.0 | 0.58 | 1208 |
| main | reserve up forecast | low | 6.5 | 70.4 | 0.61 | 1208 |
| main | reserve up forecast | mid | -62.8 | 115.1 | 0.42 | 1208 |
| main | reserve up forecast | high | 37.1 | 68.5 | 0.77 | 1208 |
| main | maintenance capacity | low | 18.7 | 67.1 | 0.68 | 1208 |
| main | maintenance capacity | mid | -3.5 | 82.6 | 0.54 | 1208 |
| main | maintenance capacity | high | -34.5 | 104.3 | 0.59 | 1208 |
| main | DA nodal price D-1 | low | 23.2 | 62.9 | 0.70 | 1208 |
| main | DA nodal price D-1 | mid | -13.0 | 53.7 | 0.59 | 1208 |
| main | DA nodal price D-1 | high | -29.4 | 137.3 | 0.52 | 1208 |
| main | spread D-7..D-13 mean | low | -60.4 | 128.0 | 0.46 | 1208 |
| main | spread D-7..D-13 mean | mid | 14.4 | 49.0 | 0.68 | 1208 |
| main | spread D-7..D-13 mean | high | 26.8 | 77.1 | 0.67 | 1208 |
| main | hour block | 00-06 | -16.3 | 54.9 | 0.62 | 906 |
| main | hour block | 06-10 | -8.9 | 70.8 | 0.58 | 604 |
| main | hour block | 10-14 | 3.0 | 95.0 | 0.62 | 604 |
| main | hour block | 14-18 | 0.6 | 87.5 | 0.61 | 604 |
| main | hour block | 18-22 | -0.9 | 143.0 | 0.59 | 604 |
| main | hour block | 22-24 | -15.7 | 58.6 | 0.58 | 302 |
| main | month | 2025-12 | 21.2 | 50.8 | 0.72 | 744 |
| main | month | 2026-01 | 38.1 | 67.1 | 0.78 | 744 |
| main | month | 2026-02 | 22.5 | 68.1 | 0.62 | 672 |
| main | month | 2026-03 | -21.8 | 67.3 | 0.48 | 744 |
| main | month | 2026-04 | -92.0 | 171.3 | 0.39 | 720 |
| main | workday | non-workday | -18.1 | 89.3 | 0.55 | 1152 |
| main | workday | workday | -1.0 | 82.5 | 0.63 | 2472 |
| second | load forecast | low | 4.2 | 42.7 | 0.59 | 984 |
| second | load forecast | mid | -6.5 | 46.1 | 0.57 | 984 |
| second | load forecast | high | 6.0 | 68.5 | 0.65 | 984 |
| second | net load forecast | low | 6.3 | 45.5 | 0.59 | 984 |
| second | net load forecast | mid | -3.4 | 42.3 | 0.60 | 984 |
| second | net load forecast | high | 0.9 | 69.4 | 0.62 | 984 |
| second | PV forecast | low | -6.8 | 49.2 | 0.56 | 984 |
| second | PV forecast | mid | -4.7 | 55.8 | 0.57 | 984 |
| second | PV forecast | high | 15.3 | 52.4 | 0.68 | 984 |
| second | wind forecast | low | -15.7 | 57.3 | 0.52 | 984 |
| second | wind forecast | mid | 0.6 | 48.9 | 0.62 | 984 |
| second | wind forecast | high | 18.9 | 51.2 | 0.66 | 984 |
| second | hydro forecast | low | 5.5 | 39.2 | 0.58 | 984 |
| second | hydro forecast | mid | 4.8 | 51.4 | 0.60 | 984 |
| second | hydro forecast | high | -6.5 | 66.7 | 0.63 | 984 |
| second | reserve up forecast | low | 9.0 | 48.7 | 0.65 | 984 |
| second | reserve up forecast | mid | 6.1 | 30.9 | 0.61 | 984 |
| second | reserve up forecast | high | -11.3 | 77.7 | 0.54 | 984 |
| second | maintenance capacity | low | 11.7 | 36.1 | 0.68 | 984 |
| second | maintenance capacity | mid | -1.2 | 50.6 | 0.61 | 984 |
| second | maintenance capacity | high | -6.7 | 70.6 | 0.52 | 984 |
| second | DA nodal price D-1 | low | 5.5 | 34.1 | 0.57 | 984 |
| second | DA nodal price D-1 | mid | 0.9 | 42.4 | 0.64 | 984 |
| second | DA nodal price D-1 | high | -2.6 | 80.9 | 0.59 | 984 |
| second | spread D-7..D-13 mean | low | -10.4 | 70.7 | 0.54 | 984 |
| second | spread D-7..D-13 mean | mid | 1.3 | 42.8 | 0.59 | 984 |
| second | spread D-7..D-13 mean | high | 13.0 | 43.8 | 0.67 | 984 |
| second | hour block | 00-06 | -1.7 | 43.1 | 0.57 | 738 |
| second | hour block | 06-10 | 7.8 | 29.7 | 0.58 | 492 |
| second | hour block | 10-14 | 8.0 | 52.7 | 0.64 | 492 |
| second | hour block | 14-18 | 20.2 | 66.5 | 0.70 | 492 |
| second | hour block | 18-22 | -23.9 | 78.1 | 0.55 | 492 |
| second | hour block | 22-24 | -3.8 | 46.2 | 0.58 | 246 |
| second | month | 2025-07 | 10.6 | 50.5 | 0.68 | 744 |
| second | month | 2025-08 | 11.7 | 27.9 | 0.68 | 744 |
| second | month | 2025-09 | -14.1 | 54.0 | 0.51 | 720 |
| second | month | 2025-10 | -3.6 | 77.4 | 0.54 | 744 |
| second | workday | non-workday | -15.4 | 49.2 | 0.52 | 912 |
| second | workday | workday | 8.7 | 53.9 | 0.64 | 2040 |
