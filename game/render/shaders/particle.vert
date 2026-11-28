#version 330
// Instanced soft discs. One quad per particle; the CPU supplies positions in
// target pixels (camera already subtracted in double precision).
// A particle with a streak vector is drawn as an ellipse stretched along it,
// which is what turns a string of flame blobs into one continuous plume and
// sparks into short motion trails.
in vec2  in_corner;    // -1..1
in vec2  in_pos;       // centre, target pixels
in float in_size;      // radius, pixels
in vec4  in_color;     // linear rgb (HDR), alpha
in float in_blend;     // 0 = additive, 1 = alpha blended
in float in_shape;     // 0 = soft disc, 1 = ring, 2 = puff (flatter, for smoke)
in vec2  in_streak;    // stretch vector, pixels (0 = round)
uniform vec2 u_res;
out vec2  v_local;
out vec4  v_color;
out float v_blend;
out float v_shape;
out float v_px;        // one pixel in local units
void main() {
    float len = length(in_streak);
    vec2 axis = len > 1e-3 ? in_streak / len : vec2(0.0, 1.0);
    vec2 side = vec2(-axis.y, axis.x);
    float half_len = in_size + 0.5 * len;
    v_local = in_corner;
    v_color = in_color;
    v_color.a *= sqrt(in_size / half_len);         // a stretched particle spreads its light
    v_blend = in_blend;
    v_shape = in_shape;
    v_px = 1.0 / max(in_size, 0.5);
    vec2 px = in_pos + side * (in_corner.x * in_size) + axis * (in_corner.y * half_len);
    gl_Position = vec4(px / u_res * 2.0 - 1.0, 0.0, 1.0);
}
