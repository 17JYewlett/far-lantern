#version 330
// Lit sprite: albedo + optional tangent-space normal map + optional emissive map.
// The light direction is given in the sprite's own frame (x right, y toward the
// nose, z toward the viewer), so the normal map needs no rotation.
#include "lib_common.glsl"

in vec2 v_uv;
out vec4 frag;

uniform sampler2D u_albedo;     // premultiplied, sRGB
uniform sampler2D u_normal;     // rgb = n * 0.5 + 0.5
uniform sampler2D u_emissive;   // premultiplied, sRGB
uniform float u_has_normal;
uniform float u_has_emissive;
uniform vec3  u_light;          // unit, sprite frame
uniform vec3  u_sun_color;
uniform vec3  u_ambient;
uniform float u_shade;          // multiplies direct light (0 = in eclipse)
uniform vec3  u_glow;           // extra coloured light from the tail (engine light on the hull)
uniform float u_emissive_gain;
uniform float u_specular;
uniform float u_lod_bias;

void main() {
    vec4 a = texture(u_albedo, v_uv, u_lod_bias);
    if (a.a < 0.004) discard;
    vec3 albedo = srgb_to_linear(clamp(a.rgb / a.a, 0.0, 1.0));

    vec3 n = vec3(0.0, 0.0, 1.0);
    if (u_has_normal > 0.5) {
        vec3 t = texture(u_normal, v_uv, u_lod_bias).xyz * 2.0 - 1.0;
        if (dot(t, t) > 0.01) n = normalize(t);
    }

    float ndl = max(dot(n, u_light), 0.0);
    float wrap = max(dot(n, u_light) * 0.5 + 0.5, 0.0);          // a little light past the terminator
    vec3 direct = u_sun_color * (ndl * 0.82 + wrap * wrap * 0.18) * u_shade;

    vec3 hv = normalize(u_light + vec3(0.0, 0.0, 1.0));
    float spec = pow(max(dot(n, hv), 0.0), 26.0) * u_specular * u_shade;

    vec3 ambient = u_ambient * (0.60 + 0.40 * n.z);
    float edge = pow(1.0 - clamp(n.z, 0.0, 1.0), 2.4);
    vec3 rim = (u_ambient * 2.2 + u_sun_color * 0.22 * u_shade * max(dot(n.xy, u_light.xy), 0.0)) * edge;

    // engine light: comes from the tail, strongest low on the hull
    vec3 gl = normalize(vec3(0.0, -0.75, 0.66));
    float reach = mix(1.0, 0.10, smoothstep(0.0, 0.85, v_uv.y));
    vec3 glow = u_glow * (0.35 + 0.65 * max(dot(n, gl), 0.0)) * reach;

    vec3 col = albedo * (direct + ambient + rim + glow) + u_sun_color * spec;
    vec3 em = vec3(0.0);
    if (u_has_emissive > 0.5) {
        vec4 e = texture(u_emissive, v_uv, u_lod_bias);
        if (e.a > 0.004) em = srgb_to_linear(clamp(e.rgb / e.a, 0.0, 1.0)) * e.a * u_emissive_gain;
    }
    frag = vec4(col * a.a + em, a.a);
}
