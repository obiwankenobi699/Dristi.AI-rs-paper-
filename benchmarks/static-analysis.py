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

# Official historical tariff from OpenAI's 2024-10-01 announcement.
# Token counts are explicit assumptions, including image-equivalent input tokens.
prices = {'gpt-4o-2024-08-06': (2.50, 10.00), 'gpt-4o-mini-2024-07-18': (0.15, 0.60)}
costs = []
for model, (pin, pout) in prices.items():
    per_call = (1000 * pin + 100 * pout) / 1_000_000
    for calls in [1200, 110, 360, 52]:
        costs.append(dict(model=model, assumed_input_tokens=1000, assumed_output_tokens=100,
                          calls=calls, usd=round(calls * per_call, 6)))
result = dict(classification='Analytical calculations, not system benchmark measurements',
              source_revision=REVISION, interval='[0, 3600) seconds; initial forced opportunity at zero',
              assumptions=['Exact timer grid', 'Every selected capture/request succeeds',
                           'No gate-selected calls in forced-only case', 'No retries or service delay'],
              schedules=schedules, historical_tariff_date='2024-10-01', costs=costs,
              vector_float32_payload_bytes=2000 * 1024 * 4,
              retention_hours=[dict(stored_images_per_hour=r, hours=2000/r) for r in [30, 120, 360, 1200]],
              energy_sensitivity=[dict(assumed_watts=p, kwh_per_24h=p*24/1000) for p in [10, 25, 50, 100]])
print(json.dumps(result, indent=2))
