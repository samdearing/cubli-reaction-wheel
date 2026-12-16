%
(3011)
(B  plus X outside - T7 No. 40 drill 0.098 in - M3 tap holes)
(T7 D=0.0984 CR=0. TAPER=118deg - ZMIN=-0.9142 - drill)
G90 G54 G64 G50 G17 G40 G80 G94 G91.1 G49
G20 (Inch)
G30

N10 (B  T7  Drill No. 40 0.098 in dia - start the 4 M3 holes slowly, 0.8 deep)
T7 G43 H7 M6
(No. 40 jobber drill 0.098 in - M3 tap drill - No. 39 0.0995 in also ok)
S4500 M3 M8
G17 G90 G94
G54
G0 X1.1531 Y-1.2134
G0 Z0.5906
G0 Z0.1969
G98 G81 X1.1531 Y-1.2134 Z-0.6012 R-0.3728 F2.756
X1.5469
Y-0.4654
X1.1531
G80
G0 Z0.5906

N20 (B  T7  Drill No. 40 0.098 in dia - M3 tap holes 4 mm past the inner face, tap M3 before unclamping)
S4500 M3 M8
G0 X1.1531 Y-1.2134
G0 Z0.5906
G0 Z0.1969
G98 G83 X1.1531 Y-1.2134 Z-0.9142 R-0.3728 Q0.0394 F8.858
X1.5469
Y-0.4654
X1.1531
G80
G0 Z0.5906
M5 M9

G30
M30
%
