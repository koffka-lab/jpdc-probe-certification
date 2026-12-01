"""Retrospective descriptive analyses requested at minor revision.

No acquired observations, frozen policies or primary contrasts are changed.
Terminal reasons are mutually exclusive. A risk-passing checkpoint rejected by
the repayment gate is a nonexclusive event, NOT a terminal stopping reason.
The joint gate ablation cannot identify the two gates' separate causal effects.
"""
from pathlib import Path
import argparse
import hashlib
import json
import numpy as np
import pandas as pd
from scipy.stats import t

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'results/revision2'
A = OUT / 'analysis'


def simulation():
    rows = []
    for path in sorted((OUT / 'domain').glob('*.json')):
        d = json.loads(path.read_text())
        if d['method'] not in ['variance', 'variance_ungated']:
            continue
        rejected = [i for i, s in enumerate(d['trace'])
                    if max(s['risk']) <= .15
                    and d['L'] * s['gain_lower'] < s['paid'] - d['base'] + s['cpu'] / .002]
        first = d['trace'][rejected[0]] if rejected else None
        rows.append(dict(
            seed=d['seed'], environment=d['environment'], horizon=d['L'], method=d['method'],
            reason=d['reason'], admitted=d['admitted'], success=d['success'],
            optional=d['optional'], controller_seconds=d['cpu'],
            optional_with_controller=d['optional'] + d['cpu'] / .002,
            standing=d['base'], full_acquisition=d['paid'] + d['cpu'] / .002,
            excess_per_round=(d['conditional_excess'] + d['cpu'] / .002) / d['L'],
            risk_passes_without_repayment=bool(rejected), repayment_checkpoint_count=len(rejected),
            optional_at_first_unrepaid=(first['paid'] - d['base']) if first else np.nan,
            optional_after_first_unrepaid=(d['paid'] - first['paid']) if first else np.nan,
            controller_after_first_unrepaid=(d['cpu'] - first['cpu']) if first else np.nan))
    f = pd.DataFrame(rows)
    assert len(f) == 2560
    f.to_csv(A / 'minor_gate_endpoints.csv', index=False)
    def aggregate(z, keys):
        return z.groupby(keys).agg(
            endpoints=('seed', 'size'), blocks=('seed', 'nunique'),
            admitted=('admitted', 'sum'), successes=('success', 'sum'),
            optional_sum=('optional', 'sum'), optional_mean=('optional', 'mean'),
            optional_with_controller_mean=('optional_with_controller', 'mean'),
            full_acquisition_mean=('full_acquisition', 'mean'),
            mean_excess_per_round=('excess_per_round', 'mean')).reset_index()
    terminal = aggregate(f, ['horizon', 'method', 'reason'])
    terminal.to_csv(A / 'minor_terminal_breakdown.csv', index=False)
    blocked = f[f.risk_passes_without_repayment]
    events = aggregate(blocked, ['horizon', 'method', 'reason'])
    extra = blocked.groupby(['horizon', 'method', 'reason']).agg(
        checkpoint_count=('repayment_checkpoint_count', 'sum'),
        mean_optional_at_first_unrepaid=('optional_at_first_unrepaid', 'mean'),
        mean_optional_after_first_unrepaid=('optional_after_first_unrepaid', 'mean'),
        mean_controller_after_first_unrepaid=('controller_after_first_unrepaid', 'mean')).reset_index()
    events = events.merge(extra, on=['horizon', 'method', 'reason'], validate='one_to_one')
    events.to_csv(A / 'minor_repayment_events.csv', index=False)
    # Reconcile to all previously reported endpoints, with no exclusion of failures.
    prior = pd.read_csv(A / 'domain_aggregate.csv')
    for (h, m), z in f.groupby(['horizon', 'method']):
        old = prior[(prior.L == h) & (prior.method == m)].iloc[0]
        assert len(z) == old.endpoints == 640
        assert z.success.sum() == old.successes and z.admitted.sum() == old.admissions
        assert np.isclose(z.optional.mean(), old.optional, atol=1e-10)
        assert np.isclose(z.excess_per_round.mean(), old.excess, atol=1e-12)
    # Tabulate n / mean optional nominal waiting for each exclusive terminal cause.
    order = ['baseline_failed', 'certified_repaid', 'risk_only', 'economic_futility', 'cap', 'target_excluded']
    labels = ['Baseline not admitted', 'Qualified replacement', 'Risk-only replacement',
              'Economic futility', 'Budget exhaustion', 'Target excluded']
    cols = [(6000, 'variance'), (6000, 'variance_ungated'),
            (60000, 'variance'), (60000, 'variance_ungated')]
    lines = []
    for reason, label in zip(order, labels):
        cells = []
        for h, m in cols:
            z = terminal[(terminal.horizon == h) & (terminal.method == m) & (terminal.reason == reason)]
            cells.append('--' if len(z) == 0 else f"{int(z.iloc[0].endpoints)} / {z.iloc[0].optional_mean:.0f}")
        lines.append(label + ' & ' + ' & '.join(cells) + r'\\')
    (ROOT / 'manuscript/revision2_stopping_table.tex').write_text('\n'.join(lines) + '\n')
    return dict(endpoints=len(f), terminal_counts_reconciled=True,
                risk_passing_unrepaid_endpoints=int(f.risk_passes_without_repayment.sum()))


def physical():
    # Read the acquired JSONs directly rather than relying on rounded table values.
    rows = []
    for path in sorted((OUT / 'contention').glob('11*_idle.json')):
        d = json.loads(path.read_text())
        for m in d['methods']:
            assert m['admitted'] and m['success'], 'Idle comparison requires identical success populations.'
            rows.append(dict(seed=d['seed'], method=m['method'], optional=m['extra_wall'],
                             acquisition=m['extra_wall'] + m['cpu']))
    f = pd.DataFrame(rows)
    assert len(f) == 36 and f.seed.nunique() == 12
    paired = f.pivot(index='seed', columns='method', values='acquisition').sort_index()
    # Same paired block resamples for both descriptive contrasts.
    rng = np.random.default_rng(94703)
    ix = rng.integers(12, size=(20000, 12))
    contrasts = []
    for method in ['variance', 'repair']:
        delta = (paired[method] - paired.direct).to_numpy()
        boot = delta[ix].mean(axis=1)
        low, high = np.quantile(boot, [.025, .975])
        radius = t.ppf(.975, 11) * delta.std(ddof=1) / np.sqrt(12)
        contrasts.append(dict(comparison=method + '-direct', blocks=12,
                              mean_seconds=delta.mean(), bootstrap_low=low, bootstrap_high=high,
                              student_low=delta.mean()-radius, student_high=delta.mean()+radius,
                              bootstrap_draws=20000, bootstrap_seed=94703,
                              interpretation='Post-hoc descriptive paired interval; no multiplicity claim'))
        paired[method + '_minus_direct'] = delta
    paired.to_csv(A / 'minor_idle_pairs.csv')
    pd.DataFrame(contrasts).to_csv(A / 'minor_idle_contrasts.csv', index=False)
    return contrasts


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--physical', action='store_true')
    args = parser.parse_args()
    freeze = json.loads((ROOT / 'REVISION2_FREEZE.json').read_text())
    for name, expected in freeze['sha256'].items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == expected, name
    A.mkdir(parents=True, exist_ok=True)
    result = dict(status='PASS', frozen_hashes='unchanged', analysis='Retrospective minor-revision postprocessing',
                  simulation=simulation())
    if args.physical:
        result['physical'] = physical()
    (A / 'minor_revision_validation.json').write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))
