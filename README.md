# Malaysia Cost of Living Explorer

**[Open the live dashboard](https://mloqiii.github.io/malaysia-cost-of-living/)**

Which states and types of spending are getting more expensive fastest, and did household income keep up?

## Findings
Figures are to November 2026. The dashboard refreshes monthly, so it may show newer ones.
- Over five years, prices rose most in **Putrajaya (14.9%)** and least in **Kelantan (5.7%)**
- In Selangor, eating out and hotels rose 22.3% and food 21.5%, while phone and internet fell 6.6%
- From 2022 to 2024, median household income outpaced prices in every state except **Pahang**

## Method
- Monthly price indices for 16 states and 13 spending categories are read directly from OpenDOSM, and checked for missing months
- Calculated yearly inflation is tested against the official published figures
- Three simple forecasts were tested from 131 past months. Five-year average growth had the smallest error (1.53 percentage points at 12 months), and past errors set the forecast range
- GitHub Actions rebuilds the dashboard every month

## Limits
The index shows how fast prices change, not how high they are, so it cannot say which state is cheapest.

## Run it
```bash
pip install -r requirements.txt
python analysis.py   # writes site/index.html
python -m pytest
```

Data: Department of Statistics Malaysia via [OpenDOSM](https://open.dosm.gov.my) (CC BY 4.0).

**Muhammad Luqman** · [LinkedIn](https://linkedin.com/in/luqman-rose)
