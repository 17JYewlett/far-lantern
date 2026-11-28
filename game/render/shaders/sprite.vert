#version 330
// A sprite quad built from gl_VertexID (triangle strip, 4 vertices).
// Positions arrive already camera-relative and in target pixels.
uniform vec2 u_res;        // target size in pixels
uniform vec2 u_origin;     // where the pivot lands, pixels
uniform vec2 u_ax;         // the sprite's full width as a pixel vector (toward its right)
uniform vec2 u_ay;         // the sprite's full height as a pixel vector (toward its nose)
uniform vec2 u_pivot;      // pivot in 0..1 (x from the left, y from the tail)
out vec2 v_uv;
void main() {
    vec2 c = vec2(float(gl_VertexID & 1), float((gl_VertexID >> 1) & 1));
    v_uv = c;
    vec2 px = u_origin + (c.x - u_pivot.x) * u_ax + (c.y - u_pivot.y) * u_ay;
    gl_Position = vec4(px / u_res * 2.0 - 1.0, 0.0, 1.0);
}
