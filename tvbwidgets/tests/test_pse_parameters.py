# -*- coding: utf-8 -*-
#
# "TheVirtualBrain - Widgets" package
#
# (c) 2022-2026, TVB Widgets Team
#

import numpy as np
from tvbwidgets.core.pse.parameters import SaveDataToDisk
from tvbwidgets.core.pse.pse_data import PSEData, PSEStorage


def _load_pse_data(file_path):
    loaded = PSEData()
    with PSEStorage(str(file_path)) as storage:
        storage.load_into(loaded)
    return loaded


def test_save_data_to_disk_multiple_metrics(tmp_path):
    x_vals = [0.0, 1.0]
    y_vals = [0.0, 1.0, 2.0]
    metrics = ["GlobalVariance", "KuramotoIndex", "VarianceNodeVariance"]

    # Simulate JobLibExec/DaskExec output: (X * Y, M) with y varying fastest
    metric_data = [
        np.hstack([float(10 * i + j), float(100 + 10 * i + j), float(200 + 10 * i + j)])
        for i in range(len(x_vals))
        for j in range(len(y_vals))
    ]

    output_file = tmp_path / "pse_multi_metric.h5"
    saver = SaveDataToDisk("param1", "param2", x_vals, y_vals, metrics, str(output_file))
    saver(metric_data)

    loaded = _load_pse_data(output_file)

    assert loaded.x_title == "param1"
    assert loaded.y_title == "param2"
    assert loaded.x_value == x_vals
    assert loaded.y_value == y_vals
    assert loaded.metrics_names == metrics
    assert loaded.results.shape == (3, 2, 3)

    expected_m0 = np.array([[0.0, 1.0, 2.0], [10.0, 11.0, 12.0]])
    expected_m1 = np.array([[100.0, 101.0, 102.0], [110.0, 111.0, 112.0]])
    expected_m2 = np.array([[200.0, 201.0, 202.0], [210.0, 211.0, 212.0]])

    np.testing.assert_array_equal(loaded.results[0], expected_m0)
    np.testing.assert_array_equal(loaded.results[1], expected_m1)
    np.testing.assert_array_equal(loaded.results[2], expected_m2)


def test_save_data_to_disk_single_metric(tmp_path):
    x_vals = [0.0, 1.0]
    y_vals = [0.0, 1.0, 2.0]
    metrics = ["GlobalVariance"]

    metric_data = [
        np.hstack([float(10 * i + j)])
        for i in range(len(x_vals))
        for j in range(len(y_vals))
    ]

    output_file = tmp_path / "pse_single_metric.h5"
    saver = SaveDataToDisk("param1", "param2", x_vals, y_vals, metrics, str(output_file))
    saver(metric_data)

    loaded = _load_pse_data(output_file)

    assert loaded.results.shape == (1, 2, 3)
    expected = np.array([[0.0, 1.0, 2.0], [10.0, 11.0, 12.0]])
    np.testing.assert_array_equal(loaded.results[0], expected)


def test_save_data_to_disk_preserves_nan_position(tmp_path):
    x_vals = [0.0, 1.0]
    y_vals = [0.0, 1.0, 2.0]
    metrics = ["GlobalVariance", "KuramotoIndex"]

    metric_data = [
        np.hstack([float(10 * i + j), float(100 + 10 * i + j)])
        for i in range(len(x_vals))
        for j in range(len(y_vals))
    ]
    # Set metric 1 at (i=1, j=2) (flat index 1 * 3 + 2 = 5) to NaN
    metric_data[5][1] = np.nan

    output_file = tmp_path / "pse_nan_metric.h5"
    saver = SaveDataToDisk("param1", "param2", x_vals, y_vals, metrics, str(output_file))
    saver(metric_data)

    loaded = _load_pse_data(output_file)

    expected_m0 = np.array([[0.0, 1.0, 2.0], [10.0, 11.0, 12.0]])
    expected_m1 = np.array([[100.0, 101.0, 102.0], [110.0, 111.0, np.nan]])

    assert loaded.results.shape == (2, 2, 3)
    np.testing.assert_array_equal(loaded.results[0], expected_m0)
    np.testing.assert_array_equal(loaded.results[1], expected_m1)
