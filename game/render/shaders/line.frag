#version 330
// Constant-width anti-aliased line with a soft skirt. Colours are HDR, so the
// core feeds the bloom pass and the line appears to glow.
in float v_side;
in float v_arc;
out vec4 frag;

uniform vec4  u_color;        // linear rgb (may exceed 1), alpha
uniform float u_half_width;   // core half width, pixels
uniform float u_glow_sigma;   // skirt falloff, pixels
uniform float u_glow;         // skirt strength
uniform vec2  u_dash;         // (dash, gap) in pixels; x = 0 means solid
uniform float u_total;        // total length in pixels
uniform float u_fade;         // 0 = none, 1 = fully transparent at the far end

void main() {
    float dist = abs(v_side);
    float core = clamp(u_half_width + 0.5 - dist, 0.0, 1.0);
    float skirt = exp(-(dist * dist) / (u_glow_sigma * u_glow_sigma)) * u_glow;
    float along = 1.0;
    if (u_dash.x > 0.0) {
        float period = u_dash.x + u_dash.y;
        float ph = mod(v_arc, period);
        along = clamp(min(ph + 0.5, u_dash.x - ph + 0.5), 0.0, 1.0);
    }
    float fade = 1.0 - u_fade * clamp(v_arc / max(u_total, 1e-3), 0.0, 1.0);
    float a = u_color.a * along * fade;
    // premultiplied: the core hides what is behind it, the skirt only adds light
    frag = vec4(u_color.rgb * a * (core + skirt * (1.0 - core)), a * core);
}
