"""Reproduce analytical tables; no camera, model API, or power measurements."""
import json
import math
import subprocess
import sys

REVISION = 'c508ad9dc9d49997286293a27ac3cb1b7ea41cb4'
repo = sys.argv[1] if len(sys.argv) > 1 else '/home/mukul/Main/Projects/NAZAR_AI'

def source(path):
    return subprocess.check_output(['git', '-C', repo, 'show', f'{REVISION}:{path}'], text=True)

single = source('app/pages/realtimeStreamPage/page.tsx')
multi = source('components/CameraSlot.tsx')
assert 'setInterval(analyzeFrame, 3000)' in single
assert 'lastForcedGptRef.current > 30000' in single
assert 'setInterval(analyzeFrame, 10_000)' in multi
assert 'lastForcedGptRef.current > 60_000' in multi
assert 'max_frames: int = 2000' in source('scripts/services/qdrant_service.py')

schedules = []
for name, step, threshold in [('single', 3, 30), ('multi_slot', 10, 60)]:
    last = -10**9  # represents zero-initialized timestamp against a real epoch
    selected = []
    for tick, t in enumerate(range(0, 3600, step)):
        if t - last > threshold:
            selected.append((tick, t))
            last = t
    period = step * (math.floor(threshold / step) + 1)
    assert all(b[1] - a[1] == period for a, b in zip(selected, selected[1:]))
    schedules.append(dict(mode=name, step_s=step, strict_threshold_s=threshold,
                          exact_grid_period_s=period, opportunities_per_hour=3600 // step,
                          forced_only_calls_first_hour=len(selected),
                          asymptotic_calls_per_hour=3600 / period,
                          coverage_eligible_first_hour=sum((tick + 1) % 4 == 0 for tick, _ in selected)))
assert [s['forced_only_calls_first_hour'] for s in schedules] == [110, 52]

# Dated 2024 tariff and currently documented low-detail image-token rules.
# This is image-only accounting. Text/output sensitivity is separate.
prices = {'gpt-4o-2024-08-06': (85, 2.50, 10.00),
          'gpt-4o-mini-2024-07-18': (2833, 0.15, 0.60)}
costs = []
sensitivity = []
for model, (image_tokens, pin, pout) in prices.items():
    for calls in [110, 1200]:
        image_only = calls * image_tokens * pin / 1_000_000
        costs.append(dict(model=model, image_tokens_per_call=image_tokens, calls=calls,
                          boundary='low-detail image input only', usd=round(image_only, 8)))
        # Explicit, unmeasured text and output token sensitivity case.
        full = calls * ((image_tokens + 1000) * pin + 100 * pout) / 1_000_000
        sensitivity.append(dict(model=model, calls=calls, assumed_text_input_tokens=1000,
                                assumed_output_tokens=100, usd=round(full, 8)))
local = [dict(calls=calls, assumed_incremental_watts=150, assumed_seconds_per_call=3,
              assumed_usd_per_kwh=0.15, marginal_electricity_usd=round(calls * 150 * 3 * .15 / 3_600_000, 8))
         for calls in [110, 1200]]
assert [round(x['usd'], 4) for x in costs] == [.0234, .255, .0467, .5099]
assert [round(x['marginal_electricity_usd'], 4) for x in local] == [.0021, .0225]
result = dict(classification='Analytical calculations, not system benchmark measurements',
              source_revision=REVISION, interval='[0, 3600) seconds; initial forced opportunity at zero',
              assumptions=['Exact timer grid', 'Every selected capture/request succeeds',
                           'No gate-selected calls in forced-only case', 'No retries or service delay'],
              schedules=schedules, historical_tariff_date='2024-10-01', image_only_costs=costs,
              text_output_sensitivity=sensitivity, proposed_local_marginal_electricity=local,
              vector_float32_payload_bytes=2000 * 1024 * 4,
              retention_hours=[dict(stored_images_per_hour=r, hours=2000/r) for r in [30, 120, 360, 1200]],
              energy_sensitivity=[dict(assumed_watts=p, kwh_per_24h=p*24/1000) for p in [10, 25, 50, 100]])
print(json.dumps(result, indent=2))
