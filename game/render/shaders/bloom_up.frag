#version 330
// Bloom upsample: a 3x3 tent filter of the blurrier level. The alpha it writes
// is the scatter amount; the pass is drawn with normal alpha blending, so the
// target becomes mix(this level, blurrier level, scatter). That keeps the total
// energy constant however many levels there are.
in vec2 uv;
out vec4 frag;

uniform sampler2D u_src;
uniform vec2  u_texel;        // 1 / source size
uniform float u_scatter;

void main() {
    vec2 t = u_texel;
    vec3 col = texture(u_src, uv).rgb * 4.0;
    col += (texture(u_src, uv + vec2(t.x, 0.0)).rgb + texture(u_src, uv - vec2(t.x, 0.0)).rgb
          + texture(u_src, uv + vec2(0.0, t.y)).rgb + texture(u_src, uv - vec2(0.0, t.y)).rgb) * 2.0;
    col += texture(u_src, uv + t).rgb + texture(u_src, uv - t).rgb
         + texture(u_src, uv + vec2(t.x, -t.y)).rgb + texture(u_src, uv + vec2(-t.x, t.y)).rgb;
    frag = vec4(col / 16.0, u_scatter);
}
