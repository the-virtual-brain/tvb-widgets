# -*- coding: utf-8 -*-
#
# "TheVirtualBrain - Widgets" package
#
# (c) 2022-2026, TVB Widgets Team
#
"""
..moduleauthor:: Priya Yadav <priyayadav012004@gmail.com>
..moduleauthor:: Paula Prodan <paula.prodan@codemart.ro>
"""

import k3d
import numpy
from IPython.core.display_functions import display
from ipywidgets import HBox, BoundedFloatText, Layout, Text, Tab, HTML, Output
from matplotlib import pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.gridspec import GridSpec

from tvbwidgets.ui.base_widget import TVBWidget, K3D_CANVAS_STYLE
from tvbwidgets.ui.color_schemes import DEFAULT_COLOR_SCHEME, get_color_scheme, get_empty_cell_color

MIN_CONDUCTION_SPEED = 0.1
MAX_CONDUCTION_SPEED = 20.0
NO_VALUE_BAND = 0.04


class SpaceTimeVisualizerWidget(TVBWidget):

    def __init__(self, connectivity, width=900, height=600, color_scheme=DEFAULT_COLOR_SCHEME, **kwargs):
        super().__init__(**kwargs)
        self.connectivity = connectivity
        self.color_scheme = get_color_scheme(color_scheme)
        self.empty_cell_color = get_empty_cell_color(self.color_scheme)
        self.width = width
        self.height = height

        self._add_options()
        self.conduction_speed = self.options.children[0].value
        self.from_time = self.options.children[1].value
        self.to_time = self.options.children[2].value
        self.num_slices = 6
        self.picked_slice_id = None

        self._prepare_widget()

    def _prepare_widget(self):
        self.hbox = HBox(layout=self.DEFAULT_BORDER)
        self.tab = Tab(layout=self.DEFAULT_BORDER)

        self.plot = self._prepare_plot()
        self._prepare_scene()

        self.interactive_plot = Output(layout=Layout(width=str(self.width) + 'px', height=str(self.height) + 'px'))
        with self.interactive_plot:
            display(HTML(K3D_CANVAS_STYLE))
            self.plot.display()

        self.plot_overview = Output()
        self._create_plots_overview()
        self._update_slices_visibility()
        with self.plot_overview:
            display(self.fig)

        self.tab.children = [self.interactive_plot, self.plot_overview]
        self.tab.set_title(0, "Interactive Viewer")
        self.tab.set_title(1, "Plots Overview")

        self._prepare_plot_details()
        self.hbox.children = [self.tab, self.plot_details]

    def _get_intervals(self):
        intervals = numpy.linspace(self.from_time, self.to_time, self.num_slices + 1)
        return intervals

    def _prepare_connectivity(self, slice_id):
        """Prepares data for different slices."""
        intervals = self._get_intervals()
        if slice_id == 0:
            slice_range = self.to_time
            prev_slice_range = self.from_time
        else:
            slice_range = intervals[slice_id]
            prev_slice_range = intervals[slice_id - 1]
        time_delay = self.connectivity.tract_lengths / self.conduction_speed
        mask = (time_delay <= slice_range) & (time_delay >= prev_slice_range)
        connectivity = numpy.where(mask, self.connectivity.weights, 0)
        return connectivity

    def _get_x_translation(self, slice_id):
        if slice_id == 0:
            return - 1 / 5
        return slice_id / 5

    def _get_z_translation(self, slice_id):
        if slice_id == 0:
            return - 1 / 3
        return slice_id / 10

    def _get_transform_matrix(self, slice_id=0):
        translate = numpy.array([
            [1, 0, 0, 0 + self._get_x_translation(slice_id)],
            [0, -1, 0, 0],
            [0, 0, 1, 0 + self._get_z_translation(slice_id)],
            [0, 0, 0, 1]
        ], dtype=numpy.float32)

        return translate

    def _get_color_range(self):
        max_weight = float(numpy.max(self.connectivity.weights))
        if max_weight <= 0:
            max_weight = 1.0
        return [0, max_weight]

    def _get_texture_color_range(self):
        max_weight = self._get_color_range()[1]
        return [-NO_VALUE_BAND * max_weight / (1 - NO_VALUE_BAND), max_weight]

    def _get_texture_attribute(self, connectivity_slice):
        return numpy.where(connectivity_slice == 0, -self._get_color_range()[1], connectivity_slice)

    def _get_texture(self, connectivity_slice, slice_id):
        texture = k3d.texture(attribute=self._get_texture_attribute(connectivity_slice),
                              color_map=self._custom_colormap(None),
                              color_range=self._get_texture_color_range(),
                              name='Slice',
                              interpolation=False,
                              model_matrix=self._get_transform_matrix(slice_id))
        return texture

    def _change_camera_position(self, slice_id=None):
        if slice_id is None:
            # All slices view
            self.plot.camera = [-2.5, 0, 1.5,  # camera position
                                0, 0, 0,  # look at center of grid
                                0, 1, 0]
        else:
            # Single slice view
            self.plot.camera = [0 + self._get_x_translation(slice_id), 0, 2 + self._get_z_translation(slice_id),
                                0 + self._get_x_translation(slice_id), 0, 0,
                                0, 1, 0]

    def _switch_scene(self, params):
        clicked_id = params.get('K3DIdentifier')
        if self.picked_slice_id != clicked_id:
            for i in range(len(self.plot.objects)):
                texture = self.plot.objects[i]
                if texture.id != clicked_id:
                    texture.visible = False
                else:
                    self._change_camera_position(i)
                    intervals = self._get_intervals()
                    if i == 0:
                        self.selection.value = f"{intervals[0]:.2f} .. {intervals[-1]:.2f}"
                    else:
                        self.selection.value = f"{intervals[i - 1]:.2f} .. {intervals[i]:.2f}"
            self.picked_slice_id = clicked_id
        else:
            self._show_all_slices()

    def _show_all_slices(self):
        self.picked_slice_id = None
        self._change_camera_position()
        self._update_slices_visibility()
        self.selection.value = "None"

    def _update_slices_visibility(self):
        single_slice = self.from_time == self.to_time
        if self.picked_slice_id is None:
            for idx, texture in enumerate(self.plot.objects):
                texture.visible = idx == 0 or not single_slice
        for ax in self.ims[1:]:
            ax.set_visible(not single_slice)

    def _prepare_plot(self):
        plot = k3d.Plot(grid_visible=False, camera_auto_fit=False, camera_no_rotate=True, camera_no_zoom=True,
                        camera_no_pan=True, camera_fov=30, menu_visibility=False, background_color=0x999999)
        return plot

    def _prepare_scene(self):
        for i in range(self.num_slices + 1):
            connectivity_slice = self._prepare_connectivity(i)
            texture = self._get_texture(connectivity_slice, i)
            texture.click_callback = self._switch_scene
            self.plot += texture

        self._change_camera_position()

    def display(self):
        display(self.options)
        display(self.hbox)
        self.plot.mode = 'callback'

    def _add_options(self):
        self.options = HBox(layout=self.DEFAULT_BORDER)
        max_time = self.connectivity.tract_lengths.max()
        min_time = self.connectivity.tract_lengths.min()
        self.option_conduction_speed = BoundedFloatText(
            value=1.0,
            min=MIN_CONDUCTION_SPEED,
            max=MAX_CONDUCTION_SPEED,
            step=0.1,
            layout=Layout(width='170px'),
            style={'description_width': 'initial'},
            description='Conduction Speed:',
            disabled=False
        )
        self.option_conduction_speed.observe(self.on_change, names="value")

        self.option_from_time = BoundedFloatText(
            value=min_time,
            min=min_time,
            max=max_time,
            step=0.1,
            layout=Layout(width='160px'),
            description='From[ms]:',
            disabled=False
        )
        self.option_from_time.observe(self.on_change, names="value")

        self.option_to_time = BoundedFloatText(
            value=max_time,
            min=min_time,
            max=max_time,
            step=0.1,
            layout=Layout(width='160px'),
            description='To[ms]:',
            disabled=False
        )
        self.option_to_time.observe(self.on_change, names="value")

        self.selection = Text(
            value="None",
            description="Selection[ms]:",
            style={'description_width': '150px'},
            layout=Layout(width="350px"),
            disabled=True
        )
        self.options.children = [self.option_conduction_speed, self.option_from_time, self.option_to_time,
                                 self.selection]

    def on_change(self, change):
        self.plot_overview.clear_output()
        self.conduction_speed = self.options.children[0].value
        if change["owner"].description == "Conduction Speed:":
            from_time, to_time = self.options.children[1:3]
            new_min = self.connectivity.tract_lengths.min() / self.conduction_speed
            new_max = self.connectivity.tract_lengths.max() / self.conduction_speed
            for option in (from_time, to_time):
                option.unobserve(self.on_change, names="value")
            try:
                self._set_bounds(from_time, new_min, new_max)
                self._set_bounds(to_time, new_min, new_max)
                from_time.value = new_min
                to_time.value = new_max
            finally:
                for option in (from_time, to_time):
                    option.observe(self.on_change, names="value")
        self._swap_reversed_interval()
        self._refresh_plots()

    def _swap_reversed_interval(self):
        from_time, to_time = self.options.children[1:3]
        if from_time.value <= to_time.value:
            return
        for option in (from_time, to_time):
            option.unobserve(self.on_change, names="value")
        from_time.value, to_time.value = to_time.value, from_time.value
        for option in (from_time, to_time):
            option.observe(self.on_change, names="value")

    def _refresh_plots(self):
        self.conduction_speed = self.options.children[0].value
        self.from_time = self.options.children[1].value
        self.to_time = self.options.children[2].value
        self.plot_details.value = self._generate_details()

        for idx in range(len(self.plot.objects)):
            conn_slice = self._prepare_connectivity(idx)
            texture = self.plot.objects[idx]
            texture.attribute = self._get_texture_attribute(conn_slice)
            texture.color_range = self._get_texture_color_range()
            self.ims[idx].imshow(self._custom_colormap(conn_slice))

        self._update_slices_visibility()
        with self.plot_overview:
            display(self.fig)

    @staticmethod
    def _set_bounds(option, new_min, new_max):
        if new_max >= option.min:
            option.max = new_max
            option.min = new_min
        else:
            option.min = new_min
            option.max = new_max

    def update_connectivity(self, connectivity):
        self.connectivity = connectivity
        speed, from_time, to_time = self.options.children[:3]
        from_at_min = from_time.value == from_time.min
        to_at_max = to_time.value == to_time.max

        for option in (speed, from_time, to_time):
            option.unobserve(self.on_change, names="value")
        new_min = connectivity.tract_lengths.min() / speed.value
        new_max = connectivity.tract_lengths.max() / speed.value
        self._set_bounds(from_time, new_min, new_max)
        self._set_bounds(to_time, new_min, new_max)
        if from_at_min:
            from_time.value = new_min
        if to_at_max:
            to_time.value = new_max
        for option in (speed, from_time, to_time):
            option.observe(self.on_change, names="value")

        self._show_all_slices()
        self.plot_overview.clear_output()
        self._refresh_plots()

    def _custom_colormap(self, connectivity):
        empty_color = mcolors.to_rgb(self.empty_cell_color)

        if connectivity is None:
            k3d_scheme = [(0.0, *empty_color), (NO_VALUE_BAND / 2, *empty_color)]
            for x in numpy.linspace(0, 1, max(self.color_scheme.N, 256)):
                r, g, b = self.color_scheme(x)[:3]
                k3d_scheme.append((NO_VALUE_BAND + x * (1 - NO_VALUE_BAND), r, g, b))
            return k3d_scheme

        min_weight, max_weight = self._get_color_range()
        norm = mcolors.Normalize(vmin=min_weight, vmax=max_weight)
        color_data = self.color_scheme(norm(connectivity))[:, :, :3]
        color_data[connectivity == 0] = empty_color
        return color_data

    def _create_plots_overview(self):
        self.fig = plt.figure(figsize=(self.width / 75.65, self.height / 75.65))
        self.ims = []
        gs = GridSpec(3, 4, figure=self.fig)
        n = self.connectivity.weights.shape[0]
        tick_step = 5 if self.width >= 900 else 25

        for i in range(self.num_slices + 1):
            position = gs[int(i / 3), int(i % 3)]
            ax = self.fig.add_subplot(position)
            connectivity = self._prepare_connectivity(i)
            colors = self._custom_colormap(connectivity)
            ax.imshow(colors)
            ax.set_xticks(numpy.arange(0, n, tick_step))
            ax.set_yticks(numpy.arange(0, n, tick_step))
            ax.tick_params(axis="both", labelsize=6)
            self.ims.append(ax)

        self.fig.subplots_adjust(left=0, right=1, top=1, bottom=0, wspace=0.1, hspace=0.25)
        plt.close(self.fig)

    def _prepare_plot_details(self):
        layout = {**self.DEFAULT_BORDER}
        layout['min_width'] = "150px"
        self.plot_details = HTML(
            value=self._generate_details(),
            layout=layout
        )

    @staticmethod
    def _min_non_zero(values):
        non_zero = values[numpy.nonzero(values)]
        if non_zero.size == 0:
            return 0
        return numpy.min(non_zero)

    def _generate_details(self):
        return f"""<br>
                    <div style="line-height:1;">
                    <h3>PLOT DETAILS</h3>
                    <h4>conduction speed:</h4> 
                    <p>{self.conduction_speed} mm/ms</p>
                    <h4>min(non-zero) delay:</h4>
                    <p>{self._min_non_zero(self.connectivity.tract_lengths) / self.conduction_speed} ms</p>
                    <h4>max delay:</h4>
                    <p>{numpy.max(self.connectivity.tract_lengths) / self.conduction_speed} ms</p>
                    <h4>min(non-zero) tract length:</h4>
                    <p>{self._min_non_zero(self.connectivity.tract_lengths)} mm</p>
                    <h4>max tract length:</h4>
                    <p>{numpy.max(self.connectivity.tract_lengths, )} mm</p>
                    <h4>min(non-zero) weight:</h4>
                    <p>{self._min_non_zero(self.connectivity.weights)}</p>
                    <h4>max weight:</h4>
                    <p>{numpy.max(self.connectivity.weights)}</p>
                    </div>"""
