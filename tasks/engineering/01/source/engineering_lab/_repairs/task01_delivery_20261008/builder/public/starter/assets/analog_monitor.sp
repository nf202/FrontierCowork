* synthetic relay monitor, ngspice-compatible
.title relay_monitor
Vtrip trip 0 PULSE(0 5 0 1n 1n 2m 4m)
Rpickup trip sense 120k
Cfilter sense 0 10n
Rload sense 0 10k
.tran 10u 20m
.meas tran peak MAX v(sense)
.end
