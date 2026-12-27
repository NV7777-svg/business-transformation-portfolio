# Source manifest

|Product|Source and scope|Terms and handling|
|---|---|---|
|FLOW|B.F. van Dongen, [BPI Challenge 2019](https://icpmconference.org/2019/icpm-2019/contests-challenges/bpi-challenge-2019/), [official CSV](https://icpmconference.org/wp-content/uploads/BPIChallenge2019CSV.zip)|CC BY 4.0. Events were filtered, ordered and aggregated. Local analysis only. No original values used as spend.|
|OPTIMA|[NYC TLC](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page), Yellow January–March 2024 and zone lookup|Historical pickups only. Check city terms before release.|
|MARGIN and STOCKIQ|Daqing Chen (2012), [Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii), DOI 10.24432/C5CG6D|[CC BY 4.0](https://archive.ics.uci.edu/dataset/502/online+retail+ii). Cleaned, categorized and aggregated for analysis. STOCKIQ uses this authorized fallback.|
|RESOLVE|[NYC 311 dataset guide](https://www.nyc.gov/opendata/news/all-news/311-Service-Requests-Updates), January 2024 Manhattan DSNY target|Historical-mode cohort and field mapping verified locally Dec 27, 2026; published examples remain synthetic. See [validation](projects/resolve/docs/evaluation.md#historical-source-replay). Verify city terms before redistributing.|

Each project records SHA-256 for completed historical inputs in artifacts/data_quality.json. The input files are absent from the distribution. No software license assigned.
