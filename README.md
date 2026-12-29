# Guangdong day-ahead vs real-time price spread: an open benchmark

**Status: in progress (started 2026-12-30). No results yet.**

This project studies how well the hourly spread between the day-ahead and the real-time
uniform settlement-point prices of the Guangdong spot market can be forecast at the
day-ahead gate (D−1 12:30), which inputs carry that information, and what a simple bounded
declaration rule would have earned. Everything is open: code (MIT), forecasts and results
(CC BY 4.0), and the data are the openly licensed GD-Spot v1.1 dataset.

- Research plan, written before any model was fitted: [PLAN.md](PLAN.md)
- Website (results, once available): https://houmianbaogithub.github.io/guangdong-epf-benchmark/

## Data

Liu, H. et al. (2026). *A multi-source benchmark dataset for day-ahead electricity-price
forecasting in the Guangdong spot market* (GD-Spot), version 1.1. Zenodo.
https://doi.org/10.5281/zenodo.23856339. Licence CC BY 4.0. Market data supplied by the
data provider and curated by the GD-Spot authors; weather: DWD ICON Global via Open-Meteo
(CC BY 4.0); calendar: chinesecalendar; typhoon tracks: IBTrACS v04r01 (NOAA/NCEI).
See the dataset's RIGHTS.md for full attribution.

```
python src/fetch_data.py      # downloads and checks the dataset into data/raw/
```

## Licence

Code: MIT (LICENSE). Our forecasts, tables and figures: CC BY 4.0. The dataset keeps its
own terms.

---

# 广东日前与实时电价价差：开放基准研究

**状态：进行中（2026-12-30 开始），尚无结果。**

本项目研究：在日前申报截止时刻（D−1 日 12:30），广东现货市场日前与实时统一结算点电价之间的
逐小时价差能预测到什么程度、哪些输入包含这部分信息，以及一个有上限的简单申报调整规则能带来多少收益。
代码（MIT）、预测和结果（CC BY 4.0）全部公开；数据使用以 CC BY 4.0 发布的 GD-Spot v1.1。
研究计划在拟合任何模型之前写好，见 [PLAN.md](PLAN.md)。
