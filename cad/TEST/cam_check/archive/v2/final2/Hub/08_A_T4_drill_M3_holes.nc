%
(3008)
(A  plus Z outside - No. 40 drill - M3 tap holes)
(T4 D=0.0984 CR=0. TAPER=118deg - ZMIN=-0.4528 - drill)
G90 G54 G64 G50 G17 G40 G80 G94 G91.1 G49
G20 (Inch)
G30

N10 (A  T4  Start the 4 M3 holes slowly - 0.8 deep)
T4 G43 H4 M6
(No. 40 jobber drill 0.098 in - M3 tap drill - No. 39 also ok)
S4500 M3 M8
G17 G90 G94
G54
G0 X-0.187 Y-0.374
G0 Z0.5906
G0 Z0.1969
G98 G81 X-0.187 Y-0.374 Z-0.1398 R0.0886 F2.756
X0.2067
Y0.374
X-0.187
G80
G0 Z0.5906

N20 (A  T4  Drill for M3 - 4 mm past the inner face, tap M3 before unclamping)
S4500 M3 M8
G0 X-0.187 Y-0.374
G0 Z0.5906
G0 Z0.1969
G98 G83 X-0.187 Y-0.374 Z-0.4528 R0.0886 Q0.0394 F8.858
X0.2067
Y0.374
X-0.187
G80
G0 Z0.5906
M5 M9

G30
M30
%
