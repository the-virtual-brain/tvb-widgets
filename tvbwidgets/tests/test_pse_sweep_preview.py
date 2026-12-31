# -*- coding: utf-8 -*-
#
# "TheVirtualBrain - Widgets" package
#
# (c) 2022-2026, TVB Widgets Team
#

import pytest
from tvb.simulator.simulator import Simulator
from tvbwidgets.ui import pse_launcher_widget as pse


@pytest.fixture
def launcher(mocker):
    mocker.patch("tvbwidgets.ui.pse_launcher_widget.display")
    widget = pse.PSELauncher(Simulator(), hpc_config=object())
    widget.min_range1.value, widget.max_range1.value, widget.step1.value = 0, 1, 0.25
    widget.min_range2.value, widget.max_range2.value, widget.step2.value = 1, 4, 1
    return widget


@pytest.mark.parametrize("start, stop, step", [
    (0, 2, 0), (1, 1, 0.1), (0, 2, -1), (2, 0, 1), (0, float("inf"), 1),
])
def test_invalid_range_blocks_both_launches(launcher, mocker, start, stop, step):
    local = mocker.patch("tvbwidgets.ui.pse_launcher_widget.launch_local_param")
    hpc = mocker.patch("tvbwidgets.ui.pse_launcher_widget.HPCLaunch")
    launcher.min_range2.value, launcher.max_range2.value, launcher.step2.value = start, stop, step
    assert launcher.launch_local_button.disabled and launcher.launch_hpc_button.disabled
    assert "Parameter 2" in launcher.sweep_info.value
    launcher.launch_local_button.click()
    launcher.launch_hpc_button.click()
    local.assert_not_called()
    hpc.assert_not_called()
    assert "in progress" not in launcher.message_area.value


def test_preview_updates_without_building_arrays(launcher, mocker):
    build = mocker.patch("tvbwidgets.ui.pse_launcher_widget.np.arange")
    assert "4 × 3 = 12" in launcher.sweep_info.value
    launcher.step1.value = 0
    assert launcher.launch_local_button.disabled
    launcher.step1.value = 0.5
    assert "2 × 3 = 6" in launcher.sweep_info.value
    assert not launcher.launch_local_button.disabled
    assert not launcher.launch_hpc_button.disabled
    build.assert_not_called()


def test_descending_range_and_hpc_availability():
    launcher = pse.PSELauncher(Simulator())
    launcher.min_range1.value, launcher.max_range1.value, launcher.step1.value = 3, 0, -1
    assert launcher.compute_params_values(launcher.param_1.value) == [3, 2, 1]
    assert "3 ×" in launcher.sweep_info.value
    assert not launcher.launch_local_button.disabled
    assert launcher.launch_hpc_button.disabled


def test_connectivity_uses_list_length_and_distinct_parameters():
    launcher = pse.PSELauncher(Simulator(), connectivity_list=[object(), object()])
    launcher.param_1.value = "connectivity"
    launcher.param_2.value = "conduction_speed"
    launcher.min_range2.value, launcher.max_range2.value, launcher.step2.value = 1, 4, 1
    assert "2 × 3 = 6" in launcher.sweep_info.value
    launcher.param_2.value = "connectivity"
    assert launcher.launch_local_button.disabled


def test_valid_launch_matches_preview(launcher, mocker):
    local = mocker.patch("tvbwidgets.ui.pse_launcher_widget.launch_local_param")
    launcher.launch_local_button.click()
    local.assert_called_once()
    x_values, y_values = local.call_args.args[3:5]
    assert x_values == [0, 0.25, 0.5, 0.75]
    assert y_values == [1, 2, 3]
    assert launcher.progress.max == 13
