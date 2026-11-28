#version 330
// Final pass: HDR scene + bloom -> display colour, then the UI on top.
//
//   screen shake offset -> chromatic fringe -> + bloom -> lens glow -> exposure
//   -> filmic tonemap -> vignette -> flash -> sRGB -> grain -> dither -> UI
#include "lib_common.glsl"

in vec2 uv;
out vec4 frag;

uniform sampler2D u_scene;       // RGBA16F, linear
uniform sampler2D u_bloom;       // RGBA16F, half resolution, already blurred
uniform sampler2D u_ui;          // RGBA8 straight alpha, sRGB, window size, top row first
uniform float u_has_ui;
uniform vec2  u_out_size;        // output size in pixels
uniform vec2  u_shake;           // screen offset in uv units (+y up)
uniform float u_chroma;          // colour fringe at the corners, in uv units
uniform float u_exposure;
uniform float u_bloom_strength;
uniform float u_flash;
uniform float u_vignette;
uniform float u_grain;
uniform float u_dither;
uniform float u_frame;           // frame counter, for animated grain
uniform vec3  u_flash_color;
uniform vec3  u_vignette_tint;   // multiplier reached in the corners (bluish, so space never goes black)
uniform vec3  u_lens_pos;        // xy = sun position in uv, z = strength (0 = off)
uniform vec3  u_lens_color;

float hash12(vec2 p) {
    vec3 p3 = fract(vec3(p.xyx) * 0.1031);
    p3 += dot(p3, p3.yzx + 33.33);
    return fract((p3.x + p3.y) * p3.z);
}

// Tone curve: a straight line up to KNEE (so dark and mid tones, including the
// indigo of space, come through exactly as authored), then an exponential
// shoulder that eases highlights toward white instead of clipping them.
const float KNEE = 0.40;
vec3 curve(vec3 x) {
    vec3 s = KNEE + (1.0 - KNEE) * (1.0 - exp(-(x - KNEE) / (1.0 - KNEE)));
    return mix(x, s, step(KNEE, x));
}
float curve1(float x) {
    return x < KNEE ? x : KNEE + (1.0 - KNEE) * (1.0 - exp(-(x - KNEE) / (1.0 - KNEE)));
}

// Per-channel curves bleach bright orange toward yellow-white; scaling by the
// peak channel keeps the hue but never reaches white. A blend of the two lets a
// flame core go white-hot while its body stays amber.
vec3 tonemap(vec3 c) {
    c = max(c, 0.0);
    float peak = max(c.r, max(c.g, c.b));
    vec3 hue_kept = c * (curve1(peak) / max(peak, 1e-5));
    vec3 per_channel = curve(c);
    return mix(hue_kept, per_channel, 0.55);
}

void main() {
    // Shake slides the picture; zooming in by the same amount keeps the edge of
    // the frame off screen, so no smeared border ever shows.
    float grip = 1.0 - 2.0 * max(abs(u_shake.x), abs(u_shake.y));
    vec2 suv = (uv - 0.5) * grip + 0.5 + u_shake;
    vec2 from_centre = suv - 0.5;
    vec2 fringe = from_centre * dot(from_centre, from_centre) * 4.0 * u_chroma;

    vec3 col;
    col.r = texture(u_scene, suv + fringe).r;
    col.g = texture(u_scene, suv).g;
    col.b = texture(u_scene, suv - fringe).b;

    vec3 bloom = texture(u_bloom, suv).rgb;
    col += bloom * u_bloom_strength;

    if (u_lens_pos.z > 0.0) {
        // A wide, faint veil around the star. Its brightness follows the bloom
        // at the star's own position, so it fades by itself when a world covers it.
        vec2 lp = u_lens_pos.xy;
        vec2 dl = (suv - lp) * vec2(u_out_size.x / u_out_size.y, 1.0);
        float seen = clamp(luma(texture(u_bloom, clamp(lp, 0.0, 1.0)).rgb) * 0.5, 0.0, 1.0);
        float inside = step(0.0, lp.x) * step(lp.x, 1.0) * step(0.0, lp.y) * step(lp.y, 1.0);
        float veil = 1.0 / (1.0 + dot(dl, dl) * 30.0);
        col += u_lens_color * vec3(1.0, 0.82, 0.62) * veil * veil * seen * inside * u_lens_pos.z;
    }

    col = tonemap(col * u_exposure);

    // Vignette: darken toward a cool tint instead of black.
    float v = dot(from_centre, from_centre) * 2.0;           // 0 centre, 1 at the corners
    float vig = smoothstep(0.15, 1.05, v) * u_vignette;
    col *= mix(vec3(1.0), u_vignette_tint, vig);

    col += u_flash_color * u_flash * (1.0 - 0.35 * v);
    col = linear_to_srgb(clamp(col, 0.0, 1.0));

    vec2 px = gl_FragCoord.xy;
    float g = hash12(px + vec2(u_frame * 37.0, u_frame * 17.0)) - 0.5;
    col += g * u_grain * (0.35 + 0.65 * (1.0 - luma(col)));   // a touch stronger in the shadows

    if (u_has_ui > 0.5) {
        vec4 ui = texture(u_ui, vec2(uv.x, 1.0 - uv.y));
        col = mix(col, ui.rgb, ui.a);
    }

    // Triangular dither, one 8-bit step wide: removes banding in sky gradients.
    float d = hash12(px + vec2(u_frame * 13.0 + 5.0, 91.0)) + hash12(px + vec2(27.0, u_frame * 29.0 + 3.0)) - 1.0;
    col += d * u_dither / 255.0;

    frag = vec4(col, 1.0);
}
