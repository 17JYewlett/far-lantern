#version 330
// Polyline strip. The CPU has already turned world points into target pixels
// (in double precision) and extruded them sideways.
in vec2  in_pos;       // target pixels
in float in_side;      // signed distance from the centre line, pixels
in float in_arc;       // distance along the line, pixels
uniform vec2 u_res;
out float v_side;
out float v_arc;
void main() {
    v_side = in_side;
    v_arc = in_arc;
    gl_Position = vec4(in_pos / u_res * 2.0 - 1.0, 0.0, 1.0);
}
