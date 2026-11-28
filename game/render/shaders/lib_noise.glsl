// lib_noise.glsl: hashes and noise shared by the procedural shaders.
// Everything is arithmetic only (no sin-based hashes), so results are the same
// on every GPU. Keep inputs below roughly 1e4 or the hashes lose precision.

const float TAU = 6.28318530718;

float hash11(float p) {
    p = fract(p * 0.1031);
    p *= p + 33.33;
    p *= p + p;
    return fract(p);
}

float hash12(vec2 p) {
    vec3 p3 = fract(vec3(p.xyx) * 0.1031);
    p3 += dot(p3, p3.yzx + 33.33);
    return fract((p3.x + p3.y) * p3.z);
}

float hash13(vec3 p3) {
    p3 = fract(p3 * 0.1031);
    p3 += dot(p3, p3.zyx + 31.32);
    return fract((p3.x + p3.y) * p3.z);
}

vec2 hash22(vec2 p) {
    vec3 p3 = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973));
    p3 += dot(p3, p3.yzx + 33.33);
    return fract((p3.xx + p3.yz) * p3.zy);
}

vec3 hash33(vec3 p3) {
    p3 = fract(p3 * vec3(0.1031, 0.1030, 0.0973));
    p3 += dot(p3, p3.yxz + 33.33);
    return fract((p3.xxy + p3.yxx) * p3.zyx);
}

vec4 hash42(vec2 p) {
    vec4 p4 = fract(vec4(p.xyxy) * vec4(0.1031, 0.1030, 0.0973, 0.1099));
    p4 += dot(p4, p4.wzxy + 33.33);
    return fract((p4.xxyz + p4.yzzw) * p4.zywx);
}

vec4 hash43(vec3 p) {
    vec4 p4 = fract(vec4(p.xyzx) * vec4(0.1031, 0.1030, 0.0973, 0.1099));
    p4 += dot(p4, p4.wzxy + 33.33);
    return fract((p4.xxyz + p4.yzzw) * p4.zywx);
}

// ---- value noise, 0..1, quintic interpolation (soft: clouds, nebulae) ----
float vnoise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    vec2 u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
    return mix(mix(hash12(i), hash12(i + vec2(1.0, 0.0)), u.x),
               mix(hash12(i + vec2(0.0, 1.0)), hash12(i + vec2(1.0, 1.0)), u.x), u.y);
}

float vnoise(vec3 p) {
    vec3 i = floor(p), f = fract(p);
    vec3 u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
    return mix(mix(mix(hash13(i),                       hash13(i + vec3(1.0, 0.0, 0.0)), u.x),
                   mix(hash13(i + vec3(0.0, 1.0, 0.0)), hash13(i + vec3(1.0, 1.0, 0.0)), u.x), u.y),
               mix(mix(hash13(i + vec3(0.0, 0.0, 1.0)), hash13(i + vec3(1.0, 0.0, 1.0)), u.x),
                   mix(hash13(i + vec3(0.0, 1.0, 1.0)), hash13(i + vec3(1.0, 1.0, 1.0)), u.x), u.y), u.z);
}

// ---- gradient noise, about -1..1 (crisper: terrain, bands) ----
float gnoise(vec3 p) {
    vec3 i = floor(p), f = fract(p);
    vec3 u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
    #define G(o) dot(hash33(i + o) * 2.0 - 1.0, f - o)
    float n = mix(mix(mix(G(vec3(0.0, 0.0, 0.0)), G(vec3(1.0, 0.0, 0.0)), u.x),
                      mix(G(vec3(0.0, 1.0, 0.0)), G(vec3(1.0, 1.0, 0.0)), u.x), u.y),
                  mix(mix(G(vec3(0.0, 0.0, 1.0)), G(vec3(1.0, 0.0, 1.0)), u.x),
                      mix(G(vec3(0.0, 1.0, 1.0)), G(vec3(1.0, 1.0, 1.0)), u.x), u.y), u.z);
    #undef G
    return n * 1.55;
}

// Rotation between octaves hides the lattice.
const mat3 OCT_ROT = mat3(0.00, 0.80, 0.60, -0.80, 0.36, -0.48, -0.60, -0.48, 0.64);
const mat2 OCT_ROT2 = mat2(0.80, 0.60, -0.60, 0.80);

// Octaves whose wavelength is under about 2.5 pixels are faded out, which is
// what stops fine detail shimmering when a world is small on screen.
// `footprint` is the size of one pixel measured in the units of `p`.
float octave_weight(float freq, float footprint) {
    return 1.0 - smoothstep(0.16, 0.42, freq * footprint);
}

// All three fbm variants divide by the FULL octave sum, not the faded one, so
// coastlines and cloud edges do not move when the zoom changes.
float fbm_norm(int octaves) { return 1.0 - pow(0.5, float(octaves)); }

// fbm of gradient noise, about -1..1.
float fbm_g(vec3 p, float footprint, int octaves) {
    float amp = 0.5, freq = 1.0, sum = 0.0;
    for (int i = 0; i < octaves; i++) {
        float w = octave_weight(freq, footprint);
        if (w <= 0.0) break;
        sum += amp * w * gnoise(p);
        p = OCT_ROT * p * 2.03 + 17.1;
        freq *= 2.03;
        amp *= 0.5;
    }
    return sum / fbm_norm(octaves);
}

// fbm of value noise, 0..1 (faded octaves fall back to their mean, 0.5).
float fbm_v(vec3 p, float footprint, int octaves) {
    float amp = 0.5, freq = 1.0, sum = 0.0;
    for (int i = 0; i < octaves; i++) {
        float w = octave_weight(freq, footprint);
        if (w <= 0.0) break;
        sum += amp * w * (vnoise(p) - 0.5);
        p = OCT_ROT * p * 2.03 + 17.1;
        freq *= 2.03;
        amp *= 0.5;
    }
    return 0.5 + sum / fbm_norm(octaves);
}

float fbm_v(vec2 p, float footprint, int octaves) {
    float amp = 0.5, freq = 1.0, sum = 0.0;
    for (int i = 0; i < octaves; i++) {
        float w = octave_weight(freq, footprint);
        if (w <= 0.0) break;
        sum += amp * w * (vnoise(p) - 0.5);
        p = OCT_ROT2 * p * 2.03 + 17.1;
        freq *= 2.03;
        amp *= 0.5;
    }
    return 0.5 + sum / fbm_norm(octaves);
}

// Quality-dependent calls: `octaves` changes with config.RENDER_QUALITY, but the
// result is always normalised as if `ref` octaves had been summed. Lower quality
// therefore only loses fine detail; coastlines and cloud edges stay where they are.
float fbm_g_ref(vec3 p, float footprint, int octaves, int ref) {
    return fbm_g(p, footprint, octaves) * fbm_norm(octaves) / fbm_norm(ref);
}
float fbm_v_ref(vec3 p, float footprint, int octaves, int ref) {
    return 0.5 + (fbm_v(p, footprint, octaves) - 0.5) * fbm_norm(octaves) / fbm_norm(ref);
}
float fbm_v_ref(vec2 p, float footprint, int octaves, int ref) {
    return 0.5 + (fbm_v(p, footprint, octaves) - 0.5) * fbm_norm(octaves) / fbm_norm(ref);
}
