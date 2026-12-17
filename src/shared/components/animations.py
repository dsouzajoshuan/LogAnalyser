import tkinter as tk


def animate_count(label: tk.Label, target: int, suffix: str = "", duration_ms: int = 420, steps: int = 18) -> None:
    """Smoothly ease a numeric label from 0 up to target."""
    if target <= 0:
        label.configure(text=f"0{suffix}")
        return
    delay = max(12, duration_ms // steps)

    def _step(idx: int) -> None:
        if not label.winfo_exists():
            return
        progress = idx / steps
        eased = 1 - (1 - progress) ** 3  # cubic ease-out
        val = int(round(target * eased))
        label.configure(text=f"{val}{suffix}")
        if idx < steps:
            label.after(delay, lambda: _step(idx + 1))

    _step(1)


def animate_pulse(widget: tk.Widget, color_a: str, color_b: str, interval_ms: int = 480) -> None:
    """Toggle background color on a running status badge while it exists."""
    state = [False]

    def _tick() -> None:
        if not widget.winfo_exists():
            return
        state[0] = not state[0]
        try:
            widget.configure(bg=color_a if state[0] else color_b)
        except Exception:
            return
        widget.after(interval_ms, _tick)

    _tick()
