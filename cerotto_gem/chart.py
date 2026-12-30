"""Native Cairo chart for accessible-volume threshold sweeps."""

from __future__ import annotations

import cairo
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk

from .model import CaseEvent


class ForecastChart(Gtk.DrawingArea):
    def __init__(self):
        super().__init__()
        self.series = []
        self.vocabulary_size = None
        self._surface_cache = None
        self._surface_key = None
        self.set_size_request(480, 320)
        self.set_hexpand(True)
        self.set_vexpand(True)
        self.get_accessible().set_name("Accessible-volume chart")
        self.get_accessible().set_description(
            "Line chart of accessible volume at each probability threshold. The Lab event details provide the text alternative."
        )

    def set_event(self, event: CaseEvent | None) -> None:
        self.series = event.accessible_volume if event and event.event_type == "model_forecast" else []
        measurement = event.details.get("measurement", {}) if event else {}
        self.vocabulary_size = measurement.get("vocabulary_size") if self.series else None
        self.queue_draw()

    def do_draw(self, context: cairo.Context) -> bool:
        allocation = self.get_allocation()
        width = max(1, allocation.width)
        height = max(1, allocation.height)
        style = self.get_style_context()
        background = style.get_background_color(self.get_state_flags())
        foreground = style.get_color(self.get_state_flags())
        bg_rgba = (background.red, background.green, background.blue, background.alpha)
        fg_rgba = (foreground.red, foreground.green, foreground.blue, foreground.alpha)
        cache_key = (width, height, self.vocabulary_size, tuple(self.series), bg_rgba, fg_rgba)
        if self._surface_key == cache_key and self._surface_cache is not None:
            context.set_source_surface(self._surface_cache, 0, 0)
            context.paint()
            return False
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, width, height)
        cr = cairo.Context(surf)
        cr.set_source_rgba(*bg_rgba)
        cr.paint()
        cr.set_source_rgba(fg_rgba[0], fg_rgba[1], fg_rgba[2], 0.85)
        cr.select_font_face("Sans")
        cr.set_font_size(12)
        if not self.series:
            cr.move_to(28, 42)
            cr.show_text("Select a model_forecast event to inspect its threshold sweep.")
        else:
            left, top, right, bottom = 64, 44, max(65, width - 28), max(46, height - 52)
            cr.set_font_size(15)
            cr.move_to(left, 24)
            title = "Accessible volume by probability threshold"
            if self.vocabulary_size is not None:
                title += f" (vocabulary {self.vocabulary_size})"
            cr.show_text(title)
            maximum = max(1, max(count for _tau, count, _normalized in self.series))
            plot_width = max(1, right - left)
            plot_height = max(1, bottom - top)
            cr.set_line_width(1)
            for index in range(5):
                value = maximum * index / 4
                y = bottom - plot_height * index / 4
                cr.set_source_rgba(fg_rgba[0], fg_rgba[1], fg_rgba[2], 0.16)
                cr.move_to(left, y)
                cr.line_to(right, y)
                cr.stroke()
                cr.set_source_rgba(fg_rgba[0], fg_rgba[1], fg_rgba[2], 0.75)
                cr.move_to(8, y + 4)
                cr.show_text(str(round(value)))
            points = []
            for index, (tau, count, _normalized) in enumerate(self.series):
                x = left + (plot_width * index / max(1, len(self.series) - 1))
                y = bottom - plot_height * count / maximum
                points.append((x, y))
                cr.set_source_rgba(fg_rgba[0], fg_rgba[1], fg_rgba[2], 0.8)
                cr.move_to(x - 10, bottom + 22)
                cr.show_text(f"{tau:.2f}")
                cr.move_to(x - 5, y - 9)
                cr.show_text(str(count))
            cr.set_source_rgba(0.20, 0.45, 0.75, 0.95)
            cr.set_line_width(2.5)
            for index, (x, y) in enumerate(points):
                if index == 0:
                    cr.move_to(x, y)
                else:
                    cr.line_to(x, y)
            cr.stroke()
            for x, y in points:
                cr.arc(x, y, 4, 0, 6.283185307179586)
                cr.fill()
            cr.set_source_rgba(fg_rgba[0], fg_rgba[1], fg_rgba[2], 0.75)
            cr.move_to(left, height - 12)
            cr.show_text("Probability threshold τ")
        self._surface_cache = surf
        self._surface_key = cache_key
        context.set_source_surface(surf, 0, 0)
        context.paint()
        return False
