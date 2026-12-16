%
(3014)
(C  minus Y outside - T7 No. 40 drill 0.098 in - M3 tap holes)
(T7 D=0.0984 CR=0. TAPER=118deg - ZMIN=-0.9241 - drill)
G90 G54 G64 G50 G17 G40 G80 G94 G91.1 G49
G20 (Inch)
G30

N10 (C  T7  Drill No. 40 0.098 in dia - start the 4 M3 holes slowly, 0.8 deep)
T7 G43 H7 M6
(No. 40 jobber drill 0.098 in - M3 tap drill - No. 39 0.0995 in also ok)
S4500 M3 M8
G17 G90 G94
G54
G0 X0.9858 Y-1.0362
G0 Z0.5906
G0 Z0.1969
G98 G81 X0.9858 Y-1.0362 Z-0.611 R-0.3827 F2.756
Y-0.6425
X1.7339
Y-1.0362
G80
G0 Z0.5906

N20 (C  T7  Drill No. 40 0.098 in dia - M3 tap holes 4 mm past the inner face, tap M3 before unclamping)
S4500 M3 M8
G0 X0.9858 Y-1.0362
G0 Z0.5906
G0 Z0.1969
G98 G83 X0.9858 Y-1.0362 Z-0.9241 R-0.3827 Q0.0394 F8.858
Y-0.6425
X1.7339
Y-1.0362
G80
G0 Z0.5906
M5 M9

G30
M30
%
