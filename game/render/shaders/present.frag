#version 330
// Copy the finished frame to the window (handles a drawable that is a different
// size from the frame, e.g. a Retina framebuffer).
in vec2 uv;
out vec4 frag;
uniform sampler2D u_src;
void main() { frag = vec4(texture(u_src, uv).rgb, 1.0); }
