#version 330
// Bloom downsample: the 13-tap filter (four overlapping 2x2 boxes plus a centre
// box). It is stable under motion, so small bright things do not make the glow
// pulse. With u_prefilter = 1 it also applies the soft threshold, turning the
// scene into "only what should glow".
in vec2 uv;
out vec4 frag;

uniform sampler2D u_src;
uniform vec2  u_texel;        // 1 / source size
uniform float u_prefilter;    // 1 = first pass (threshold), 0 = plain downsample
uniform float u_threshold;
uniform float u_knee;

float luma(vec3 c) { return dot(c, vec3(0.2126, 0.7152, 0.0722)); }

vec3 bright(vec3 c) {
    c = min(c, vec3(48.0));                       // tame fireflies before they smear
    float b = max(c.r, max(c.g, c.b));
    float soft = clamp(b - u_threshold + u_knee, 0.0, 2.0 * u_knee);
    soft = soft * soft / (4.0 * u_knee + 1e-4);
    return c * max(soft, b - u_threshold) / max(b, 1e-4);
}

// Weighted so one very bright pixel cannot dominate a box (Karis average).
vec3 box(vec3 a, vec3 b, vec3 c, vec3 d) {
    if (u_prefilter < 0.5) return (a + b + c + d) * 0.25;
    float wa = 1.0 / (1.0 + luma(a)), wb = 1.0 / (1.0 + luma(b));
    float wc = 1.0 / (1.0 + luma(c)), wd = 1.0 / (1.0 + luma(d));
    return (a * wa + b * wb + c * wc + d * wd) / (wa + wb + wc + wd);
}

void main() {
    vec2 t = u_texel;
    vec3 a = texture(u_src, uv + t * vec2(-2.0,  2.0)).rgb;
    vec3 b = texture(u_src, uv + t * vec2( 0.0,  2.0)).rgb;
    vec3 c = texture(u_src, uv + t * vec2( 2.0,  2.0)).rgb;
    vec3 d = texture(u_src, uv + t * vec2(-2.0,  0.0)).rgb;
    vec3 e = texture(u_src, uv).rgb;
    vec3 f = texture(u_src, uv + t * vec2( 2.0,  0.0)).rgb;
    vec3 g = texture(u_src, uv + t * vec2(-2.0, -2.0)).rgb;
    vec3 h = texture(u_src, uv + t * vec2( 0.0, -2.0)).rgb;
    vec3 i = texture(u_src, uv + t * vec2( 2.0, -2.0)).rgb;
    vec3 j = texture(u_src, uv + t * vec2(-1.0,  1.0)).rgb;
    vec3 k = texture(u_src, uv + t * vec2( 1.0,  1.0)).rgb;
    vec3 l = texture(u_src, uv + t * vec2(-1.0, -1.0)).rgb;
    vec3 m = texture(u_src, uv + t * vec2( 1.0, -1.0)).rgb;
    if (u_prefilter > 0.5) {
        a = bright(a); b = bright(b); c = bright(c); d = bright(d); e = bright(e); f = bright(f); g = bright(g);
        h = bright(h); i = bright(i); j = bright(j); k = bright(k); l = bright(l); m = bright(m);
    }
    vec3 col = box(j, k, l, m) * 0.5
             + (box(a, b, d, e) + box(b, c, e, f) + box(d, e, g, h) + box(e, f, h, i)) * 0.125;
    frag = vec4(max(col, 0.0), 1.0);
}
