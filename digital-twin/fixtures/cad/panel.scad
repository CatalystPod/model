// Synthetic interchange fixture, dimensions in mm by convention only:
// OpenSCAD geometry carries no unit.
$fn = 128;
difference() {
  cube([200, 120, 3]);
  for (p = [[45,25],[135,25],[135,95],[52,95]]) translate([p[0], p[1], -1]) cylinder(d=3.2, h=5);
  translate([170, 60, -1]) cylinder(d=12.5, h=5);
}
