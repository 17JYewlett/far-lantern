"""Optional hardware for `World`: parachutes, the escape tower and injected failures.

A mixin, like warp.py and placement.py. `World._physics_step` calls

    _features_before(dt)     before flight.advance: outside forces and extra plumes for this step
    _keep_leaking_boosters() right after flight.advance: a failing booster does not drop when dry
    _features_after(dt)      at the end of the step: timers, automatic opening, jettison, break-up

Everything here is theme-free and deterministic. The public calls are
`deploy_parachutes`, `arm_parachutes`, `fire_escape`, `inject_failure` and
the read-only queries; see parachute.py, escape.py and failure.py.
"""
from __future__ import annotations

from .escape import EscapeBurn, EscapeMixin
from .failure import Failure, FailureMixin
from .parachute import ChuteState, ParachuteMixin
from .partgraph import Cell


class FeaturesMixin(ParachuteMixin, EscapeMixin, FailureMixin):
    """Parachutes, the escape tower and failures, as one mixin for `World`."""

    def _init_features(self) -> None:
        self._chutes: dict[Cell, ChuteState] = {}
        self._escape: EscapeBurn | None = None
        self.failures: list[Failure] = []

    def _reset_features(self) -> None:
        """Repack every parachute, put out the escape motor and forget planned failures (placement does this)."""
        self._chutes.clear()
        self._escape = None
        self.failures.clear()
        v = self.vessel
        v.ext_fwd = v.ext_right = v.ext_torque = 0.0
        v.hanging = False
        v.extra_plumes.clear()

    def _features_busy(self) -> bool:
        """Something other than the engines is pushing (or about to): rails warp must wait."""
        return self._escape is not None or self._failure_busy()

    def _features_before(self, dt: float) -> None:
        v = self.vessel
        v.ext_fwd = v.ext_right = v.ext_torque = 0.0
        v.hanging = False
        if v.extra_plumes:
            v.extra_plumes.clear()
        if v.destroyed:
            return
        self._chutes_before(dt)
        self._escape_before(dt)
        self._failures_before(dt)

    def _features_after(self, dt: float) -> None:
        self._escape_after(dt)
        self._failures_after(dt)
        self._chutes_after(dt)
