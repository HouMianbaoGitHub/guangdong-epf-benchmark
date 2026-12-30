# TF reserve-forecast ablation (amendment 3, exploratory)

ablation: no-reserve TF vs full TF, both on GPU with the round-2 tuned hyperparameters (+ = removing reserves hurts).
device: GPU full TF vs round-2 CPU TF (reference for run-to-run noise). DM: HAC lag 7 on daily-mean absolute errors.

| kind | window | target | MAE ref | MAE alt | change % | DM z | p |
|---|---|---|---|---|---|---|---|
| ablation | main | DA | 67.53 | 69.73 | +3.2 | 1.94 | 0.052 |
| device | main | DA | 68.83 | 67.53 | -1.9 | -1.59 | 0.112 |
| ablation | main | RT | 113.68 | 113.37 | -0.3 | -0.35 | 0.729 |
| device | main | RT | 112.92 | 113.68 | +0.7 | 1.20 | 0.228 |
| ablation | main | S | 83.46 | 83.75 | +0.3 | 1.09 | 0.277 |
| device | main | S | 83.49 | 83.46 | -0.0 | -0.10 | 0.918 |
| ablation | second | DA | 43.33 | 41.09 | -5.2 | -1.43 | 0.153 |
| device | second | DA | 44.28 | 43.33 | -2.2 | -1.59 | 0.112 |
| ablation | second | RT | 60.55 | 59.54 | -1.7 | -1.24 | 0.216 |
| device | second | RT | 60.84 | 60.55 | -0.5 | -0.49 | 0.621 |
| ablation | second | S | 51.74 | 51.97 | +0.4 | 0.54 | 0.588 |
| device | second | S | 51.87 | 51.74 | -0.3 | -0.51 | 0.609 |
