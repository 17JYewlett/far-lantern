#version 330
// Bakes space and the nebula into a texture, once.
//
// The nebula is by far the most expensive thing in the backdrop (five noise
// lookups deep, domain-warped), and it never changes. It is rendered into a
// square texture covering a patch of sky a little bigger than the screen;
// background.frag then just samples it. The patch is re-baked only if the
// camera's tiny parallax drift carries the view near its edge.
//
// rgb = colour of space plus nebula, a = nebula density (stars are a little
// brighter inside it).
#include "lib_noise.glsl"
#include "lib_common.glsl"

in vec2 uv;
out vec4 frag;

uniform vec2  u_centre;          // sky coordinate at the middle of the texture
uniform float u_extent;          // half the width of the patch, in screen heights
uniform float u_texel;           // size of one texel in sky units
uniform vec3  u_space;
uniform vec3  u_neb_a;
uniform vec3  u_neb_b;
uniform vec3  u_neb_c;
uniform float u_neb_strength;

void main() {
    vec2 s = u_centre + (uv - 0.5) * 2.0 * u_extent;
    float fp = u_texel;
    vec2 np = s * 1.15 + vec2(3.7, -1.9);
    vec3 col = u_space * (0.80 + 0.45 * vnoise(np * 0.6 + 40.0));
    float dens = 0.0;
    if (u_neb_strength > 0.0) {
        vec2 warp = vec2(fbm_v(np * 0.9 + 11.0, fp, 3), fbm_v(np * 0.9 + 37.0, fp, 3)) - 0.5;
        float n = fbm_v_ref(np + warp * 1.7, fp * 1.15, Q_NEBULA_OCT, 5);
        float patches = smoothstep(0.30, 0.72, vnoise(np * 0.42 + 91.0));      // distinct clouds, not fog
        dens = smoothstep(0.44, 0.80, n) * patches;
        float lanes = smoothstep(0.25, 0.0, abs(fbm_v(np * 1.6 + warp * 2.0 + 60.0, fp * 1.6, 3) - 0.5));
        dens *= 1.0 - 0.55 * lanes * lanes;                                    // dark dust lanes
        float hue = fbm_v(np * 0.5 + 71.0, fp, 2);
        vec3 nc = mix(u_neb_a, u_neb_b, smoothstep(0.38, 0.62, hue));
        nc = mix(nc, u_neb_c, smoothstep(0.52, 0.80, vnoise(np * 0.8 + warp + 150.0)) * 0.85);
        col = mix(col, nc, clamp(dens * u_neb_strength, 0.0, 1.0));
        col += nc * dens * dens * 0.35 * u_neb_strength;                       // a faint luminous heart
    }
    frag = vec4(col, dens);
}
