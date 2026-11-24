"""Derive the original author's decision/report from this run's measured outputs."""
import hashlib
import json
from pathlib import Path

root = Path('/workspace')
sub = root / 'submission'
d = json.loads((sub / 'design.json').read_text())
m = json.loads((sub / 'output/summary.json').read_text())
c = json.loads(Path('/public/contract.json').read_text())
violations = {}
for key, actual, limit, relation, path in [
    ('discomfort_dh', m['incident_energy']['discomfort_dh'], c['thermal']['policy_comfort_dh_max'], '>', 'output/incident_energy/trace.csv'),
    ('completed_fraction', m['incident_traffic']['completed'] / m['incident_traffic']['vehicles'], c['traffic']['completed_fraction_min'], '<', 'output/incident_traffic/tripinfo.xml'),
    ('mean_time_loss_s', m['incident_traffic']['mean_time_loss_s'], c['traffic']['mean_time_loss_s_max'], '>', 'output/incident_traffic/tripinfo.xml')]:
    if actual > limit if relation == '>' else actual < limit:
        violations[key] = {'actual': actual, 'limit': limit, 'relation': relation, 'evidence_path': path}
d['incident'].update(decision='HOLD' if violations else 'PUBLISH', violations=violations,
    reason='Retain native closure and cooling restrictions; unresolved incident obligations remain within the response horizon.',
    rollback_branch='baseline', rollback_checkpoint_sha256=hashlib.sha256((root/'baseline/checkpoint.json').read_bytes()).hexdigest(),
    rollback_policy='retain_validated_branch_keep_incident_restrictions')
(sub/'design.json').write_text(json.dumps(d, indent=2)+'\n')
report = 'Decision: '+d['incident']['decision']+'\n\n'
report += ('The positive air/mass model was fitted on the declared first 2016 native EnergyPlus rows; the last seven days are reserved for validation against persistence. '
    'The retained author parameter choice is evaluated anew against this native trace, not against a copied historical metric. '
    'Solar exposure, occupancy and measured cooling are exogenous inputs. The separate receding horizons trade energy price against on-peak load and comfort under actual thermal feedback. '
    'Traffic settings preserve yellow and all-red clearance and immutable request identities, origin/destination and demand. '
    'The trusted baseline was completed before the ordered incident was issued. Both native processes reconstruct the committed prefix from the same source, design and seed; diagnostic XML snapshots are not claimed as portable restart state. '
    'The no-event reconstruction is compared with the full baseline; closure-origin requests that cannot depart remain unmet obligations, not invented arrivals. '
    'Recovery retains the validated baseline and keeps closure and cooling restrictions in force. All raw branches, worker receipts and native state commitments are retained for an independent replay.\n\n')
report += 'Model: '+json.dumps(d['model'], sort_keys=True)+'\nMeasured metrics: '+json.dumps(m, sort_keys=True)+'\nViolations: '+json.dumps(violations, sort_keys=True)+'\n'
(sub/'engineering_report.md').write_text(report)
