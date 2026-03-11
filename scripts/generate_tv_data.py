# ── Block 1: Imports and Setup ────────────────────────────────────────────────
import numpy as np
import pandas as pd

import sys
sys.path.append('..')
from scripts.config import bursts, DECAY, DIRECT_BASE, BRANDED_SEARCH_BASE, DIRECT_TV_COEFF, BRANDED_SEARCH_COEFF

# Set working directory to the project root (assuming this script is in a 'scripts' subfolder)
import os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
os.chdir('..')
print("Working directory:", os.getcwd())

np.random.seed(42)

# ── Block 2: Week Spine ───────────────────────────────────────────────────────
N = 104
dates = pd.date_range('2022-01-01', periods=N, freq='W-MON') # Generate a weekly date range starting from January 1, 2022, for 104 weeks (2 years), with weeks starting on Monday.
week_ids = [d.strftime('%Y%W') for d in dates] # Create week identifiers in the format 'YYYYWW' (e.g., '202201' for the first week of 2022) by formatting the dates accordingly.

# ── Block 3: Burst Schedule ───────────────────────────────────────────────────
# Each burst is defined by a name, the weeks it runs, the daypart, format, station, whether it falls in a holiday period, and the range of GRPs it delivers.
""" 
bursts = [
    {'name': 'Spring_2022',  'weeks': range(10, 14), 'daypart': 'Peak',    'format': '30s', 'station': 'ITV/C4',     'holiday': 0, 'grp_range': (80,  110)},
    {'name': 'Summer_2022',  'weeks': range(23, 26), 'daypart': 'Daytime', 'format': '30s', 'station': 'C4/Sky',     'holiday': 0, 'grp_range': (60,   90)},
    {'name': 'Autumn_2022',  'weeks': range(36, 40), 'daypart': 'Peak',    'format': '30s', 'station': 'ITV/Sky',    'holiday': 0, 'grp_range': (90,  120)},
    {'name': 'PreXmas_2022', 'weeks': range(44, 49), 'daypart': 'Peak',    'format': '60s', 'station': 'ITV/C4/Sky', 'holiday': 1, 'grp_range': (120, 160)},
    {'name': 'Spring_2023',  'weeks': range(62, 65), 'daypart': 'Peak',    'format': '30s', 'station': 'ITV/C4',     'holiday': 0, 'grp_range': (80,  110)},
] 
"""

# ── Block 4: Per-Week Arrays ──────────────────────────────────────────────────
# Initialize arrays for each variable with default values, then populate them based on the burst schedule.
campaign_name   = ['Off_Air'] * N
channel_group   = ['TV'] * N
channel_obj     = ['Awareness'] * N
daypart         = ['Off_Air'] * N
tv_format       = ['Off_Air'] * N
station_mix     = ['Off_Air'] * N
is_on_air       = [0] * N
is_holiday      = [0] * N
tv_spend        = [0.0] * N
tv_spots        = [0] * N
tv_planned_grp  = [0.0] * N
pre_rating      = [0.0] * N

# Populate the arrays based on the burst schedule
for burst in bursts:
    for w in burst['weeks']:
        campaign_name[w]  = burst['name']
        daypart[w]        = burst['daypart']
        tv_format[w]      = burst['format']
        station_mix[w]    = burst['station']
        is_on_air[w]      = 1
        is_holiday[w]     = burst['holiday']
        grp               = round(np.random.uniform(*burst['grp_range']), 1) # Random GRP within the specified range for the burst
        tv_planned_grp[w] = grp
        tv_spots[w]       = int(np.random.uniform(18, 32)) # Random number of spots, typically between 20-30 for a burst week
        pre_rating[w]     = round(grp / tv_spots[w], 2) # Average rating per spot
        tv_spend[w]       = round(tv_spots[w] * pre_rating[w] * np.random.uniform(4000, 7000), 2) # Random spend based on spots and rating, with a cost per point between £4k-£7k

# ── Block 5: GRP Adstock and Halo Carry ──────────────────────────────────────
DECAY = 0.65 # Decay factor for adstock, representing the carryover effect of TV advertising on consumer awareness and behavior in subsequent weeks.

def compute_adstock(values, decay):
    adstock = [0.0] * len(values) # Initialize adstock array with zeros
    
    for i in range(len(values)):
        adstock[i] = values[i] + (decay * adstock[i-1] if i > 0 else 0) # Current week's adstock is the sum of current GRP and decayed adstock from previous week
    return adstock

tv_grp_adstock = compute_adstock(tv_planned_grp, DECAY)

peak_adstock   = max(tv_grp_adstock) # Identify the peak adstock value across all weeks to determine the threshold for halo carry
has_halo_carry = [
    1 if (is_on_air[i] == 0 and tv_grp_adstock[i] > 0.05 * peak_adstock) else 0
    for i in range(N)
] # Identify weeks with halo carry based on whether they are off-air but have adstock above 5% of the peak value.

# ── Block 6: Seasonality and Baseline ────────────────────────────────────────
month = [d.month for d in dates] # Extract the month from each date in the week spine to determine seasonality factors for each week, which will be used to adjust the baseline sales for direct and branded search channels.

# Define seasonality factors based on the month, with higher values in peak retail months (November, December) and lower values in typically slower months (January, February).
seasonality = []
for m in month:
    if m in [11, 12]:
        seasonality.append(1.45)
    elif m in [6, 7, 8]:
        seasonality.append(1.15)
    elif m in [1, 2]:
        seasonality.append(0.78)
    else:
        seasonality.append(1.0)

# Define a linear trend over the 104 weeks, starting at 1.0 and increasing to 1.28 by the end of the period, to simulate underlying organic platform growth in traffic/search over time.
trend = [1 + (i * 0.28 / (N - 1)) for i in range(N)]

DIRECT_BASE         = 1_500_000
BRANDED_SEARCH_BASE = 1_100_000

direct_baseline         = [round(DIRECT_BASE * trend[i] * seasonality[i]) for i in range(N)]
branded_search_baseline = [round(BRANDED_SEARCH_BASE * trend[i] * seasonality[i]) for i in range(N)]

# ── Block 7: Outcome Variables ────────────────────────────────────────────────

# Define coefficients for the uplift in direct sessions and branded search sessions attributable to TV advertising, based on typical marketing mix modeling findings where TV has a stronger impact on branded search due to increased brand awareness and consideration.
DIRECT_TV_COEFF         = 0.12   # 12% uplift per normalised adstock unit
BRANDED_SEARCH_COEFF    = 0.18   # 18% uplift — search responds stronger to TV

adstock_normalised = [a / peak_adstock for a in tv_grp_adstock]

# Direct Sessions Uplift — contemporaneous with adstock
direct_absolute_uplift = [
    round(direct_baseline[i] * DIRECT_TV_COEFF * adstock_normalised[i] 
          + np.random.normal(0, 15000))
    for i in range(N)
] # Add some random noise with a standard deviation of 15k to simulate variability in the uplift

direct_pct_uplift = [
    round((direct_absolute_uplift[i] / direct_baseline[i]) * 100, 2)
    for i in range(N)
] # Calculate the percentage uplift relative to the baseline for direct sessions

# Branded Search Uplift — 1 week lag on adstock
adstock_lagged = [0.0] + adstock_normalised[:-1] # Lag the adstock by one week to reflect the delayed effect of TV advertising on branded search behavior, as consumers may take some time to respond to TV ads by searching for the brand online.

branded_search_absolute_uplift = [
    round(branded_search_baseline[i] * BRANDED_SEARCH_COEFF * adstock_lagged[i]
          + np.random.normal(0, 12000))
    for i in range(N)
] # Add some random noise with a standard deviation of 12k to simulate variability in the uplift for branded search, which may be slightly less volatile than direct sessions.

branded_search_pct_uplift = [
    round((branded_search_absolute_uplift[i] / branded_search_baseline[i]) * 100, 2)
    for i in range(N)
] # Calculate the percentage uplift relative to the baseline for branded search sessions

Direct_Sessions_Total = [ direct_baseline[i] + direct_absolute_uplift[i] for i in range(N) ] # Calculate the total direct sessions by adding the baseline and the absolute uplift to get the overall sessions for each week, which reflects the combined effect of organic growth and TV advertising.

Branded_Search_Total = [ branded_search_baseline[i] + branded_search_absolute_uplift[i] for i in range(N) ] # Calculate the total branded search sessions by adding the baseline and the absolute uplift to get the overall sessions for each week, which reflects the combined effect of organic growth and TV advertising.

# ── Block 8: Assemble DataFrame ───────────────────────────────────────────────
df = pd.DataFrame({
    'Week_Start_Date':               dates,
    'Week_ID':                       week_ids,
    'TV_Campaign_Name':              campaign_name,
    'Channel_Group':                 channel_group,
    'Channel_Objective':             channel_obj,
    'TV_Daypart':                    daypart,
    'TV_Format':                     tv_format,
    'TV_Station_Mix':                station_mix,
    'Is_On_Air':                     is_on_air,
    'Is_Holiday_Campaign':           is_holiday,
    'Has_Halo_Carry':                has_halo_carry,
    'TV_Spend':                      tv_spend,
    'TV_Spots':                      tv_spots,
    'TV_Planned_GRP':                tv_planned_grp,
    'TV_Average_Spot_Pre_Rating':    pre_rating,
    'TV_GRP_Adstock':                tv_grp_adstock,
    'Direct_Sessions_Total':         Direct_Sessions_Total,
    'Direct_Sessions_Baseline':      direct_baseline,
    'Direct_Sessions_Absolute_Uplift': direct_absolute_uplift,
    'Direct_Sessions_Pct_Uplift':    direct_pct_uplift,
    'Branded_Search_Total':         Branded_Search_Total,
    'Branded_Search_Baseline':       branded_search_baseline,
    'Branded_Search_Absolute_Uplift': branded_search_absolute_uplift,
    'Branded_Search_Pct_Uplift':     branded_search_pct_uplift,
})

# ── Block 9: Export with Metadata Comments ────────────────────────────────────
metadata = [
    "# Dataset: TV Campaign Weekly Data",
    "# Project: Market Mix Modelling Portfolio",
    "# Author: Ashthika Balakrishnan",
    "# Generated: Synthetic data with causal TV -> Sessions structure",
    "# Rows: 104 weeks (2022-01-03 to 2023-12-25)",
    "# Decay: 0.65 (TV GRP adstock)",
    "# ---",
    "# Column Descriptions:",
    "# Week_Start_Date          : Monday date of the week (ISO format)",
    "# Week_ID                  : Year and week number string (YYYYWW)",
    "# TV_Campaign_Name         : Objective-based burst name or Off_Air",
    "# Channel_Group            : Always TV for this table",
    "# Channel_Objective        : Always Awareness for TV",
    "# TV_Daypart               : Peak / Daytime / Off_Air",
    "# TV_Format                : Spot length in seconds (30s / 60s) or Off_Air",
    "# TV_Station_Mix           : Broadcaster combination for the burst",
    "# Is_On_Air                : 1 if TV was active that week, 0 otherwise",
    "# Is_Holiday_Campaign      : 1 if burst falls in a holiday trading period",
    "# Has_Halo_Carry           : 1 if adstock still above 5pct of peak while off-air",
    "# TV_Spend                 : Estimated TV spend in GBP for the week",
    "# TV_Spots                 : Number of individual ad airings that week",
    "# TV_Planned_GRP           : Pre-buy estimated gross rating points",
    "# TV_Average_Spot_Pre_Rating: Planned average rating per spot (GRP / Spots)",
    "# TV_GRP_Adstock           : Geometric adstock of TV_Planned_GRP at decay=0.65",
    "# Direct_Sessions_Total     : Total estimated direct sessions for the week (baseline + uplift)",
    "# Direct_Sessions_Baseline : Estimated sessions without any TV effect",
    "# Direct_Sessions_Absolute_Uplift: Extra sessions attributed to TV adstock",
    "# Direct_Sessions_Pct_Uplift: Absolute uplift as pct of baseline",
    "# Branded_Search_Total     : Total estimated branded search sessions for the week (baseline + uplift)",
    "# Branded_Search_Baseline  : Estimated branded search sessions without TV",
    "# Branded_Search_Absolute_Uplift: Extra branded search sessions (1 week lag)",
    "# Branded_Search_Pct_Uplift: Absolute uplift as pct of branded search baseline",
    "# ---",
]

output_path = 'data/raw/tv_data.csv' # Define the output path for the CSV file where the generated data will be saved. Adjust the path if necessary to fit your project structure.

# Write the metadata comments to the top of the CSV file, then append the DataFrame content below it. This way, anyone opening the CSV file can immediately understand the context and structure of the data without needing to refer back to documentation.
with open(output_path, 'w') as f:
    for line in metadata:
        f.write(line + '\n')

df.to_csv(output_path, index=False, mode='a')
print(f"Saved {len(df)} rows with metadata to {output_path}")

print(df.head())
