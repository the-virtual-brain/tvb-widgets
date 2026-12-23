# -*- coding: utf-8 -*-
#
# "TheVirtualBrain - Widgets" package
#
# (c) 2022-2026, TVB Widgets Team
#

import numpy as np

from tvbwidgets.core.pse.pse_data import PSEData, PSEStorage
from tvbwidgets.ui.pse_widget import PSEWidget


def test_pse_widget_title(tmp_path):
    file_name = str(tmp_path / "pse.h5")
    pse_result = PSEData(x_title="noise", y_title="coupling", x_value=[0.1, 0.2], y_value=[1.0, 2.0],
                         metrics_names=["GlobalVariance"], results=np.zeros((1, 2, 2)))
    pse_file = PSEStorage(file_name)
    pse_file.store(pse_result)
    pse_file.close()

    widget = PSEWidget(file_name)

    assert widget.figure.layout.title.text == "PSE Visualizer"
    assert widget.figure.layout.title.font.size == 20
