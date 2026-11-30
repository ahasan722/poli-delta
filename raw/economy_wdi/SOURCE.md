# Economy: national series

`wdi_bgd.txt`: World Bank, World Development Indicators, Bangladesh, 1972 to 2025, read from the API
(https://api.worldbank.org/v2/country/BGD/indicator/<code>) on 30 November 2026 (database updated 11 November 2026).
One line per series: key | first year | values by year (blank where the Bank has none). Values in US$ and people are in millions.
The indicator codes are in `pipeline/make_economy.py`.
