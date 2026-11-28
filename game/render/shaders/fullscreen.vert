#version 330
// One triangle that covers the whole target, built from gl_VertexID (no buffers).
// uv is 0..1 with the origin at the bottom-left (OpenGL convention).
out vec2 uv;
void main() {
    vec2 p = vec2(float((gl_VertexID << 1) & 2), float(gl_VertexID & 2));
    uv = p;
    gl_Position = vec4(p * 2.0 - 1.0, 0.0, 1.0);
}
