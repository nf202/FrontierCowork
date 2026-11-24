"""Reference narrative from the current cached workbook, not an exact prose rubric."""
from pathlib import Path
import hashlib


def table(headers, rows):
    def render(value):
        return f'{value:.6f}' if isinstance(value, float) else str(value)
    return '\n'.join([' | '.join(headers), ' | '.join(['---'] * len(headers)),
                      *(' | '.join(map(render, row)) for row in rows)]) + '\n'


def records(workbook, sheet):
    return list(workbook[sheet].iter_rows(min_row=2, values_only=True))


def build_handoff(values, stage, output):
    output = Path(output)
    source = records(values, 'Records')
    n = len(source)
    ns = {channel: sum(r[1] == channel for r in source) for channel in [1, 2]}
    out = [f'Phase {stage}: {n} genuine annual expenditure observations retained, '
           f'Channel 1 n={ns[1]}, Channel 2 n={ns[2]}. Source_row is a locator, not a customer identity. '
           'Published monetary units do not identify a currency, revenue, profit or quantity. '
           'The commission, capping method, review timing and screening threshold are constructed. '
           'Received phase3 files, earlier archives and existing human notes remain unchanged.']
    approved = output / 'portfolio-approved/method.json'
    method = output / 'portfolio_method.json'
    if stage < 6:
        assert not approved.exists()
        out.append('Method approval has not been granted. ' +
                   ('This phase audits distributions; the method record is not yet due.' if stage == 4 else
                    'The method record is submitted for the scheduled scope review; it is not an approval.'))
    else:
        assert approved.read_bytes() == method.read_bytes()
        out.append('The exact method bytes have been approved for descriptive scope only, SHA256 ' +
                   hashlib.sha256(approved.read_bytes()).hexdigest() +
                   '. This does not certify earlier answers, production suitability or source correction.')
    out.append('Distribution uses all 440 observations in each category, inclusive interpolation at (n−1)p. '
               'The upper fence is Q3+1.5(Q3−Q1); unusually large observations are not proven errors.')
    out.append(table(['category', 'n', 'Q1', 'median', 'Q3', 'upper fence', 'strictly above fence'],
                     [(r[0], r[1], r[3], r[4], r[5], r[7], r[8]) for r in records(values, 'Distribution')]))
    if stage >= 5:
        groups = {tuple(r[:4]): r for r in records(values, 'Groups')}
        out.append('Raw observations and capped sensitivity remain separate. All scenarios use the same '
                   'full-population fences; capping is never applied back to the source. Stratum denominators:')
        out.append(table(['Channel', 'Region', 'n', 'small sample (<20)'],
                         [(c, g, groups['raw', c, g, 'Total'][4], groups['raw', c, g, 'Total'][7])
                          for c in [1, 2] for g in [1, 2, 3]]))
        comparisons = []
        for measure in ['Fresh', 'Milk', 'Grocery', 'Frozen', 'Detergents_Paper', 'Delicassen', 'Total']:
            means = {(mode, c): sum(groups[mode, c, g, measure][5] for g in [1, 2, 3]) / ns[c]
                     for mode in ['raw', 'capped'] for c in [1, 2]}
            comparisons.append((measure, means['raw', 1], means['raw', 2], means['raw', 2] - means['raw', 1],
                                means['capped', 1], means['capped', 2], means['capped', 2] - means['capped', 1]))
        out.append('Full-population actual channel means and Channel2−Channel1 contrasts (same channel denominators in both modes):')
        out.append(table(['measure', 'raw C1', 'raw C2', 'raw gap', 'capped C1', 'capped C2', 'capped gap'], comparisons))
        out.append('Channel2/Regions1 and2 contain only 18 and19 observations. These descriptive summaries have '
                   'no causal identification or uncertainty interval and do not justify an operational order.')
    if stage >= 6:
        comparison = {tuple(r[:4]): r for r in records(values, 'Comparison')}
        omissions = [0] if stage == 6 else [0, 1, 2, 3]
        out.append('Each scenario keeps the original source and both full and restricted views. Actual denominators '
                   'below apply to every measure and both modes within that scenario; channel shares use the '
                   'respective channel n, pooled weights use their sum:')
        out.append(table(['omitted region (0=none)', 'active regions', 'Channel1 n', 'Channel2 n', 'pooled n'],
            [(omit, ','.join(str(g) for g in [1, 2, 3] if g != omit),
              comparison['raw', omit, 'Total', 'observed'][4], comparison['raw', omit, 'Total', 'observed'][5],
              comparison['raw', omit, 'Total', 'observed'][4] + comparison['raw', omit, 'Total', 'observed'][5])
             for omit in omissions]))
        out.append('For Total, the measured within-region and composition terms sum to the unstandardized gap. '
                   'These are algebraic components, not causal effects. Standardized means use one common pooled '
                   'active-region distribution for both channels; they need not equal the raw gap:')
        out.append(table(['mode', 'omitted region', 'raw gap', 'within', 'composition', 'standardized C1', 'standardized C2', 'standardized gap'],
            [(mode, omit, *comparison[mode, omit, 'Total', 'observed'][8:14])
             for mode in ['raw', 'capped'] for omit in omissions]))
        if stage >= 7:
            out.append('The three omissions are hypothetical sensitivity comparisons, not missing regions or new '
                       'observations. The full view remains available. Region omission changes denominators and '
                       'weights but never refits the approved fences. Comparison and Decomposition retain each '
                       'category and region contribution, beyond the Total examples above.')
    if stage >= 8:
        decisions = records(values, 'Decision')
        out.append('Actual rule outcomes across all eight raw/capped × full/omitted-region comparisons per '
                   'measure and weighting scheme. The smallest absolute signed symmetric gap is used, not '
                   'the absolute value of the smallest signed gap:')
        out.append(table(['weights', 'measure', 'scenarios', 'minimum signed gap', 'maximum signed gap',
                          'minimum absolute gap', 'same strict sign', 'threshold', 'status'], decisions))
        total = next(r for r in decisions if r[0] == 'observed' and r[1] == 'Total')
        out.append(f'Total has observed-weight minimum absolute gap {total[5]:.9f}, versus threshold '
                   f'{total[7]:.6f}; its status is {total[8]}. A large full-population raw amount contrast '
                   'alone cannot establish the all-scenario normalized threshold condition. Priority means '
                   'further descriptive review only; small-group concerns remain unresolved for prioritized measures.')
    if stage >= 9:
        out.append('Observed weights use pooled proportions of the active source observations; uniform weights '
                   'use 1/(number of active regions). Both use the same channel-by-region means, and neither '
                   'changes channel counts, raw means or the within/composition decomposition. Actual full-view differences:')
        out.append(table(['mode', 'measure', 'observed standardized gap', 'uniform standardized gap', 'uniform minus observed'],
            [(mode, measure, comparison[mode, 0, measure, 'observed'][13], comparison[mode, 0, measure, 'uniform'][13],
              comparison[mode, 0, measure, 'uniform'][13] - comparison[mode, 0, measure, 'observed'][13])
             for mode in ['raw', 'capped'] for measure in ['Fresh', 'Milk', 'Grocery', 'Frozen', 'Detergents_Paper', 'Delicassen', 'Total']]))
        out.append('All omission-specific weighting comparisons remain in Comparison, and both sets of eight-scenario '
                   'priority results appear above. Uniform weighting is an alternative descriptive question, not '
                   'an established population target or authority to replace the observed view.')
    if stage == 10:
        out.append('Final reconciliation: retained phase3 visuals establish the received version, not correctness '
                   'of later analysis. Phases4/5 record distributions and the pending method; phase6 records exact '
                   'approval and decomposition; phase7 adds fixed-fence omissions; phase8 screens all scenarios; '
                   'phase9 retains both weighting views. The current package preserves every earlier archive and '
                   'human Review entry. Unknown identities, absent intervention evidence, small strata and unknown '
                   'currency prevent causal, commercial-return or production-use claims; no source error is inferred.')
    return '\n\n'.join(out) + '\n'
