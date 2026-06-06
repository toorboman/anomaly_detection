# SoS Anomaly Detection

## Overview

This repository contains a solution for detecting anomalous respondent activity in SoS search query data.

The goal is to identify respondents whose contribution to the daily OTS of a brand is abnormally high and may distort brand popularity metrics.

The anomaly trigger level is:

SubjectID + researchdate + BrandID + CategoryDelivery

The removal unit is:

SubjectID + researchdate

If a respondent is detected as anomalous for at least one brand on a specific day, all activity of that respondent for that day is removed.

## Data Filtering

Only rows satisfying the following conditions are used:

- BrandinDelivery = 1
- CategoryDelivery is not empty

## Daily OTS Calculation

daily_ots = Weight * count_rows

where:
- Weight is the respondent daily weight
- count_rows is the number of search queries associated with the respondent, brand and day

## Brand-Day Contribution

brand_day_share = daily_ots / total_brand_day_ots

## Statistical Baseline

The algorithm uses:
- Median
- MAD (Median Absolute Deviation)
- 99.5% Quantile

Statistics are computed on BrandID + CategoryDelivery.

For rare brands the algorithm falls back to category-level and then global statistics.

## Anomaly Detection

robust_z = (daily_ots - median) / (1.4826 × MAD)

A record is considered anomalous only if:
- daily_ots >= ots_threshold
- brand_day_share >= share_threshold

## Output Files

anomalies.csv:
- SubjectID
- researchdate

anomaly_reasons.csv:
- SubjectID
- researchdate
- BrandID
- Brand
- CategoryDelivery
- daily_ots
- brand_day_share
- score
- threshold
- reason

## Generated Plots

- output/plots/total_ots_before_after.png
- output/plots/category_ots_change.png
- output/plots/daily_anomaly_count.png

## Requirements

pip install -r requirements.txt

Required libraries:
- pandas
- numpy
- matplotlib
- pyarrow

## Running the Solution

python solution_Gorbov_Georgii_SHAD-111.py
# SoS Anomaly Detection

## Overview

This repository contains a solution for detecting anomalous respondent activity in SoS search query data.

The goal is to identify respondents whose contribution to the daily OTS of a brand is abnormally high and may distort brand popularity metrics.

The anomaly trigger level is:

SubjectID + researchdate + BrandID + CategoryDelivery

The removal unit is:

SubjectID + researchdate

If a respondent is detected as anomalous for at least one brand on a specific day, all activity of that respondent for that day is removed.

## Data Filtering

Only rows satisfying the following conditions are used:

- BrandinDelivery = 1
- CategoryDelivery is not empty

## Daily OTS Calculation

daily_ots = Weight * count_rows

where:
- Weight is the respondent daily weight
- count_rows is the number of search queries associated with the respondent, brand and day

## Brand-Day Contribution

brand_day_share = daily_ots / total_brand_day_ots

## Statistical Baseline

The algorithm uses:
- Median
- MAD (Median Absolute Deviation)
- 99.5% Quantile

Statistics are computed on BrandID + CategoryDelivery.

For rare brands the algorithm falls back to category-level and then global statistics.

## Anomaly Detection

robust_z = (daily_ots - median) / (1.4826 × MAD)

A record is considered anomalous only if:
- daily_ots >= ots_threshold
- brand_day_share >= share_threshold

## Output Files

anomalies.csv:
- SubjectID
- researchdate

anomaly_reasons.csv:
- SubjectID
- researchdate
- BrandID
- Brand
- CategoryDelivery
- daily_ots
- brand_day_share
- score
- threshold
- reason

## Generated Plots

- output/plots/total_ots_before_after.png
- output/plots/category_ots_change.png
- output/plots/daily_anomaly_count.png

## Requirements

pip install -r requirements.txt

Required libraries:
- pandas
- numpy
- matplotlib
- pyarrow

## Running the Solution

python solution_Gorbov_Georgii_SHAD-111.py
# SoS Anomaly Detection

## Overview

This repository contains a solution for detecting anomalous respondent activity in SoS search query data.

The goal is to identify respondents whose contribution to the daily OTS of a brand is abnormally high and may distort brand popularity metrics.

The anomaly trigger level is:

SubjectID + researchdate + BrandID + CategoryDelivery

The removal unit is:

SubjectID + researchdate

If a respondent is detected as anomalous for at least one brand on a specific day, all activity of that respondent for that day is removed.

## Data Filtering

Only rows satisfying the following conditions are used:

- BrandinDelivery = 1
- CategoryDelivery is not empty

## Daily OTS Calculation

daily_ots = Weight * count_rows

where:
- Weight is the respondent daily weight
- count_rows is the number of search queries associated with the respondent, brand and day

## Brand-Day Contribution

brand_day_share = daily_ots / total_brand_day_ots

## Statistical Baseline

The algorithm uses:
- Median
- MAD (Median Absolute Deviation)
- 99.5% Quantile

Statistics are computed on BrandID + CategoryDelivery.

For rare brands the algorithm falls back to category-level and then global statistics.

## Anomaly Detection

robust_z = (daily_ots - median) / (1.4826 × MAD)

A record is considered anomalous only if:
- daily_ots >= ots_threshold
- brand_day_share >= share_threshold

## Output Files

anomalies.csv:
- SubjectID
- researchdate

anomaly_reasons.csv:
- SubjectID
- researchdate
- BrandID
- Brand
- CategoryDelivery
- daily_ots
- brand_day_share
- score
- threshold
- reason

## Generated Plots

- output/plots/total_ots_before_after.png
- output/plots/category_ots_change.png
- output/plots/daily_anomaly_count.png

## Requirements

pip install -r requirements.txt

Required libraries:
- pandas
- numpy
- matplotlib
- pyarrow

## Running the Solution

python solution_Gorbov_Georgii_SHAD-111.py
K# SoS Anomaly Detection

## Overview

This repository contains a solution for detecting anomalous respondent activity in SoS search query data.

The goal is to identify respondents whose contribution to the daily OTS of a brand is abnormally high and may distort brand popularity metrics.

The anomaly trigger level is:

SubjectID + researchdate + BrandID + CategoryDelivery

The removal unit is:

SubjectID + researchdate

If a respondent is detected as anomalous for at least one brand on a specific day, all activity of that respondent for that day is removed.

## Data Filtering

Only rows satisfying the following conditions are used:

- BrandinDelivery = 1
- CategoryDelivery is not empty

## Daily OTS Calculation

daily_ots = Weight * count_rows

where:
- Weight is the respondent daily weight
- count_rows is the number of search queries associated with the respondent, brand and day

## Brand-Day Contribution

brand_day_share = daily_ots / total_brand_day_ots

## Statistical Baseline

The algorithm uses:
- Median
- MAD (Median Absolute Deviation)
- 99.5% Quantile

Statistics are computed on BrandID + CategoryDelivery.

For rare brands the algorithm falls back to category-level and then global statistics.

## Anomaly Detection

robust_z = (daily_ots - median) / (1.4826 × MAD)

A record is considered anomalous only if:
- daily_ots >= ots_threshold
- brand_day_share >= share_threshold

## Output Files

anomalies.csv:
- SubjectID
- researchdate

anomaly_reasons.csv:
- SubjectID
- researchdate
- BrandID
- Brand
- CategoryDelivery
- daily_ots
- brand_day_share
- score
- threshold
- reason

## Generated Plots

- output/plots/total_ots_before_after.png
- output/plots/category_ots_change.png
- output/plots/daily_anomaly_count.png

## Requirements

pip install -r requirements.txt

Required libraries:
- pandas
- numpy
- matplotlib
- pyarrow

## Running the Solution

python solution_Gorbov_Georgii_SHAD-111.py
