# Round 1 baselines (CNY/MWh)

| window   | target   | model     |    n |    MAE |   RMSE | ref    |   vs_ref_pct | dm_p    |   sign_acc |   bal_acc |
|:---------|:---------|:----------|-----:|-------:|-------:|:-------|-------------:|:--------|-----------:|----------:|
| main     | DA       | xgb       | 3624 |  65.09 |  96.56 | naive7 |        -28.3 | 4.7e-06 |    nan     |   nan     |
| main     | DA       | lear      | 3624 |  75.34 | 111.41 | naive7 |        -17   | 5.1e-02 |    nan     |   nan     |
| main     | DA       | naive7    | 3624 |  90.76 | 125.53 | nan    |        nan   |         |    nan     |   nan     |
| main     | RT       | xgb       | 3624 | 108.25 | 186.46 | naive7 |        -21.4 | 8.1e-06 |    nan     |   nan     |
| main     | RT       | lear      | 3624 | 116.95 | 195.61 | naive7 |        -15   | 5.4e-03 |    nan     |   nan     |
| main     | RT       | naive7    | 3624 | 137.65 | 206.69 | nan    |        nan   |         |    nan     |   nan     |
| main     | S        | lear      | 3624 |  84.23 | 145.28 | zero   |         -0.5 | 7.5e-01 |      0.586 |     0.514 |
| main     | S        | xgb       | 3624 |  84.25 | 145.66 | zero   |         -0.5 | 7.9e-01 |      0.583 |     0.523 |
| main     | S        | zero      | 3624 |  84.67 | 143.41 | nan    |        nan   |         |    nan     |   nan     |
| main     | S        | xgb_diff  | 3624 |  88.78 | 148.55 | zero   |          4.9 | 4.3e-02 |      0.567 |     0.515 |
| main     | S        | lear_diff | 3624 |  89.83 | 146.92 | zero   |          6.1 | 4.1e-02 |      0.612 |     0.558 |
| main     | S        | naive7    | 3624 | 114.72 | 184.1  | zero   |         35.5 | 1.7e-06 |      0.602 |     0.584 |
| second   | DA       | xgb       | 2952 |  44.18 |  62.48 | naive7 |        -39   | 6.3e-04 |    nan     |   nan     |
| second   | DA       | lear      | 2952 |  56.83 | 116.17 | naive7 |        -21.6 | 8.0e-02 |    nan     |   nan     |
| second   | DA       | naive7    | 2952 |  72.46 | 104.8  | nan    |        nan   |         |    nan     |   nan     |
| second   | RT       | xgb       | 2952 |  59.74 |  99.39 | naive7 |        -37.7 | 3.8e-06 |    nan     |   nan     |
| second   | RT       | lear      | 2952 |  66.8  | 104.43 | naive7 |        -30.3 | 7.9e-04 |    nan     |   nan     |
| second   | RT       | naive7    | 2952 |  95.89 | 146.52 | nan    |        nan   |         |    nan     |   nan     |
| second   | S        | xgb       | 2952 |  50.84 |  92.14 | zero   |         -3.1 | 8.1e-02 |      0.625 |     0.56  |
| second   | S        | lear      | 2952 |  51.96 |  91.53 | zero   |         -0.9 | 5.1e-01 |      0.61  |     0.569 |
| second   | S        | zero      | 2952 |  52.44 |  92.96 | nan    |        nan   |         |    nan     |   nan     |
| second   | S        | xgb_diff  | 2952 |  53.32 |  93.34 | zero   |          1.7 | 3.6e-01 |      0.612 |     0.576 |
| second   | S        | lear_diff | 2952 |  68.22 | 135.52 | zero   |         30.1 | 1.7e-03 |      0.558 |     0.563 |
| second   | S        | naive7    | 2952 |  74.56 | 121.95 | zero   |         42.2 | 9.3e-09 |      0.559 |     0.539 |
