#version 330
// One world (planet, moon, gas giant), drawn as a single screen-clipped quad.
// Everything is driven by the BodyVisual uniforms; there is no per-kind code.
//
// A pixel is classified by its distance from the body centre:
//   below  radius + terrain(angle)   -> ground: the lit globe, or (in close-ups)
//                                       a soil cross-section "ground band"
//   above it, inside the atmosphere  -> halo / sky, sky clouds, backdrop ridges
//   in the ring annulus              -> ring, behind or in front of the globe
//
// Output is premultiplied alpha: rgb is light added, alpha is how much of what
// is behind (stars, other worlds) gets hidden.
#include "lib_noise.glsl"
#include "lib_common.glsl"

out vec4 frag;

// ---- placement ---------------------------------------------------------------
uniform vec2  u_center;        // body centre, target pixels
uniform float u_radius;        // base radius, pixels
uniform float u_ppm;           // pixels per metre
uniform float u_radius_m;      // base radius, metres
uniform vec2  u_rot;           // camera rotation (cos, sin): screen offset -> world orientation
uniform float u_time;
uniform float u_detail;        // 0..1: how visible the close-up layers are at this zoom (0 for gas worlds)
uniform float u_closeup;       // 0..1: the same fade, but for any world: thin halo from afar, full sky up close
uniform float u_band_depth;    // metres of soil cross-section
uniform vec2  u_hill_shift;    // parallax angle (radians) of the far and near backdrop ridges
uniform float u_hills;         // 0 = no backdrop ridges
uniform float u_sky_clouds;    // 0 = no clouds in the atmosphere band
uniform float u_marker;        // 0..1: how far below the minimum on-screen size this world really is (map view)

// ---- light ---------------------------------------------------------------------
uniform vec2  u_sun2;          // unit direction toward the sun, world orientation
uniform float u_sun_tilt;      // z of the light before normalising (leans it toward the viewer)
uniform vec3  u_sun_color;
uniform vec3  u_ambient;

// ---- BodyVisual ------------------------------------------------------------------
uniform float u_seed;
uniform vec3  u_c_deep;
uniform vec3  u_c_low;
uniform vec3  u_c_high;
uniform vec3  u_c_peak;
uniform vec3  u_c_soil;
uniform float u_sea;
uniform float u_rough;
uniform float u_fscale;
uniform float u_banding;
uniform float u_craters;
uniform float u_cloud_cover;
uniform vec3  u_cloud_color;
uniform vec3  u_atm_color;
uniform float u_atm_density;
uniform float u_atm_height;    // metres
uniform vec3  u_emissive;
uniform float u_emissive_strength;
uniform float u_emissive_style; // 0 night lights, 1 molten, 2 veins
uniform float u_ring_in;
uniform float u_ring_out;
uniform vec3  u_ring_color;
uniform float u_ring_tilt;
uniform float u_ring_squash;
uniform float u_awaken;

// ---- terrain ---------------------------------------------------------------------
uniform sampler2D u_terrain;   // N x 1, R32F, metres above the base radius; sample i is at angle TAU*i/N
uniform float u_terrain_on;
uniform vec2  u_terrain_range; // (lowest, highest) sample in metres

const vec3 POLE = vec3(0.1826, 0.9129, 0.3651);
const vec3 SUNSET = vec3(1.0, 0.46, 0.20);

float AW;        // awaken, clamped
float AIR;       // visual air density after awaken, 0..1.5
vec3  SEED3;     // per-body offset into the noise field

// Dormant worlds are grey-blue and dim; colour floods back as awaken rises.
vec3 wake(vec3 c) {
    vec3 asleep = mix(vec3(luma(c)), c, 0.18) * vec3(0.44, 0.50, 0.64);
    return mix(asleep, c, AW);
}

// Exactly the sim's lookup: linear between neighbouring samples, wrapping.
float terrain_h(float ang, out float slope) {
    float n = float(textureSize(u_terrain, 0).x);
    float t = ang / TAU * n;
    float i0 = floor(t);
    float f = t - i0;
    int a = int(mod(i0, n));
    int b = int(mod(i0 + 1.0, n));
    float h0 = texelFetch(u_terrain, ivec2(a, 0), 0).r;
    float h1 = texelFetch(u_terrain, ivec2(b, 0), 0).r;
    slope = (h1 - h0) * n / TAU;                 // metres per radian
    return mix(h0, h1, f);
}

// Colour of the ground surface for a normalised terrain height (close-ups).
vec3 top_color(float hn) {
    vec3 c = mix(u_c_low, u_c_high, smoothstep(0.45, 0.85, hn));
    return mix(c, u_c_peak, smoothstep(0.88, 1.0, hn));
}

// ---------------------------------------------------------------- the globe ----
vec3 land_ramp(float t) {
    vec3 c = mix(u_c_low, u_c_high, smoothstep(0.10, 0.60, t));
    return mix(c, u_c_peak, smoothstep(0.66, 0.90, t));
}

// One layer of impact craters on a 3D grid (at most one per cell, kept clear of
// the cell walls so no neighbour search is needed).
// Returns (height, slope toward the light).
vec2 crater_layer(vec3 n, float scale, vec3 lt, float chance) {
    vec3 g = n * scale + SEED3 * 1.7;
    vec3 id = floor(g);
    vec3 f = g - id;
    vec4 h = hash43(id);
    if (h.w > chance) return vec2(0.0);
    float rad = 0.15 + 0.17 * h.x * h.x;
    float pad = rad * 1.3 + 0.02;
    vec3 c = vec3(pad) + hash33(id + 7.0) * (1.0 - 2.0 * pad);
    // only craters whose centre lies near the sphere's surface are whole
    float off = abs(length((id + c - SEED3 * 1.7) / scale) - 1.0) * scale;
    if (off > rad * 0.70) return vec2(0.0);
    vec3 dv = f - c;
    float len = length(dv);
    float d = len / rad;
    if (d >= 1.3) return vec2(0.0);
    float rim = exp(-pow((d - 1.0) / 0.16, 2.0)) * 0.5;
    float hgt = (d < 1.0 ? (d * d - 1.0) * 0.75 : 0.0) + rim;
    float dh = (d < 1.0 ? 1.5 * d : 0.0) - rim * 2.0 * (d - 1.0) / 0.0256;
    return vec2(hgt, dh * dot(dv, lt) / max(len, 1e-4));
}

float cloud_field(vec3 n, float fp) {
    float a = u_time * 0.010;
    // drift: rotate around the (tilted) pole
    float ca = cos(a), sa = sin(a);
    vec3 pc = n * ca + cross(POLE, n) * sa + POLE * dot(POLE, n) * (1.0 - ca);
    vec3 qv = pc * vec3(2.9, 4.4, 2.9) + SEED3.zxy * 1.3;
    qv += 0.70 * (vec3(vnoise(qv * 0.8 + 3.0), vnoise(qv * 0.8 + 11.0), vnoise(qv * 0.8 + 23.0)) - 0.5);
    float c = fbm_v_ref(qv, fp * 4.4, Q_CLOUD_OCT, 4);
    float cover = u_cloud_cover * mix(0.55, 1.0, AW);
    float th = mix(0.70, 0.43, clamp(cover, 0.0, 1.0));
    float edge = 0.09 + 1.5 * fp * 4.4;
    return smoothstep(th, th + edge, c) * step(0.001, cover);
}

// Lit colour of the sphere at unit normal n (z toward the viewer).
vec3 globe(vec3 n, float radius_px) {
    vec3 L = normalize(vec3(u_sun2, u_sun_tilt));
    float z = max(n.z, 0.0);
    float fp = 1.0 / (radius_px * max(z, 0.05));
    float freq = 2.3 / max(u_fscale, 0.05);
    float f1 = fp * freq;
    vec3 lt = L - n * dot(n, L);                    // light direction along the surface
    float ltl = length(lt);
    lt /= max(ltl, 1e-4);

    // ---- height field, plus a second sample toward the light for relief ----
    vec3 p = n * freq + SEED3;
    vec3 warp = vec3(gnoise(p * 0.9 + 5.0), gnoise(p * 0.9 + 13.0), gnoise(p * 0.9 + 29.0));
    vec3 wp = p + 0.30 * warp * octave_weight(0.9, f1);
    float eps = max(0.035, 1.6 * f1);
    int relief_oct = min(4, Q_SURFACE_OCT);
    float h_base = fbm_g_ref(wp, f1, relief_oct, 4);
    float h_step = fbm_g_ref(wp + lt * eps, f1, relief_oct, 4);
    float h_fine = fbm_g(wp * 16.9 + 41.0, f1 * 16.9, Q_SURFACE_OCT - relief_oct + 1) * 0.07;
    float contrast = 0.50 + 0.95 * u_rough;
    float hgt = 0.5 + (h_base + h_fine) * contrast;
    float relief = (h_base - h_step) / eps * contrast;        // > 0: slope faces the light

    // ---- gas bands -----------------------------------------------------------
    if (u_banding > 0.0) {
        float lat = dot(n, POLE);
        float turb = fbm_g(n * vec3(2.2, 5.5, 2.2) + SEED3.yzx, fp * 5.5, 3);
        float wob = lat + 0.050 * turb + 0.010 * sin(lat * 29.0 + u_time * 0.03 + turb * 4.0);
        float fb = 6.5 / max(u_fscale, 0.2);
        float b = vnoise(vec2(wob * fb + u_seed, 0.37)) * 0.62
                + vnoise(vec2(wob * fb * 2.9 + u_seed * 2.0, 4.1)) * 0.38 * octave_weight(fb * 2.9, fp);
        b = smoothstep(0.18, 0.82, b);
        // a storm oval
        vec3 sc = normalize(vec3(sin(u_seed * 1.3) * 0.6, 0.30 * sin(u_seed * 2.1), 0.9));
        vec3 sd = n - sc;
        float storm = exp(-(sd.x * sd.x + sd.z * sd.z + sd.y * sd.y * 6.0) / 0.014);
        b = mix(b, 0.95, storm * 0.85);
        hgt = mix(hgt, clamp(b + 0.12 * turb, 0.0, 1.0), u_banding);
        relief *= 1.0 - u_banding;
    }
    hgt = clamp(hgt, 0.0, 1.0);

    // ---- colour ---------------------------------------------------------------
    float aa = clamp(f1 * 1.4 * contrast, 0.003, 0.25);
    float land = 1.0;
    float depth = 0.0;
    vec3 albedo;
    if (u_sea > 0.001) {
        float shore = hgt - u_sea;
        land = smoothstep(-aa, aa, shore);
        depth = clamp(-shore / max(u_sea, 0.05), 0.0, 1.0);
        vec3 shallow = mix(u_c_deep, u_c_low, 0.32) * 1.35;
        vec3 water = mix(shallow, u_c_deep * 0.80, pow(depth, 0.50));
        float t = clamp(shore / max(1.0 - u_sea, 0.05), 0.0, 1.0);
        vec3 ground = land_ramp(pow(t, 0.72));
        ground = mix(ground, mix(u_c_high, u_c_peak, 0.40) * 1.05, (1.0 - smoothstep(0.0, 0.03 + aa, shore)) * 0.55);  // beaches
        albedo = mix(water, ground, land);
    } else {
        vec3 c = mix(u_c_deep, u_c_low, smoothstep(0.10, 0.42, hgt));
        c = mix(c, u_c_high, smoothstep(0.42, 0.68, hgt));
        albedo = mix(c, u_c_peak, smoothstep(0.72, 0.94, hgt));
    }

    // ---- craters ----------------------------------------------------------------
    if (u_craters > 0.0) {
        vec2 cr = vec2(0.0);
        float w1 = smoothstep(1.2, 3.5, radius_px * 0.050) * z;
        float w2 = smoothstep(1.2, 3.5, radius_px * 0.022) * z;
        float w3 = smoothstep(1.2, 3.5, radius_px * 0.010) * z;
        float chance = 0.35 + 0.65 * u_craters;
        if (w1 > 0.0) cr += crater_layer(n, 3.9, lt, chance) * vec2(1.0, 1.0) * w1;
        if (w2 > 0.0) cr += crater_layer(n, 8.3, lt, chance) * vec2(0.7, 0.9) * w2;
        if (w3 > 0.0) cr += crater_layer(n, 17.0, lt, chance) * vec2(0.45, 0.8) * w3;
        float amount = min(u_craters * 1.4, 1.0) * land;
        albedo *= 1.0 + 0.34 * cr.x * amount;
        relief -= cr.y * 2.6 * amount;
    }
    albedo = wake(albedo);

    // ---- clouds and their shadows ---------------------------------------------------
    float cloud = 0.0, cloud_shadow = 0.0;
    if (u_cloud_cover > 0.001) {
        cloud = cloud_field(n, fp);
        cloud_shadow = cloud_field(normalize(n + lt * 0.05), fp);
    }

    // ---- lighting ------------------------------------------------------------------
    float ndl = dot(n, L);
    // hill shading: slopes facing the light brighten, the others darken; mountains
    // near the terminator also catch (or lose) the last light
    float hill = clamp(relief * 0.20 * (0.35 + u_rough), -0.55, 0.60) * land * min(ltl * 1.6, 1.0);
    float lit_flat = smoothstep(-0.12, 0.30, ndl);
    float lit = smoothstep(-0.12, 0.30, ndl + hill * 0.22) * (1.0 + hill * 0.85);
    float airy = clamp(AIR, 0.0, 1.0);
    vec3 warm = mix(vec3(1.0), mix(SUNSET * 1.15, vec3(1.0), smoothstep(-0.04, 0.42, ndl)), airy);   // reddened terminator (needs air)
    vec3 night = u_ambient * (0.55 + 0.45 * z);
    vec3 light = u_sun_color * warm * lit * (1.0 - 0.45 * cloud_shadow * (1.0 - cloud)) + night;
    vec3 col = albedo * light;

    // soft sun glint on open water
    if (u_sea > 0.001 && u_emissive_style < 0.5) {
        vec3 hv = normalize(L + vec3(0.0, 0.0, 1.0));
        float spec = pow(max(dot(n, hv), 0.0), 38.0);
        col += u_sun_color * spec * 0.50 * (1.0 - land) * lit_flat * (1.0 - cloud) * AW;
    }

    // ---- things that glow -----------------------------------------------------------
    float glow_amount = u_emissive_strength * AW;
    if (glow_amount > 0.0) {
        vec3 e = vec3(0.0);
        if (u_emissive_style < 0.5) {
            // night lights: clustered warm dots on land, only in the dark
            float cluster = smoothstep(0.48, 0.74, vnoise(n * 4.6 + SEED3 + 50.0));
            vec3 g = n * 40.0 + SEED3;
            vec3 id = floor(g);
            vec3 f = g - id;
            vec4 hh = hash43(id);
            float want = 0.17;
            float sig = max(want, 0.85 * fp * 40.0);
            vec3 dv = f - (0.25 + 0.5 * hh.xyz);
            float dotv = exp(-dot(dv, dv) / (sig * sig)) * (want * want) / (sig * sig);
            float tw = 0.8 + 0.2 * sin(u_time * (0.7 + hh.x) + hh.y * TAU);
            float dark = (1.0 - lit_flat) * (1.0 - lit_flat);
            e = u_emissive * dotv * step(hh.w, 0.6) * cluster * land * dark * tw * 2.6 * (1.0 - 0.8 * cloud);
        } else if (u_emissive_style < 1.5) {
            // molten: the "sea" is lava (hotter and yellower where it is deep), with cracks inland
            float churn = 0.55 + 0.45 * vnoise(p * 4.0 + vec3(0.0, u_time * 0.06, 0.0));
            float hot = (1.0 - land) * (0.22 + 0.95 * depth) * churn;
            float crack = pow(1.0 - abs(gnoise(p * 2.6 + 9.0)), 16.0) * octave_weight(2.6 * 4.0, f1);
            float inland = crack * land * (1.0 - smoothstep(0.0, 0.30, hgt - u_sea)) * 1.5;
            vec3 heat = mix(u_emissive, u_emissive * vec3(1.15, 1.9, 2.6) + vec3(0.0, 0.05, 0.02), depth * depth);
            e = (heat * hot + u_emissive * inland) * mix(1.0, 0.55, lit_flat);
        } else {
            // veins: thin glowing lines that breathe
            float v = pow(1.0 - abs(gnoise(p * 1.7 + 21.0)), 20.0) * octave_weight(1.7 * 5.0, f1);
            float v2 = pow(1.0 - abs(gnoise(p * 4.1 + 57.0)), 14.0) * octave_weight(4.1 * 5.0, f1) * 0.5;
            float pulse = 0.7 + 0.3 * sin(u_time * 0.5 + hgt * 9.0);
            e = u_emissive * (v + v2) * pulse * mix(1.0, 0.30, lit_flat);
        }
        col += e * glow_amount;
    }

    // ---- clouds on top ------------------------------------------------------------------
    if (cloud > 0.0) {
        vec3 cc = wake(u_cloud_color) * (u_sun_color * warm * lit_flat * 1.02 + night * 1.6);
        col = mix(col, cc, cloud * 0.94);
    }

    // ---- limb darkening, haze and the fresnel rim of air ---------------------------------
    col *= mix(0.60, 1.0, pow(z, 0.40));
    if (AIR > 0.0) {
        vec3 ac = wake(u_atm_color);
        float fr = pow(1.0 - z, 3.6);
        float dayf = smoothstep(-0.25, 0.35, ndl);
        float tw = exp(-pow((ndl - 0.02) / 0.24, 2.0));
        vec3 rimc = mix(ac, SUNSET, tw * 0.70);
        col = mix(col, ac * dayf * 0.60, 0.05 * airy);
        col += rimc * fr * AIR * (0.04 + dayf * 0.70 + tw * 0.22);
    }
    return col;
}

// ----------------------------------------------------- close-up ground band ----
// A storybook cross-section: a bright lip, topsoil, then strata that follow the
// terrain. pm is the position in metres from the body centre (world
// orientation); s is the depth below the local ground in metres.
vec3 ground_band(vec2 pm, float s, float hn, float lam, float day2) {
    vec3 top = top_color(hn);
    float px = 1.0 / u_ppm;                                   // metres per pixel

    // large soft variation so long stretches are not uniform
    float patchy = vnoise(pm * 0.045 + SEED3.xy);
    top *= 0.88 + 0.24 * patchy;

    float wob = (vnoise(pm * 0.10 + SEED3.yz) - 0.5) * 3.2 + (vnoise(pm * 0.42 + 9.0) - 0.5) * 0.7 * octave_weight(0.42, px);
    float sw = max(s + wob * smoothstep(0.0, 2.5, s), 0.0);

    // strata: layers thicken with depth
    float t = log2(1.0 + sw / 1.6) * 2.4;
    float layer = floor(t);
    float ft = t - layer;
    float tone = hash11(layer * 7.3 + u_seed);
    float layer_px = (1.6 + sw) / 2.4 * 0.69 * u_ppm;         // thickness of this layer on screen
    float strata_vis = smoothstep(3.0, 9.0, layer_px);
    vec3 soil = u_c_soil * mix(1.0, 0.74 + 0.52 * tone, strata_vis);
    soil = mix(soil, soil * vec3(1.12, 0.94, 0.82), tone * 0.5 * strata_vis);
    float edge = min(ft, 1.0 - ft) * layer_px;                // pixels to the nearest layer boundary
    soil *= 1.0 - 0.20 * (1.0 - smoothstep(0.4, 1.6, edge)) * strata_vis;
    soil *= mix(1.0, 0.58, smoothstep(0.0, u_band_depth * 0.8, s));   // darker with depth

    // pebbles
    if (u_ppm > 2.5) {
        vec2 g = pm * 0.55 + SEED3.zx;
        vec2 id = floor(g);
        vec4 hh = hash42(id);
        vec2 dv = (g - id) - (0.2 + 0.6 * hh.xy);
        float rr = 0.07 + 0.13 * hh.z;
        float peb = 1.0 - smoothstep(rr - 0.9 * px * 0.55, rr + 0.9 * px * 0.55, length(dv));
        soil = mix(soil, soil * (0.70 + 0.75 * hh.w), peb * step(hh.w, 0.75) * smoothstep(1.2, 3.0, s) * smoothstep(2.5, 5.0, u_ppm));
    }

    // topsoil and the bright lip
    float turf = 1.3 + 1.0 * vnoise(pm * 0.33 + 3.0);
    float lip = max(0.42, 1.8 * px);
    vec3 col = mix(top * 0.78, soil, smoothstep(turf - 0.35 - px, turf + 0.35 + px, s));
    col = mix(top * 1.18 + 0.02, col, smoothstep(lip - px, lip + px, s));
    col = wake(col);

    // light: the lip catches the sun according to the slope, the cut face is flatter
    float facing = mix(0.80 + 0.20 * day2, clamp(0.60 + 0.70 * lam, 0.0, 1.35), 1.0 - smoothstep(0.0, lip * 3.0, s));
    vec3 warm = mix(vec3(1.0), mix(SUNSET * 1.2, vec3(1.0), smoothstep(0.0, 0.55, day2)), clamp(AIR, 0.0, 1.0));
    vec3 light = u_sun_color * warm * day2 * facing + u_ambient * 1.5;
    col *= light;

    // molten worlds glow from below
    if (u_emissive_style > 0.5 && u_emissive_style < 1.5 && u_emissive_strength > 0.0) {
        float seam = abs(vnoise(pm * 0.10 + 31.0) * 2.0 - 1.0 + 0.25 * (vnoise(pm * 0.55 + 7.0) - 0.5));
        float crack = pow(1.0 - min(seam, 1.0), 26.0) * smoothstep(0.22, 0.48, vnoise(pm * 0.035 + 71.0));
        col += u_emissive * u_emissive_strength * AW * crack * smoothstep(3.0, 14.0, s) * 0.75;
    }
    return col;
}

// --------------------------------------------------------- atmosphere / sky ----
// Returns premultiplied (light scattered toward the viewer, how much it hides).
// altb is metres above the base radius.
//
// One layer of air, two looks. From far away a world's air is a crisp bright
// line on the limb with a faint wide glow (you only look through much air at
// the very edge). From inside, the same air is sky: a tall, nearly opaque
// horizon-to-space gradient. u_closeup blends between the two profiles.
vec4 atmosphere(float altb, float mu, out vec3 haze) {
    haze = vec3(0.0);
    if (AIR <= 0.0 || u_atm_height <= 0.0) return vec4(0.0);
    float x = altb / u_atm_height;
    float xc = max(x, -0.25);
    const float K = 4.2;
    float floor_v = exp(-K);
    float dens = clamp((exp(-xc * K) - floor_v) / (1.0 - floor_v), 0.0, 1.6);   // 1 at the ground, 0 at the top
    float top_fade = 1.0 - smoothstep(0.55, 1.0, x);
    float xp = max(xc, 0.0);
    float rim_thick = (1.00 * exp(-xp / 0.085) + 0.36 * exp(-xp / 0.32)) * top_fade;
    float sky_thick = 1.0 - exp(-dens * 3.4);
    float thick = mix(rim_thick, sky_thick, u_closeup);

    float day = smoothstep(-0.28, 0.32, mu);
    float twi = exp(-pow((mu - 0.02) / 0.26, 2.0));
    vec3 base = wake(u_atm_color);
    vec3 zenith = base * 0.74;
    vec3 horizon = mix(base, vec3(1.0, 0.95, 0.84), mix(0.04, 0.50, u_closeup)) * 1.06;
    vec3 col = mix(zenith, horizon, smoothstep(0.22, 1.0, dens));
    vec3 dusk_low = mix(SUNSET, vec3(1.0, 0.74, 0.42), 0.45);          // gold near the ground
    vec3 dusk_high = mix(base, vec3(0.80, 0.36, 0.52), 0.55);          // rose higher up
    vec3 dusk = mix(dusk_high, dusk_low, smoothstep(0.15, 0.85, dens));
    col = mix(col, wake(dusk), twi * 0.85);
    float bright = day + twi * 0.22 + 0.03;
    vec3 sunlight = mix(u_sun_color, vec3(luma(u_sun_color)), 0.6);     // sky is lit by nearly white light
    haze = col * sunlight * bright;                                     // colour of thick air here
    if (x > 1.0) return vec4(0.0);
    vec3 scatter = haze * thick * min(AIR, 1.5);
    // what it hides: by day thick air blots out the stars completely; at night it barely dims them
    float hide_sky = (1.0 - exp(-dens * 11.0)) * mix(0.35, 0.985, day);
    float hide_rim = rim_thick * 0.60 * mix(0.30, 1.0, day);
    float hide = mix(hide_rim, hide_sky, u_closeup) * min(AIR, 1.0);
    return vec4(scatter, hide);
}

// Storybook cumulus in cross-section: a row of round puffs sitting on one flat
// base altitude. The cloud deck is divided into cells along the ground; a slow
// noise decides which runs of cells hold cloud, and each of those holds one
// puff. Only drawn in close-ups; from orbit the globe's cloud layer does the job.
vec4 sky_clouds(float ang, float altb, float mu, vec3 haze) {
    float cover = u_cloud_cover * mix(0.55, 1.0, AW);
    float vis = u_sky_clouds * u_closeup;
    if (cover <= 0.001 || u_atm_height <= 0.0 || vis <= 0.0) return vec4(0.0);
    float base_alt = 0.19 * u_atm_height;
    float cell_m = clamp(0.030 * u_atm_height, 4.0, 40.0);          // metres per puff
    float v = (altb - base_alt) / cell_m;                             // cells above the cloud base
    if (v < -0.4 || v > 2.8) return vec4(0.0);
    float cells = max(floor(TAU * (u_radius_m + base_alt) / cell_m), 8.0);
    float a = ang - u_time * 0.0035;                                  // the deck drifts slowly round the world
    float u = fract(a / TAU) * cells;
    float j0 = floor(u);
    float th = mix(0.66, 0.40, clamp(cover, 0.0, 1.0));
    float ring_r = cells * 0.075 / TAU;                               // noise is sampled on a circle: no seam
    float d = 1e3;
    for (int k = -2; k <= 2; k++) {
        float j = j0 + float(k);
        float jw = mod(j, cells);
        float ja = (jw + 0.5) / cells * TAU;
        vec2 jc = vec2(cos(ja), sin(ja));
        float run = vnoise(jc * ring_r + SEED3.xy) * 0.62 + vnoise(jc * ring_r * 2.7 + SEED3.yz) * 0.38;
        float amount = smoothstep(th, th + 0.13, run);
        if (amount <= 0.0) continue;
        vec4 hh = hash42(vec2(jw, u_seed));
        float r = (0.50 + 0.70 * hh.y) * (0.30 + 0.95 * amount);
        vec2 c = vec2(j + 0.5 + (hh.x - 0.5) * 0.6, r * 0.45);
        float dj = length(vec2(u, v) - c) - r;
        float hsm = clamp(0.5 + 0.5 * (d - dj) / 0.40, 0.0, 1.0);    // smooth union
        d = mix(d, dj, hsm) - 0.40 * hsm * (1.0 - hsm);
    }
    if (d > 0.45) return vec4(0.0);
    float px = 1.0 / (u_ppm * cell_m);                                // one pixel, in cells
    vec2 pf = vec2(cos(a), sin(a)) * ((u_radius_m + altb) / (cell_m * 0.55)) + SEED3.zx;
    float fluff = fbm_v(pf, px / 0.55, Q_CLOUD_OCT) - 0.5;
    d += fluff * 0.42 * smoothstep(-0.1, 0.6, v);                     // lumpy crowns, clean base
    d = max(d, -v);                                                   // flat underside
    float aa = max(0.07, 1.2 * px);
    float body = 1.0 - smoothstep(-aa, aa, d);
    if (body <= 0.0) return vec4(0.0);
    float day = smoothstep(-0.28, 0.32, mu);
    float twi = exp(-pow((mu - 0.02) / 0.26, 2.0));
    vec3 sunc = u_sun_color * mix(vec3(1.0), SUNSET * 1.4, twi * 0.8);
    float crown = clamp(v / 1.5, 0.0, 1.0);
    float inner = clamp(-d / 0.55, 0.0, 1.0);
    float shade = mix(0.70, 1.04, crown) * mix(0.88, 1.0, inner);     // lilac bellies, bright crowns
    vec3 col = wake(u_cloud_color) * (sunc * (day + twi * 0.25) * shade + u_ambient * 0.55);
    col = mix(col, haze, 0.12 + 0.10 * (1.0 - crown));
    float alpha = body * 0.94 * vis;
    return vec4(col * alpha, alpha);
}

// Soft ridges behind the real ground, for depth in close-ups. Purely cosmetic:
// they are hazier than the terrain and nothing collides with them. Two layers:
// a far blue-ish one and a nearer, greener one with a ragged treeline.
vec4 backdrop_ridges(float ang, float alt_m, float day2, vec3 haze) {
    vec4 acc = vec4(0.0);
    float hs = clamp(u_radius_m / 1000.0, 0.35, 1.6);
    float airy = clamp(AIR, 0.0, 1.0);
    vec3 lit = wake(mix(u_c_low, u_c_high, 0.22)) * (u_sun_color * day2 * 0.95 + u_ambient * 1.25);
    vec3 far_tone = mix(lit * 0.50, haze * 0.95, airy);
    for (int i = 0; i < 2; i++) {
        float fi = float(i);                               // 0 = far, 1 = near
        float phi = ang - (i == 0 ? u_hill_shift.x : u_hill_shift.y);
        float wl = mix(105.0, 46.0, fi) * hs;              // wavelength in metres
        vec2 cp = vec2(cos(phi), sin(phi)) * (u_radius_m / wl) + SEED3.xy + fi * 31.0;
        float n1 = vnoise(cp) * 0.60 + vnoise(cp * 2.6 + 13.0) * 0.40;
        float trees = (vnoise(cp * mix(11.0, 15.0, fi) + 3.0) - 0.5) * mix(0.5, 0.75, fi);
        float top_m = (mix(4.0, 1.8, fi) + mix(10.0, 6.5, fi) * n1 + trees) * hs;
        float cov = clamp(0.5 + (top_m - alt_m) * u_ppm * 0.7, 0.0, 1.0);
        if (cov <= 0.0) continue;
        vec3 c = mix(lit * mix(0.80, 0.70, fi), far_tone, mix(0.68, 0.24, fi));
        float rel = clamp(alt_m / max(top_m, 0.5), 0.0, 1.0);
        c = mix(mix(c, far_tone, 0.40 * airy), c * 0.94, rel);          // mist pooling at the foot, darker crest
        float alpha = cov * u_detail * u_hills;
        acc = over(vec4(c * alpha, alpha), acc);
    }
    return acc;
}

// ------------------------------------------------------------------- rings ----
// wr: offset from the centre in body radii (world orientation). `front` is set
// to 1 when this part of the ring is on the near side of the planet.
vec4 ring_layer(vec2 wr, out float front) {
    front = 0.0;
    float ct = cos(u_ring_tilt), st = sin(u_ring_tilt);
    vec2 e = vec2(wr.x * ct + wr.y * st, -wr.x * st + wr.y * ct);    // x along the long axis
    float k = clamp(u_ring_squash, 0.05, 1.0);
    float ey = e.y / k;
    float rho = length(vec2(e.x, ey));
    if (rho < u_ring_in || rho > u_ring_out) return vec4(0.0);
    front = e.y < 0.0 ? 1.0 : 0.0;
    float span = u_ring_out - u_ring_in;
    float t = (rho - u_ring_in) / span;
    float aa = max(1.5 / (u_radius * span * k), 0.004);
    float win = smoothstep(0.0, aa * 2.0, t) * (1.0 - smoothstep(1.0 - aa * 2.0, 1.0, t));
    // radial structure: broad bands, fine grooves and one clear gap
    float fine_ok = smoothstep(2.0, 6.0, u_radius * span * k / 40.0);
    float prof = 0.40 + 0.60 * vnoise(vec2(t * 7.0 + u_seed, 1.5));
    prof *= mix(1.0, 0.55 + 0.45 * vnoise(vec2(t * 46.0 + u_seed * 3.0, 7.5)), fine_ok);
    float gap_at = 0.38 + 0.25 * hash11(u_seed * 0.71);
    prof *= 1.0 - 0.9 * (1.0 - smoothstep(0.015, 0.04 + aa, abs(t - gap_at)));
    prof *= mix(0.50, 1.0, smoothstep(0.0, 0.25, t));               // thinner toward the planet
    // the planet's shadow falls across the far side from the sun
    vec3 p3 = vec3(e.x * ct - ey * st * k, e.x * st + ey * ct * k, -ey * sqrt(1.0 - k * k));
    vec3 ls = vec3(u_sun2, 0.0);
    float along = dot(p3, ls);
    float perp = length(p3 - along * ls);
    float shadow = (1.0 - smoothstep(0.86, 1.04, perp)) * smoothstep(0.0, -0.25, along);
    vec3 c = wake(u_ring_color) * (u_sun_color * mix(1.0, 0.07, shadow) * 0.88 + u_ambient * 0.9);
    float alpha = clamp(prof * win * 0.86, 0.0, 1.0);
    return vec4(c * alpha, alpha);
}

void main() {
    AW = clamp(u_awaken, 0.0, 1.0);
    AIR = (u_atm_height > 0.0) ? u_atm_density * mix(0.40, 1.0, AW) : 0.0;
    SEED3 = vec3(hash11(u_seed * 0.137 + 1.0), hash11(u_seed * 0.291 + 2.0), hash11(u_seed * 0.419 + 3.0)) * 90.0;

    vec2 q = gl_FragCoord.xy - u_center;
    vec2 w = vec2(q.x * u_rot.x - q.y * u_rot.y, q.x * u_rot.y + q.y * u_rot.x);
    float d = length(q);
    vec2 dir = d > 1e-3 ? w / d : vec2(0.0, 1.0);
    float ang = atan(w.y, w.x);

    float slope = 0.0, h = 0.0;
    if (u_terrain_on > 0.5) h = terrain_h(ang, slope);
    float surf_px = u_radius + h * u_ppm;
    float alt_px = d - surf_px;
    float alt_m = alt_px / u_ppm;
    float altb_m = (d - u_radius) / u_ppm;
    float tan_slope = slope / max(u_radius_m + h, 1.0);
    float cs = inversesqrt(1.0 + tan_slope * tan_slope);
    float ground = clamp(0.5 - alt_px * cs, 0.0, 1.0);
    float hn = clamp((h - u_terrain_range.x) / max(u_terrain_range.y - u_terrain_range.x, 1e-3), 0.0, 1.0);

    float mu = dot(dir, u_sun2);
    float day2 = smoothstep(-0.28, 0.32, mu);

    vec4 acc = vec4(0.0);
    vec4 ring = vec4(0.0);
    float ring_front = 0.0;
    if (u_ring_out > 0.0) ring = ring_layer(w / u_radius, ring_front);
    if (ring_front < 0.5) acc = ring;

    if (ground < 1.0) {
        vec3 haze;
        vec4 sky = atmosphere(altb_m, mu, haze);
        if (u_closeup > 0.0) {
            if (u_sky_clouds > 0.0) sky = over(sky_clouds(ang, altb_m, mu, haze), sky);
            if (u_detail > 0.0 && u_hills > 0.0 && alt_m < 40.0) sky = over(backdrop_ridges(ang, alt_m, day2, haze), sky);
        }
        acc = over(sky, acc);
    }
    if (ground > 0.0) {
        float s = max(-alt_m, 0.0);
        float band_mix = u_detail * (1.0 - smoothstep(0.55 * u_band_depth, u_band_depth, s));
        vec3 col = vec3(0.0);
        if (band_mix < 0.999) {
            float rn = min(d / surf_px, 1.0);
            vec3 n = vec3(dir * rn, sqrt(max(1.0 - rn * rn, 0.0)));
            col = globe(n, surf_px);
        }
        if (band_mix > 0.001) {
            // slope-aware light on the lip: outward normal = radial - tan(slope) * tangent
            vec2 nrm = normalize(dir - tan_slope * vec2(-dir.y, dir.x));
            float lam = dot(nrm, u_sun2);
            col = mix(col, ground_band(w / u_ppm, s, hn, lam, day2), band_mix);
        }
        acc = mix(acc, vec4(col, 1.0), ground);
    }
    if (ring_front > 0.5) acc = over(ring, acc);

    // Map view: a world drawn at the minimum size gets a soft glow of its own
    // colour, so a three-pixel planet can still be found among the stars.
    if (u_marker > 0.0) {
        vec3 tint = wake(mix(mix(u_c_low, u_c_high, 0.5), u_atm_color, 0.35 * clamp(AIR, 0.0, 1.0)));
        tint = tint / max(max(tint.r, max(tint.g, tint.b)), 0.05);
        float fall = exp(-max(d / u_radius - 0.6, 0.0) * 1.15);
        acc.rgb += tint * fall * 0.55 * u_marker * (0.35 + 0.65 * smoothstep(-0.6, 0.6, mu)) * (1.0 - smoothstep(3.2, 4.0, d / u_radius));
    }

    if (acc.a <= 0.0 && acc.r + acc.g + acc.b <= 0.0) discard;
    frag = acc;
}
