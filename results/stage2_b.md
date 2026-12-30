# Stage 2(b): two-step RT model (XGB, 3-seed mean)

| window | variant | RT MAE separate | RT MAE two-step | change % | DM p | seeds separate | seeds two-step |
|---|---|---|---|---|---|---|---|
| main | DA forecast as input (gate-feasible) | 108.99 | 108.60 | -0.4 | 0.823 | 108.2 / 110.0 / 109.8 | 109.5 / 107.5 / 110.6 |
| main | realised DA as input (after DA clearing) | 108.99 | 97.16 | -10.9 | 0.000 | 108.2 / 110.0 / 109.8 | 98.5 / 96.1 / 98.0 |
| second | DA forecast as input (gate-feasible) | 58.85 | 59.52 | +1.1 | 0.341 | 59.7 / 58.1 / 60.3 | 59.9 / 61.1 / 59.4 |
| second | realised DA as input (after DA clearing) | 58.85 | 49.02 | -16.7 | 0.000 | 59.7 / 58.1 / 60.3 | 49.3 / 49.3 / 49.6 |

Spread once DA is known (realised DA minus two-step RT forecast) vs the direct gate-time spread model:

| window | spread MAE direct (gate) | spread MAE with known DA | DM p |
|---|---|---|---|
| main | 84.37 | 97.16 | 0.102 |
| second | 50.15 | 49.02 | 0.326 |
