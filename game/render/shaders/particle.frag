#version 330
in vec2  v_local;
in vec4  v_color;
in float v_blend;
in float v_shape;
in float v_px;
out vec4 frag;

void main() {
    float r = length(v_local);
    if (r >= 1.0) discard;
    float m;
    if (v_shape < 0.5) {
        float k = 1.0 - r * r;
        m = k * k * (0.35 + 0.65 * k);              // bright heart, long soft tail
    } else if (v_shape < 1.5) {
        float w = max(0.07, 1.5 * v_px);            // ring, never thinner than ~1.5 px
        float x = (r - (1.0 - 2.0 * w)) / w;
        m = exp(-x * x) * (1.0 - smoothstep(0.92, 1.0, r));
    } else {
        m = 1.0 - smoothstep(0.25, 1.0, r);          // puff: flat middle, soft rim
        m *= m;
    }
    float a = v_color.a * m;
    frag = vec4(v_color.rgb * a, a * v_blend);
}
