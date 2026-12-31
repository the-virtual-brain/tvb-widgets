# -*- coding: utf-8 -*-
#
# "TheVirtualBrain - Widgets" package
#
# (c) 2022-2026, TVB Widgets Team
#

import numpy as np
from tvb.datatypes.connectivity import Connectivity
from tvb.simulator.integrators import HeunDeterministic, HeunStochastic
from tvb.simulator.simulator import Simulator
from tvbwidgets.core.pse.parameters import SimSeq
from tvbwidgets.ui.pse_launcher_widget import PSELauncher


def test_noise_parameter_sweep():
    simulator = Simulator(connectivity=Connectivity.from_file(), integrator=HeunStochastic())
    launcher = PSELauncher(simulator)
    noise_keys = [key for key in launcher.param_1.options if key.endswith(".nsig")]
    assert noise_keys == ["integrator.noise.nsig"]

    sweep = SimSeq(template=simulator, params=noise_keys,
                   values=[[np.array([0.2])], [np.array([0.5])]])
    first, second = sweep
    np.testing.assert_array_equal(first.integrator.noise.nsig, [0.2])
    np.testing.assert_array_equal(second.integrator.noise.nsig, [0.5])


def test_deterministic_integrator_has_no_noise_parameters():
    launcher = PSELauncher(Simulator(integrator=HeunDeterministic()))
    assert "conduction_speed" in launcher.params_dict
    assert not any(key.startswith("integrator.noise.") for key in launcher.params_dict)
