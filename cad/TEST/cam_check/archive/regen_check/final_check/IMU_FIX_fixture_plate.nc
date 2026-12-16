%
(1003)
(IMU plate fixture holes)
(T12 D=0.126 CR=0. TAPER=118deg - ZMIN=-0.3272 - drill)
G90 G54 G64 G50 G17 G40 G80 G94 G91.1 G49
G20 (Inch)
G30

N10 (T12  Drill 4x 3.2 through on the 0.8 in square)
T12 G43 H12 M6
(3.2 mm jobber drill (M3 clearance, 30 ok))
S4500 M3 M8
G17 G90 G94
G54
G0 X-0.4 Y-0.4
G0 Z0.5906
G0 Z0.1969
G98 G83 X-0.4 Y-0.4 Z-0.3272 R0.1969 Q0.0512 F10.63
X0.4
Y0.4
X-0.4
G80
G0 Z0.5906
M5 M9

G30
M30
%
