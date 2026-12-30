# XGB reserve ablation, seed replication (exploratory)

Seeds 0, 1, 2 change the 20 random configurations and the trees. 'mean' = 3-seed mean forecast.
Change = no-reserve vs full (+ = removing reserves hurts). DM HAC lag 7 on daily-mean absolute errors.

| window | target | full MAE s0 / s1 / s2 | no-res MAE s0 / s1 / s2 | change % s0 / s1 / s2 | full mean | no-res mean | change % (mean) | DM z | p |
|---|---|---|---|---|---|---|---|---|---|
| main | DA | 65.09 / 65.56 / 67.13 | 65.95 / 64.77 / 65.57 | +1.3 / -1.2 / -2.3 | 65.63 | 65.12 | -0.8 | -1.65 | 0.098 |
| main | RT | 108.25 / 109.99 / 109.83 | 111.43 / 109.87 / 109.38 | +2.9 / -0.1 / -0.4 | 108.99 | 109.77 | +0.7 | 1.85 | 0.064 |
| main | S | 84.25 / 84.95 / 84.86 | 87.92 / 84.78 / 85.73 | +4.3 / -0.2 / +1.0 | 84.37 | 85.78 | +1.7 | 2.52 | 0.012 |
| second | DA | 44.18 / 45.83 / 43.91 | 45.17 / 44.68 / 43.98 | +2.2 / -2.5 / +0.2 | 44.34 | 44.21 | -0.3 | -0.21 | 0.837 |
| second | RT | 59.74 / 58.10 / 60.29 | 61.66 / 59.20 / 58.64 | +3.2 / +1.9 / -2.7 | 58.85 | 59.13 | +0.5 | 0.56 | 0.573 |
| second | S | 50.84 / 50.14 / 50.44 | 49.84 / 50.72 / 50.33 | -2.0 / +1.2 / -0.2 | 50.15 | 49.96 | -0.4 | -1.61 | 0.107 |
