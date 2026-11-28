"""Print the numbers the simulation is tuned to: the system table and the starter rockets.

    .venv/bin/python tools/sim_report.py              # tables only (instant)
    .venv/bin/python tools/sim_report.py --fly        # also fly the test missions and time them
    .venv/bin/python tools/sim_report.py --markdown   # tables as Markdown, to paste into docs/PHYSICS.md
    .venv/bin/python tools/sim_report.py --seed 3
    .venv/bin/python tools/sim_report.py --fly --missions   # only the mission flights (fast)

Both solar systems are reported ("sol" and "red_dust"), and the mission
rockets of game/sim/missions.py are flown the way tests/test_sim_missions.py
flies them, with their times. --fly also flies the Explorer to the Moon and to
Mars (game/sim/interplanetary.py), the flights the goal times in
game/content/tuning.py were measured from.

Everything here is derived from the data tables (game/sim/system_gen.py and
game/sim/parts.py) by the same code the game runs, so it cannot go stale.
Headless: no window, no pygame.
"""
from __future__ import annotations

import argparse
import math
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from game import config  # noqa: E402
from game.sim import (GravityTurnAutopilot, World, autopilot, generate_system, parts,  # noqa: E402
                      starter_designs)
from game.sim import interplanetary, missions  # noqa: E402
from game.sim import orbit as O  # noqa: E402
from game.sim.bodies import Body, SolarSystem  # noqa: E402


def fmt_time(seconds: float) -> str:
    if not math.isfinite(seconds):
        return "-"
    if seconds < 120.0:
        return f"{seconds:.0f} s"
    if seconds < 7200.0:
        return f"{seconds / 60.0:.1f} min"
    return f"{seconds / 3600.0:.1f} h"


def table(headers: list[str], rows: list[list[str]], markdown: bool) -> str:
    if markdown:
        out = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
        out += ["| " + " | ".join(r) + " |" for r in rows]
        return "\n".join(out)
    widths = [max(len(h), *(len(r[i]) for r in rows)) for i, h in enumerate(headers)]
    line = "  ".join(h.ljust(w) for h, w in zip(headers, widths))
    out = [line, "  ".join("-" * w for w in widths)]
    out += ["  ".join(c.ljust(w) for c, w in zip(r, widths)) for r in rows]
    return "\n".join(out)


def transfer_from_home(system: SolarSystem, body: Body, park_alt: float) -> tuple[str, str, str]:
    """(departure delta-v from low home orbit, flight time, arrival excess speed) as text."""
    home = system.home
    r_park = home.radius + park_alt
    v_park = math.sqrt(home.mu / r_park)
    if body.parent is home:
        dv, _, t = O.hohmann(home.mu, r_park, body.orbit_radius)
        a_t = 0.5 * (r_park + body.orbit_radius)
        v_arrive = math.sqrt(home.mu * (2.0 / body.orbit_radius - 1.0 / a_t))
        return (f"{dv:.1f}", fmt_time(t), f"{abs(body.orbit_speed - v_arrive):.1f}")
    if body.parent is home.parent and body is not home:
        star = home.parent
        _, _, t = O.hohmann(star.mu, home.orbit_radius, body.orbit_radius)
        a_t = 0.5 * (home.orbit_radius + body.orbit_radius)
        v_inf = abs(math.sqrt(star.mu * (2.0 / home.orbit_radius - 1.0 / a_t)) - home.orbit_speed)
        v_inf_arrive = abs(body.orbit_speed - math.sqrt(star.mu * (2.0 / body.orbit_radius - 1.0 / a_t)))
        dv = math.sqrt(v_inf * v_inf + 2.0 * home.mu / r_park) - v_park
        return (f"{dv:.1f}", fmt_time(t), f"{v_inf_arrive:.1f}")
    return ("-", "-", "-")


def system_table(system: SolarSystem, markdown: bool) -> str:
    park = system.home.low_orbit_altitude
    headers = ["body", "parent", "kind", "radius m", "mu m3/s2", "g m/s2", "orbit radius", "orbit period",
               "SOI m", "air top m", "low orbit alt", "low orbit m/s", "low orbit period", "escape m/s",
               "from home: dv m/s", "flight", "arrive m/s"]
    rows = []
    for b in system.bodies:
        alt = b.low_orbit_altitude
        dv, flight, arrive = transfer_from_home(system, b, park)
        rows.append([
            b.name + (" (home)" if b is system.home else ""),
            b.parent.name if b.parent else "-",
            b.visual.kind,
            f"{b.radius:.0f}",
            f"{b.mu:.4g}",
            f"{b.surface_gravity:.2f}",
            f"{b.orbit_radius:.0f}" if b.parent else "-",
            fmt_time(abs(b.orbit_period)) if b.parent else "-",
            f"{b.soi_radius:.0f}" if math.isfinite(b.soi_radius) else "-",
            f"{b.atmosphere_height:.0f}" if b.atmosphere_height else "-",
            f"{alt:.0f}",
            f"{b.circular_speed(alt):.1f}",
            fmt_time(b.circular_period(alt)),
            f"{b.escape_speed():.1f}",
            dv, flight, arrive,
        ])
    return table(headers, rows, markdown)


def landing_table(system: SolarSystem, markdown: bool) -> str:
    headers = ["body", "landable", "terrain min..max m", "capture dv m/s", "orbit to ground m/s",
               "straight down from SOI m/s"]
    rows = []
    home = system.home
    park = home.radius + home.low_orbit_altitude
    for b in system.bodies:
        if b.parent is None:
            continue
        alt = b.low_orbit_altitude
        r_low = b.radius + alt
        capture = "-"
        if b.parent is home:
            a_t = 0.5 * (park + b.orbit_radius)
            v_inf = abs(b.orbit_speed - math.sqrt(home.mu * (2.0 / b.orbit_radius - 1.0 / a_t)))
            capture = f"{O.capture_delta_v(b.mu, v_inf, r_low):.1f}"
        fall = math.sqrt(2.0 * b.mu * (1.0 / b.radius - 1.0 / b.soi_radius))
        rows.append([
            b.name, "yes" if b.landable else "no (crash)",
            f"{b.terrain_min:+.1f} .. {b.terrain_max:+.1f}",
            capture, f"{b.circular_speed(alt):.1f}", f"{fall:.1f}",
        ])
    return table(headers, rows, markdown)


def parts_table(markdown: bool) -> str:
    headers = ["id", "name", "size", "mount", "dry kg", "fuel kg", "thrust N", "exhaust m/s", "burn kg/s",
               "gimbal deg", "gyro N m", "Cd", "fin m2", "breaks at m/s", "canopy m2", "escape N x s"]
    rows = []
    for pid in parts.PALETTE_ORDER:
        p = parts.get(pid)
        rows.append([
            p.id, p.name, f"{p.width}x{p.height}", p.mount, f"{p.dry_mass:.0f}",
            f"{p.fuel_capacity:.0f}" if p.fuel_capacity else "-",
            f"{p.thrust:.0f}" if p.thrust else "-",
            f"{p.exhaust_velocity:.0f}" if p.thrust else "-",
            f"{p.thrust / p.exhaust_velocity:.1f}" if p.thrust else "-",
            f"{p.gimbal_deg:g}" if p.gimbal_deg else "-",
            f"{p.reaction_torque:.0f}" if p.reaction_torque else "-",
            f"{p.drag_coefficient:g}", f"{p.fin_area:g}" if p.fin_area else "-",
            f"{p.impact_tolerance:g}",
            f"{p.chute_area:g}" if p.chute_area else "-",
            f"{p.escape_thrust:.0f} x {p.escape_burn:g}" if p.escape_thrust else "-",
        ])
    return table(headers, rows, markdown)


def designs_table(system: SolarSystem, markdown: bool) -> str:
    headers = ["design", "parts", "wet kg", "dry kg", "fuel kg", "thrust N", "TWR home", "delta-v m/s",
               "per stage", "burn s", "CoM gy", "CoP gy", "size m", "warnings"]
    rows = []
    homes = {mid: generate_system(system.seed, system=spec.system).home for mid, spec in missions.MISSION_STARTS.items()}
    named = list(starter_designs().items()) + list(missions.mission_designs().items())
    for name, d in named:
        s = d.stats(homes.get(name, system.home))
        ok, msg = d.validate()
        rows.append([
            name, str(s.part_count), f"{s.wet_mass:.0f}", f"{s.dry_mass:.0f}", f"{s.fuel_mass:.0f}",
            f"{s.thrust:.0f}", f"{s.twr:.2f}", f"{s.delta_v:.0f}",
            " + ".join(f"{x:.0f}" for x in s.stage_delta_v), f"{s.burn_time:.1f}",
            f"{s.com[1]:.2f}", f"{s.cop[1]:.2f}", f"{s.width_m:.0f}x{s.height_m:.0f}",
            "; ".join(s.warnings) if s.warnings else ("none" if ok else msg),
        ])
    return table(headers, rows, markdown)


def fly_report(seed: int, markdown: bool) -> str:
    """Fly the missions the tests fly and report what happened."""
    rows = []
    dt = config.PHYSICS_DT
    for name, options in (("Starter", {}), ("Starter", {"turn_end": 105.0}), ("Hopper", {}), ("Explorer", {})):
        world = World(generate_system(seed), starter_designs()[name])
        pilot = GravityTurnAutopilot(world, 200.0, **options)
        peak_q = peak_g = 0.0
        wall = time.perf_counter()
        steps = 0
        while not pilot.done and world.time < 300.0:
            pilot.update(dt)
            world.simulate(dt)
            steps += 1
            peak_q = max(peak_q, world.vessel.dynamic_pressure)
            peak_g = max(peak_g, world.vessel.felt_acceleration()[0])
        wall = time.perf_counter() - wall
        o = world.orbit()
        home = world.system.home
        v = world.vessel
        rows.append([
            name + (" (steep, turn_end=105)" if options else ""),
            "orbit" if pilot.done and not pilot.failed else "FAILED",
            f"{pilot.elapsed:.1f}", f"{o.ra - home.radius:.0f} x {o.rp - home.radius:.0f}",
            f"{v.fuel_fraction * 100.0:.1f} %", f"{v.delta_v_left():.0f}", f"{peak_q:.0f}", f"{peak_g / 9.0:.2f}",
            f"{wall / max(1, steps) * 1e6:.1f}",
        ])
    out = [table(["flight to 200 m orbit", "result", "time s", "Ap x Pe m", "tank fuel left",
                  "stage dv left m/s", "max q Pa", "max g", "sim us/step"], rows, markdown)]

    world = World(generate_system(seed), starter_designs()["Explorer"])
    wall = time.perf_counter()
    legs = []
    ok = autopilot.fly_to_orbit(world, 200.0)
    legs.append(["low orbit", "ok" if ok else "FAILED", fmt_time(world.time), f"{world.vessel.fuel:.0f}"])
    moon = world.system.get("moon")
    ok = ok and autopilot.fly_transfer(world, moon.id)
    legs.append([f"inside {moon.name}'s sphere of influence", "ok" if ok else "FAILED", fmt_time(world.time),
                 f"{world.vessel.fuel:.0f}"])
    world.stage()
    ok = ok and autopilot.fly_landing(world)
    v = world.vessel
    legs.append([f"standing on {moon.name}", "ok" if ok else "FAILED", fmt_time(world.time), f"{v.fuel:.0f}"])
    wall = time.perf_counter() - wall
    out.append("")
    out.append(table(["Explorer mission leg", "result", "mission clock", "tank fuel kg"], legs, markdown))
    out.append("")
    out.append(f"Lander after touchdown: {v.fuel_fraction * 100.0:.0f} % fuel, {v.delta_v_left():.0f} m/s of delta-v left, "
               f"{len(v.design.parts)} parts. Whole mission simulated in {wall:.2f} s of wall-clock time.")

    # Mars: the half-ellipse and a faster arc (the "Land on Mars" goal times)
    rows = []
    for label, factor in (("half-ellipse", 1.0), ("faster arc (far side +15 %)", 1.15)):
        world = World(generate_system(seed), starter_designs()["Explorer"])
        wall = time.perf_counter()
        ok = autopilot.fly_to_orbit(world, 200.0)
        mars = world.system.get("mars")
        reach = mars.orbit_radius * factor
        plan = interplanetary.plan_departure(world, mars.id, reach=reach) if ok else None
        ok = ok and plan is not None and interplanetary.fly_interplanetary(world, mars.id, reach=reach)
        arrive = world.time
        if ok:
            world.stage()
            ok = autopilot.fly_landing(world, timeout=30000.0, coast_warp=5)
        rows.append([label, "landed" if ok else "FAILED",
                     fmt_time(plan.burn_time) if plan else "-", f"{plan.delta_v:.1f}" if plan else "-",
                     fmt_time(arrive), fmt_time(world.time), f"{world.vessel.delta_v_left():.0f}",
                     f"{time.perf_counter() - wall:.2f}"])
    out.append("")
    out.append(table(["Explorer to Mars", "result", "burn at", "burn m/s", "in Mars's sphere", "standing on Mars",
                      "delta-v left m/s", "wall s"], rows, markdown))
    return "\n".join(out)


def mission_report(seed: int, markdown: bool) -> str:
    """Fly the mission rockets as tests/test_sim_missions.py does; report times and touchdowns."""
    dt = config.PHYSICS_DT
    rows = []

    def touchdown(events) -> str:
        e = next((e for e in events if e.kind == "touchdown"), None)
        return f"{e.data['speed']:.1f} m/s{' safe' if e.data['safe'] else ''}" if e else "-"

    def from_pad(w) -> str:
        return f"{abs(O.wrap_angle(w.vessel.up_angle() - w.system.pad_angle)) * w.vessel.body.radius:.0f} m"

    # Cold Soak: full throttle straight up, parachute armed a second after liftoff
    w = missions.mission_world("cold_soak", seed)
    v, t0, events, apex = w.vessel, w.time, [], 0.0
    v.input_throttle = 1.0
    while w.time - t0 < 200.0 and not any(e.kind in ("landed", "crash") for e in events):
        if w.time - t0 > 1.0 and w.chute_state() == "packed":
            w.deploy_parachutes()
        w.simulate(dt)
        events += w.drain_events()
        apex = max(apex, v.altitude())
    rows.append(["cold_soak", "pad -> above the air -> pad", "landed" if v.landed else "FAILED",
                 f"{w.time - t0:.1f}", f"apex {apex:.0f} m", touchdown(events), from_pad(w)])

    # Long Lantern to orbit
    w = missions.mission_world("long_lantern", seed)
    t0 = w.time
    ok = autopilot.fly_to_orbit(w)
    o = w.orbit()
    rows.append(["long_lantern", "pad -> low orbit (autopilot)", "orbit" if ok else "FAILED", f"{w.time - t0:.1f}",
                 f"{o.ra - w.system.home.radius:.0f} x {o.rp - w.system.home.radius:.0f} m", "-", "-"])

    # Long Lantern abort: leak 2 s after liftoff, tower fired 0.5 / 1.5 / 3 s later; and a missed abort
    for react in (0.5, 1.5, 3.0, None):
        w = missions.mission_world("long_lantern", seed)
        v, t0, events, fired = w.vessel, w.time, [], False
        w.inject_failure("booster", "joint_leak", t0 + 2.0)
        v.input_throttle = 1.0
        while w.time - t0 < 150.0 and not any(e.kind in ("landed", "crash") for e in events):
            if react is not None and not fired and w.time - t0 >= 2.0 + react:
                v.input_throttle = 0.0
                fired = w.fire_escape()
                w.deploy_parachutes()
            w.simulate(dt)
            events += w.drain_events()
        what = "leak T+2, tower fired " + (f"{react:g} s later" if react is not None else "never")
        end = next((e.kind for e in events if e.kind in ("landed", "crash")), "-")
        rows.append(["long_lantern", what, end, f"{w.time - t0:.1f}", "", touchdown(events), from_pad(w)])

    # Red Dust Lander: down by the base, three crew aboard, back up
    spec = missions.MISSION_STARTS["red_dust_lander"]
    w = missions.mission_world("red_dust_lander", seed)
    t0 = w.time
    ok = missions.fly_site_landing(w, spec.burn_lead_deg)
    events = w.drain_events()
    rows.append(["red_dust_lander", f"orbit {spec.orbit_lead_deg:g} deg before the base -> base",
                 "landed" if ok else "FAILED", f"{w.time - t0:.1f}", f"fuel {w.vessel.fuel_fraction * 100:.0f} %",
                 touchdown(events), from_pad(w)])
    w.vessel.set_cargo(3 * missions.CREW_MASS_KG)
    t0 = w.time
    ok = autopilot.fly_to_orbit(w)
    rows.append(["red_dust_lander", "base -> low orbit, three crew", "orbit" if ok else "FAILED", f"{w.time - t0:.1f}",
                 f"dv left {w.vessel.delta_v_left():.0f} m/s", "-", "-"])
    return table(["mission", "flight", "result", "time s", "note", "touchdown", "from pad/base"], rows, markdown)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seed", type=int, default=config.DEFAULT_SEED)
    ap.add_argument("--fly", action="store_true", help="also fly the autopilot missions and report the results")
    ap.add_argument("--missions", action="store_true", help="with --fly: only the mission rockets (skip the Explorer)")
    ap.add_argument("--markdown", action="store_true", help="print Markdown tables")
    args = ap.parse_args()

    system = generate_system(args.seed)
    home = system.home

    def section(title: str) -> None:
        print(("\n### " if args.markdown else "\n== ") + title + ("" if args.markdown else " =="))
        print()

    for name in ("sol", "red_dust"):
        sys_n = generate_system(args.seed, system=name)
        h = sys_n.home
        section(f"System {name!r} (seed {args.seed}; transfers start from a {h.low_orbit_altitude:.0f} m orbit of {h.name})")
        print(system_table(sys_n, args.markdown))
        section(f"Landing numbers, {name!r}")
        print(landing_table(sys_n, args.markdown))
    section("Parts")
    print(parts_table(args.markdown))
    section("Starter and mission designs (TWR on each one's home world)")
    print(designs_table(system, args.markdown))
    if args.fly:
        if not args.missions:
            section("Flown by the autopilots")
            print(fly_report(args.seed, args.markdown))
        section("Mission rockets, flown")
        print(mission_report(args.seed, args.markdown))
    print()
    print(f"Physics step {config.PHYSICS_DT * 1000:.2f} ms. Warp levels {config.WARP_LEVELS}; "
          f"up to {config.PHYSICS_WARP_MAX}x runs extra fixed steps, above that the orbit is analytic.")


if __name__ == "__main__":
    main()
