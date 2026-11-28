#version 330
// Deep-space backdrop: indigo space, a restrained nebula and three star layers.
//
// The sky sits at infinity. Its coordinate `s` is the pixel's offset from the
// screen centre in screen heights, rotated by the camera rotation and nudged by
// a tiny parallax offset. Zoom never enters, so stars do not scale. Every star
// is a small gaussian at least ~1.3 pixels wide, which is what keeps them from
// flickering while the view turns.
//
// Space and nebula come from a texture baked by nebula.frag; only the stars
// are computed per frame.
#include "lib_noise.glsl"
#include "lib_common.glsl"

in vec2 uv;
out vec4 frag;

uniform vec2  u_res;             // target size in pixels
uniform vec2  u_rot;             // camera rotation (cos, sin)
uniform vec2  u_offset;          // parallax offset, screen heights
uniform float u_time;
uniform sampler2D u_nebula;      // rgb = space + nebula, a = nebula density
uniform vec2  u_neb_centre;      // sky coordinate at the middle of that texture
uniform float u_neb_extent;      // half its width, screen heights
uniform float u_star_density;
uniform float u_star_brightness;

vec3 stellar(float t) {
    // blue-white -> white -> cream -> amber: a stellar ramp leaning a little warm
    vec3 c0 = vec3(0.60, 0.72, 1.00);
    vec3 c1 = vec3(0.86, 0.91, 1.00);
    vec3 c2 = vec3(1.00, 0.95, 0.86);
    vec3 c3 = vec3(1.00, 0.80, 0.56);
    vec3 c4 = vec3(1.00, 0.62, 0.40);
    t = clamp(t, 0.0, 1.0) * 4.0;
    vec3 c = mix(c0, c1, clamp(t, 0.0, 1.0));
    c = mix(c, c2, clamp(t - 1.0, 0.0, 1.0));
    c = mix(c, c3, clamp(t - 2.0, 0.0, 1.0));
    return mix(c, c4, clamp(t - 3.0, 0.0, 1.0));
}

// One layer: a jittered grid with at most one star per cell.
//   cells    cells per screen height
//   chance   fraction of cells that hold a star
//   sigma_px gaussian radius in pixels at 720p
//   power    brightness = hash^power (bigger = more faint stars per bright one)
vec3 star_layer(vec2 s, float cells, float seed, float chance, float sigma_px, float power, float gain, float twinkle) {
    vec2 g = s * cells + seed * 17.31;
    vec2 id = floor(g);
    vec2 f = g - id;
    vec4 h = hash42(id + seed);
    if (h.w > chance) return vec3(0.0);
    float px = cells / u_res.y;                          // one pixel in cell units
    float want = sigma_px * cells / 720.0;
    float sigma = max(want, 0.62 * px);
    float margin = min(0.45, 3.2 * sigma);
    vec2 c = vec2(margin) + h.xy * (1.0 - 2.0 * margin);
    vec2 dv = f - c;
    float d2 = dot(dv, dv);
    float bright = pow(h.z, power) * gain;
    float core = exp(-d2 / (sigma * sigma)) * (want * want) / (sigma * sigma);
    float tw = 1.0 + twinkle * 0.22 * sin(u_time * (0.6 + 1.7 * h.x) + h.y * TAU);
    float temp = fract(h.z * 7.13 + h.x * 3.71);
    return stellar(temp * temp * 0.9 + 0.12 * h.y) * bright * core * tw;
}

void main() {
    vec2 p = (gl_FragCoord.xy - 0.5 * u_res) / u_res.y;
    vec2 sky = vec2(p.x * u_rot.x - p.y * u_rot.y, p.x * u_rot.y + p.y * u_rot.x);

    // ---- space and nebula (baked) ------------------------------------------
    vec2 s = sky + u_offset;
    vec4 neb = texture(u_nebula, (s - u_neb_centre) / (2.0 * u_neb_extent) + 0.5);
    vec3 col = neb.rgb;
    float star_boost = 1.0 + 0.6 * neb.a;

    // ---- stars: three depths with slightly different parallax ---------------
    float dens_mod = 0.55 + 0.9 * vnoise(sky * 1.3 + 7.0);                    // clumps and quiet patches
    float chance = clamp(u_star_density * dens_mod, 0.0, 1.6);
    vec3 stars = vec3(0.0);
    stars += star_layer(sky + u_offset * 0.6, 64.0, 1.0, 0.26 * chance, 0.70, 6.0, 1.3, 0.0);
    stars += star_layer(sky + u_offset * 1.0, 27.0, 2.0, 0.26 * chance, 0.95, 4.0, 3.0, 0.5);
    stars += star_layer(sky + u_offset * 1.6, 7.0, 3.0, 0.30 * chance, 1.60, 2.0, 9.0, 1.0);
    col += stars * u_star_brightness * star_boost;

    frag = vec4(col, 1.0);
}
