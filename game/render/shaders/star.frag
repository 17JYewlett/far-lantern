#version 330
// A star: an emissive disc with slow granulation, a wide soft corona and faint
// rays. Values are far above 1, so the bloom pass does most of the glowing.
#include "lib_noise.glsl"
#include "lib_common.glsl"

out vec4 frag;

uniform vec2  u_center;        // star centre, target pixels
uniform float u_radius;        // disc radius, pixels
uniform float u_extent;        // corona reach, in radii
uniform vec2  u_rot;           // camera rotation (cos, sin)
uniform float u_time;
uniform float u_seed;
uniform vec3  u_c_deep;
uniform vec3  u_c_low;
uniform vec3  u_c_high;
uniform vec3  u_c_peak;
uniform float u_rough;
uniform float u_fscale;
uniform vec3  u_atm_color;     // corona tint
uniform float u_atm_density;   // corona strength
uniform vec3  u_emissive;
uniform float u_emissive_strength;
uniform float u_awaken;

void main() {
    vec2 q = gl_FragCoord.xy - u_center;
    vec2 w = vec2(q.x * u_rot.x - q.y * u_rot.y, q.x * u_rot.y + q.y * u_rot.x);
    float r = length(q) / u_radius;
    if (r >= u_extent) discard;
    vec2 dir = r > 1e-4 ? w / (r * u_radius) : vec2(0.0, 1.0);
    float aw = mix(0.45, 1.0, clamp(u_awaken, 0.0, 1.0));
    float power = u_emissive_strength * aw;
    vec3 seed3 = vec3(hash11(u_seed * 0.137 + 1.0), hash11(u_seed * 0.291 + 2.0), hash11(u_seed * 0.419 + 3.0)) * 60.0;

    vec3 col = vec3(0.0);
    float disc = clamp((1.0 - r) * u_radius + 0.5, 0.0, 1.0);

    if (disc > 0.0) {
        float rn = min(r, 1.0);
        float z = sqrt(max(1.0 - rn * rn, 0.0));
        vec3 n = vec3(dir * rn, z);
        float fp = 1.0 / (u_radius * max(z, 0.08));
        float freq = 5.5 / max(u_fscale, 0.2);
        // granulation: two noise fields sliding past each other, very slowly
        float t = u_time * 0.035;
        vec3 p = n * freq + seed3;
        float g1 = fbm_v(p + vec3(0.0, t, t * 0.6), fp * freq, 4);
        float g2 = fbm_v(p * 2.3 - vec3(t * 0.8, 0.0, t) + 9.0, fp * freq * 2.3, 3);
        float cells = clamp(0.5 + (g1 - 0.5) * 1.6 + (g2 - 0.5) * 0.7 * (0.4 + u_rough), 0.0, 1.0);
        vec3 surf = mix(u_c_deep, u_c_low, smoothstep(0.10, 0.42, cells));
        surf = mix(surf, u_c_high, smoothstep(0.40, 0.66, cells));
        surf = mix(surf, u_c_peak, smoothstep(0.66, 0.92, cells));
        float limb = 0.42 + 0.58 * pow(z, 0.55);                 // stars are brighter face-on
        col = surf * limb * power * 0.34 * (0.70 + 0.60 * cells);
    }

    if (disc < 1.0) {
        float x = max(r - 1.0, 0.0);
        float ang = atan(w.y, w.x);
        // rays: slow angular noise, sampled on a circle so there is no seam
        vec2 cp = vec2(cos(ang), sin(ang));
        float rays = vnoise(cp * 2.6 + seed3.xy + u_time * 0.010) * 0.6
                   + vnoise(cp * 6.5 + seed3.yz - u_time * 0.016) * 0.4;
        float reach = 0.75 + 0.9 * rays;
        float inner = exp(-x * 5.5);
        float outer = 1.0 / (1.0 + pow(x / (0.55 * reach), 2.0));
        float edge = 1.0 - smoothstep(0.55, 1.0, r / u_extent);      // exactly zero at the quad edge
        float glow = (inner * 0.60 + outer * 0.085) * edge * edge;
        vec3 cc = mix(u_emissive, u_atm_color, clamp(x * 0.9, 0.0, 1.0));
        vec3 corona = cc * glow * power * 0.55 * u_atm_density;
        col = mix(corona, col, disc);
    }
    frag = vec4(col, disc);
}
