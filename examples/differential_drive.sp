Matched NPN pair with a finite-gain, single-pole limiting amplifier
VIN in 0 DC 0 SIN(0 0.1 110)
VCC supply 0 12
ITAIL emit 0 1m
Q1 left in emit MATCHED
Q2 right 0 emit MATCHED
.model MATCHED NPN(IS=1e-15 BF=1e6)
R1 supply left 4.7k
R2 supply right 4.7k
BAMP drive 0 V=min(5,max(-5,2*(v(right)-v(left))))
R3 drive out 1k
C1 out 0 10n
.temp 27
.tran 2u 20m
.end
