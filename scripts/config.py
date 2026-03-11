# ── config.py — shared project configuration ──────────────────────────────────
bursts = [
    {'name': 'Brand_Awareness_Spring_2022',       'weeks': range(10, 14), 'daypart': 'Peak',    'format': '30s', 'station': 'ITV/C4',     'holiday': 0, 'grp_range': (80,  110)},
    {'name': 'Category_Consideration_Summer_2022', 'weeks': range(23, 26), 'daypart': 'Daytime', 'format': '30s', 'station': 'C4/Sky',     'holiday': 0, 'grp_range': (60,   90)},
    {'name': 'Reactivation_Autumn_2022',           'weeks': range(36, 40), 'daypart': 'Peak',    'format': '30s', 'station': 'ITV/Sky',    'holiday': 0, 'grp_range': (90,  120)},
    {'name': 'Peak_Trading_PreXmas_2022',          'weeks': range(44, 49), 'daypart': 'Peak',    'format': '60s', 'station': 'ITV/C4/Sky', 'holiday': 1, 'grp_range': (120, 160)},
    {'name': 'Brand_Awareness_Spring_2023',        'weeks': range(62, 65), 'daypart': 'Peak',    'format': '30s', 'station': 'ITV/C4',     'holiday': 0, 'grp_range': (80,  110)},
]

DECAY = 0.65
DIRECT_BASE = 1_500_000
BRANDED_SEARCH_BASE = 1_100_000
DIRECT_TV_COEFF = 0.12
BRANDED_SEARCH_COEFF = 0.18