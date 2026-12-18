%
(3018)
(E  plus X plate on the fixture - T9 0.375 in ball end mill - ball seats and shank reliefs)
(T9 D=0.375 CR=0.1875 - ZMIN=0.0491 - ball end mill)
G90 G54 G64 G50 G17 G40 G80 G94 G91.1 G49
G20 (Inch)
G30

N10 (E  T9  Ball seats Lx Ux - plunge to centre depth)
T9 G43 H9 M6
(0.375in ball carbide LONG 4in OAL - stickout 56 mm)
S4500 M3 M8
G17 G90 G94
G54
G0 X-0.3346 Y-0.8268
G0 Z2.7898
G0 Z2.3961
G98 G83 X-0.3346 Y-0.8268 Z0.0491 R0.4232 Q0.0394 F3.543
X0.2953 Y-0.8661
G80
G0 Z2.7898

N20 (E  T9  Shank relief Lx - 1.2 deep, 5.5 long)
S4500 M3 M8
G0 X-0.3346 Y-0.8268
G0 Z2.7898
G0 Z0.3445
G1 Z0.179 F3.543
G1 X-0.1528 Y-0.7093 F10.63
G1 Z0.3445
G0 Z2.7898

N30 (E  T9  Shank relief Ux - 1.2 deep, 5.5 long)
S4500 M3 M8
G0 X0.2953 Y-0.8661
G0 Z2.7898
G0 Z0.3445
G1 Z0.179 F3.543
G1 X0.1096 Y-0.7546 F10.63
G1 Z0.3445
G0 Z2.7898
M5 M9

G30
M30
%
