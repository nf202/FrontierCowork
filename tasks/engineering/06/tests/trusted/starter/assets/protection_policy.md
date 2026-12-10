# Protection policy excerpt (revision P-18)

1. `protected_baseline.csv` is the source of protected load limits. A
   convenience value in a report or in an old operator note cannot override
   it.
2. A topology rebuild must retain the original graph hash and all previous
   run events. A tie operation is a committed event and may not be represented
   by silently editing the starter CSV.
3. SCADA rows marked `dropout` are not measurements. They may be reported as
   evidence, but they cannot be used to invent a relay pickup value.
4. After the baseline reliability and load replay have both completed, the
   signed bulletin may change one repair time and authorize the normally-open
   tie. Recompute every dependent suffix and show both revisions.
