"""
Tkinter GUI for the weather app.
"""
import threading
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime

try:
    from weather import geocode, fetch_weather, describe_weather
except Exception as e:
    # If import fails, let the main app show the error when running
    raise


class WeatherApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Weather — Python GUI")
        self.geometry("760x520")
        self.resizable(True, True)
        self.style = ttk.Style(self)
        try:
            self.style.theme_use("clam")
        except Exception:
            pass

        self._build_ui()

    def _build_ui(self):
        frm = ttk.Frame(self, padding=12)
        frm.pack(fill=tk.BOTH, expand=True)

        top = ttk.Frame(frm)
        top.pack(fill=tk.X, pady=(0, 8))

        ttk.Label(top, text="City:").pack(side=tk.LEFT)
        self.city_var = tk.StringVar(value="New York")
        self.entry = ttk.Entry(top, textvariable=self.city_var, width=30)
        self.entry.pack(side=tk.LEFT, padx=(6, 6))
        self.search_btn = ttk.Button(top, text="Search", command=self.on_search)
        self.search_btn.pack(side=tk.LEFT)
        self.refresh_btn = ttk.Button(top, text="Refresh", command=self.on_refresh)
        self.refresh_btn.pack(side=tk.LEFT, padx=(6, 0))

        self.status_var = tk.StringVar(value="Enter a city and click Search")
        ttk.Label(frm, textvariable=self.status_var, foreground="#555").pack(anchor=tk.W)

        # Current weather card
        self.current_card = ttk.Labelframe(frm, text="Current")
        self.current_card.pack(fill=tk.X, pady=(10, 6))
        self.temp_var = tk.StringVar(value="—°C")
        self.cond_var = tk.StringVar(value="—")
        self.location_var = tk.StringVar(value="—")
        self.updated_var = tk.StringVar(value="")

        top_row = ttk.Frame(self.current_card)
        top_row.pack(fill=tk.X, padx=8, pady=8)
        ttk.Label(top_row, textvariable=self.location_var, font=(None, 14, "bold")).pack(side=tk.LEFT)
        ttk.Label(top_row, textvariable=self.updated_var, foreground="#666").pack(side=tk.RIGHT)

        mid_row = ttk.Frame(self.current_card)
        mid_row.pack(fill=tk.X, padx=8, pady=(0,8))
        ttk.Label(mid_row, textvariable=self.temp_var, font=(None, 40)).pack(side=tk.LEFT)
        ttk.Label(mid_row, textvariable=self.cond_var, font=(None, 14)).pack(side=tk.LEFT, padx=12)

        # Forecast
        self.forecast_frame = ttk.Labelframe(frm, text="7-day Forecast")
        self.forecast_frame.pack(fill=tk.BOTH, expand=True)
        self.forecast_canvas = tk.Canvas(self.forecast_frame, height=180)
        self.forecast_scroll = ttk.Scrollbar(self.forecast_frame, orient=tk.HORIZONTAL, command=self.forecast_canvas.xview)
        self.forecast_canvas.configure(xscrollcommand=self.forecast_scroll.set)
        self.forecast_canvas.pack(fill=tk.BOTH, expand=True, side=tk.TOP)
        self.forecast_scroll.pack(fill=tk.X, side=tk.BOTTOM)

        self.forecast_inner = ttk.Frame(self.forecast_canvas)
        self.forecast_canvas.create_window((0, 0), window=self.forecast_inner, anchor="nw")
        self.forecast_inner.bind("<Configure>", lambda e: self.forecast_canvas.configure(scrollregion=self.forecast_canvas.bbox("all")))

        # Kick off initial fetch
        self.after(100, self.on_search)

    def set_status(self, text: str):
        self.status_var.set(text)

    def on_search(self):
        city = self.city_var.get().strip()
        if not city:
            messagebox.showinfo("Input needed", "Please enter a city name.")
            return
        self._run_fetch(city)

    def on_refresh(self):
        self._run_fetch(self.city_var.get().strip())

    def _run_fetch(self, city: str):
        self.search_btn.config(state=tk.DISABLED)
        self.refresh_btn.config(state=tk.DISABLED)
        self.set_status(f"Looking up {city}...")

        def worker():
            try:
                lat, lon, display = geocode(city)
                self.set_status(f"Fetching weather for {display} ({lat:.3f}, {lon:.3f})...")
                data = fetch_weather(lat, lon)
                # schedule UI update on main thread
                self.after(0, lambda: self._update_ui(display, data))
            except Exception as e:
                self.after(0, lambda: self._handle_error(e))
            finally:
                self.after(0, lambda: [self.search_btn.config(state=tk.NORMAL), self.refresh_btn.config(state=tk.NORMAL)])

        threading.Thread(target=worker, daemon=True).start()

    def _handle_error(self, err: Exception):
        messagebox.showerror("Error", f"{err}")
        self.set_status("Error fetching data")

    def _update_ui(self, display: str, data: dict):
        current = data.get("current", {})
        daily = data.get("daily", [])
        tz = data.get("timezone", "UTC")

        # Current
        temp = current.get("temperature")
        wind = current.get("windspeed")
        wcode = current.get("weathercode")
        if temp is not None:
            self.temp_var.set(f"{temp:.1f}°C")
        else:
            self.temp_var.set("—°C")
        self.cond_var.set(f"{describe_weather(wcode) if wcode is not None else '—'} • Wind {wind if wind is not None else '—'} km/h")
        self.location_var.set(display)
        self.updated_var.set(datetime.now().strftime("%Y-%m-%d %H:%M"))
        self.set_status("Updated")

        # Forecast cards
        for child in self.forecast_inner.winfo_children():
            child.destroy()

        for i, day in enumerate(daily[:14]):
            card = ttk.Frame(self.forecast_inner, relief=tk.RIDGE, borderwidth=1, padding=8)
            card.grid(row=0, column=i, padx=6, pady=6, sticky=tk.N)
            date = day.get("date")
            try:
                dt = datetime.fromisoformat(date).strftime("%a %d %b")
            except Exception:
                dt = date
            ttk.Label(card, text=dt, font=(None, 10, "bold")).pack()
            wcode = day.get("weathercode")
            ttk.Label(card, text=describe_weather(wcode), wraplength=140, justify=tk.CENTER).pack(pady=(6,0))
            ttk.Label(card, text=f"Max: {day.get('temp_max', '—')}°C").pack()
            ttk.Label(card, text=f"Min: {day.get('temp_min', '—')}°C").pack()
            ttk.Label(card, text=f"Sunrise: {day.get('sunrise','—')}").pack(pady=(6,0))

        # Force canvas sizing
        self.forecast_inner.update_idletasks()
        width = sum(child.winfo_reqwidth() + 12 for child in self.forecast_inner.winfo_children())
        self.forecast_canvas.configure(scrollregion=(0,0,width,200))
        self.forecast_canvas.xview_moveto(0)


if __name__ == "__main__":
    app = WeatherApp()
    app.mainloop()
