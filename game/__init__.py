"""Far Lantern (working title): a cozy rocket-building and spaceflight sandbox.

Package map (see docs/ARCHITECTURE.md for the contracts between these):

    game.config    central tunables
    game.visuals   cosmetic description of a celestial body (shared by sim and render)
    game.sim       pure-Python simulation: bodies, orbits, vessels, world. No pygame imports.
    game.render    moderngl pipeline: HDR scene, planets, particles, bloom, tonemap
    game.art       procedural rocket-part sprites (pygame Surfaces)
    game.ui        HUD and builder widgets (pygame Surfaces)
    game.audio     procedural sound (numpy -> pygame.mixer)
    game.content   theme-dependent layer: discoveries, reports, the "hook"
    game.scenes    build scene, flight scene
    game.app       window, GL context, main loop
"""

__version__ = "0.1.0"
