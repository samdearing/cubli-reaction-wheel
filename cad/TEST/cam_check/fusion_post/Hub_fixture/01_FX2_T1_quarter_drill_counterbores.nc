%
(3001)
(FX2 bottom up - T1 0.250 in drill - counterbores)
(T1 D=0.25 CR=0. TAPER=118deg - ZMIN=-1.0141 - drill)
G90 G54 G64 G50 G17 G40 G80 G94 G91.1 G49
G20 (Inch)
G30

N10 (FX2  T1  Drill 0.250 in dia - start the 4 holes slowly, 1.5 deep)
T1 G43 H1 M6
(0.250 in jobber drill - counterbores - 0.266 in also ok)
S3500 M3 M8
G17 G90 G94
G54
G0 X-0.1969 Y-0.374
G0 Z0.5906
G0 Z0.1969
G98 G81 X-0.1969 Y-0.374 Z-0.0591 R0.1969 F3.543
X0.1969
Y0.374
X-0.1969
G80
G0 Z0.5906

N20 (FX2  T1  Drill 0.250 in dia - counterbores, head seat 15.25 below the island top)
S3500 M3 M8
G0 X-0.1969 Y-0.374
G0 Z0.5906
G0 Z0.1969
G98 G83 X-0.1969 Y-0.374 Z-1.0141 R0.1969 Q0.0787 F11.024
X0.1969
Y0.374
X-0.1969
G80
G0 Z0.5906
M5 M9

G30
M30
%
