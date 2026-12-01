import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
import threading
import time


class DataVisualizerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Data Visualizer")
        self.root.geometry("1200x700")

        self.current_data = None
        self.is_streaming = False

        # Setup status bar
        self.setup_status_bar()

        # Frame utama
        main_frame = tk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Panel kontrol kiri dengan Scrollbar
        left_wrapper = tk.Frame(main_frame, width=265, bg="lightblue")
        left_wrapper.pack(side=tk.LEFT, fill=tk.Y)
        left_wrapper.pack_propagate(False)

        ctrl_canvas = tk.Canvas(left_wrapper, bg="lightblue", highlightthickness=0)
        scrollbar = ttk.Scrollbar(
            left_wrapper, orient="vertical", command=ctrl_canvas.yview
        )
        self.control_frame = tk.Frame(ctrl_canvas, bg="lightblue", padx=10, pady=10)

        self.control_frame.bind(
            "<Configure>",
            lambda e: ctrl_canvas.configure(scrollregion=ctrl_canvas.bbox("all")),
        )
        control_window = ctrl_canvas.create_window(
            (0, 0), window=self.control_frame, anchor="nw"
        )
        ctrl_canvas.bind(
            "<Configure>",
            lambda e: ctrl_canvas.itemconfigure(control_window, width=e.width),
        )
        ctrl_canvas.configure(yscrollcommand=scrollbar.set)

        ctrl_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        def scroll_control_panel(event):
            widget = self.root.winfo_containing(event.x_root, event.y_root)
            while widget is not None:
                if widget in (left_wrapper, ctrl_canvas, self.control_frame):
                    ctrl_canvas.yview_scroll(int(-event.delta / 120), "units")
                    return "break"
                widget = widget.master
            return None

        self.root.bind_all("<MouseWheel>", scroll_control_panel, add="+")

        # Area plot kanan
        self.plot_frame = tk.Frame(main_frame, bg="white")
        self.plot_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        self.fig = Figure(figsize=(8, 6), dpi=100)
        self.ax = self.fig.add_subplot(111)

        self.canvas = FigureCanvasTkAgg(self.fig, master=self.plot_frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        self.toolbar = NavigationToolbar2Tk(self.canvas, self.plot_frame)
        self.toolbar.update()

        # Setup semua kontrol sesuai panel kiri
        self.setup_controls()
        self.setup_export_controls()
        self.setup_interactive_features()
        self.setup_theme_controls()

        self.update_plot()
    def setup_controls(self):
        tk.Label(
            self.control_frame,
            text="KONTROL PLOT",
            font=("Arial", 14, "bold"),
            bg="lightblue",
        ).pack(pady=10)

        tk.Label(self.control_frame, text="Fungsi:", bg="lightblue").pack()
        self.func_var = tk.StringVar(value="sin")
        func_combo = ttk.Combobox(
            self.control_frame,
            textvariable=self.func_var,
            values=["sin", "cos", "tan", "exp", "log"],
            state="readonly",
            width=18,
        )
        func_combo.pack(pady=5)
        func_combo.bind("<<ComboboxSelected>>", lambda e: self.update_plot())

        tk.Label(self.control_frame, text="Frekuensi:", bg="lightblue").pack()
        self.freq_var = tk.DoubleVar(value=1.0)
        tk.Scale(
            self.control_frame,
            from_=0.5,
            to=5.0,
            resolution=0.5,
            orient=tk.HORIZONTAL,
            variable=self.freq_var,
            command=lambda v: self.update_plot(),
            bg="lightblue",
            length=180,
        ).pack(pady=2)

        tk.Label(self.control_frame, text="Amplitudo:", bg="lightblue").pack()
        self.amp_var = tk.DoubleVar(value=1.0)
        tk.Scale(
            self.control_frame,
            from_=0.5,
            to=5.0,
            resolution=0.5,
            orient=tk.HORIZONTAL,
            variable=self.amp_var,
            command=lambda v: self.update_plot(),
            bg="lightblue",
            length=180,
        ).pack(pady=2)

        tk.Label(self.control_frame, text="Fase:", bg="lightblue").pack()
        self.phase_var = tk.DoubleVar(value=0.0)
        tk.Scale(
            self.control_frame,
            from_=0.0,
            to=6.28,
            resolution=0.314,
            orient=tk.HORIZONTAL,
            variable=self.phase_var,
            command=lambda v: self.update_plot(),
            bg="lightblue",
            length=180,
        ).pack(pady=2)

        tk.Label(self.control_frame, text="Line Style:", bg="lightblue").pack()
        self.line_style = tk.StringVar(value="-")
        style_combo = ttk.Combobox(
            self.control_frame,
            textvariable=self.line_style,
            values=["-", "--", "-.", ":"],
            state="readonly",
            width=18,
        )
        style_combo.pack(pady=5)
        style_combo.bind("<<ComboboxSelected>>", lambda e: self.update_plot())

        tk.Label(self.control_frame, text="Line Width:", bg="lightblue").pack()
        self.line_width = tk.DoubleVar(value=2.0)
        tk.Scale(
            self.control_frame,
            from_=1.0,
            to=5.0,
            resolution=0.5,
            orient=tk.HORIZONTAL,
            variable=self.line_width,
            command=lambda v: self.update_plot(),
            bg="lightblue",
            length=180,
        ).pack(pady=2)

        tk.Button(
            self.control_frame,
            text="Load CSV",
            command=self.load_data,
            bg="blue",
            fg="white",
            width=20,
        ).pack(pady=5)

        tk.Button(
            self.control_frame,
            text="Generate Sample Data",
            command=self.generate_sample_data,
            bg="green",
            fg="white",
            width=20,
        ).pack(pady=5)

        self.plot_type = tk.StringVar(value="line")
        plot_type_combo = ttk.Combobox(
            self.control_frame,
            textvariable=self.plot_type,
            values=["line", "bar", "scatter", "subplots"],
            state="readonly",
            width=18,
        )
        plot_type_combo.pack(pady=5)
        plot_type_combo.bind(
            "<<ComboboxSelected>>", lambda e: self.plot_data_advanced()
        )

        self.stream_btn = tk.Button(
            self.control_frame,
            text="Start Real-Time",
            command=self.toggle_stream,
            bg="orange",
            fg="white",
            width=20,
        )
        self.stream_btn.pack(pady=5)

    def setup_export_controls(self):
        export_separator = tk.Frame(self.control_frame, height=2, bg="darkblue")
        export_separator.pack(fill=tk.X, pady=20)

        export_label = tk.Label(
            self.control_frame,
            text="EXPORT & SAVE",
            font=("Arial", 14, "bold"),
            bg="lightblue",
        )
        export_label.pack(pady=10)

        save_btn = tk.Button(
            self.control_frame,
            text="Save Plot",
            font=("Arial", 11, "bold"),
            command=self.save_plot,
            bg="purple",
            fg="white",
            width=20,
        )
        save_btn.pack(pady=5)

        export_data_btn = tk.Button(
            self.control_frame,
            text="Export Data CSV",
            font=("Arial", 11),
            command=self.export_data_csv,
            bg="brown",
            fg="white",
            width=20,
        )
        export_data_btn.pack(pady=5)

        format_label = tk.Label(
            self.control_frame, text="Format:", font=("Arial", 10), bg="lightblue"
        )
        format_label.pack(pady=(10, 2))

        self.export_format = tk.StringVar(value="png")
        format_combo = ttk.Combobox(
            self.control_frame,
            textvariable=self.export_format,
            values=["png", "jpg", "pdf", "svg", "eps"],
            state="readonly",
            width=18,
        )
        format_combo.pack(pady=5)

        dpi_label = tk.Label(
            self.control_frame,
            text="Resolusi (DPI):",
            font=("Arial", 10),
            bg="lightblue",
        )
        dpi_label.pack(pady=(10, 2))

        self.dpi_setting = tk.IntVar(value=300)
        dpi_scale = tk.Scale(
            self.control_frame,
            from_=100,
            to=600,
            resolution=50,
            orient=tk.HORIZONTAL,
            variable=self.dpi_setting,
            length=180,
            bg="lightblue",
        )
        dpi_scale.pack(pady=5)

    def save_plot(self):
        format_ext = self.export_format.get()
        dpi = self.dpi_setting.get()

        file_path = filedialog.asksaveasfilename(
            title="Simpan Plot",
            defaultextension=f".{format_ext}",
            filetypes=[
                (f"{format_ext.upper()} files", f"*.{format_ext}"),
                ("All files", "*.*"),
            ],
        )

        if file_path:
            try:
                self.fig.savefig(
                    file_path,
                    dpi=dpi,
                    bbox_inches="tight",
                    facecolor="white",
                    edgecolor="none",
                )
                messagebox.showinfo(
                    "Berhasil",
                    f"Plot berhasil disimpan ke:\n{file_path}\nResolusi: {dpi} DPI",
                )
            except Exception as e:
                messagebox.showerror("Error", f"Gagal menyimpan plot:\n{str(e)}")

    def export_data_csv(self):
        if self.current_data is None:
            messagebox.showwarning("Peringatan", "Tidak ada data untuk diekspor!")
            return

        file_path = filedialog.asksaveasfilename(
            title="Export Data ke CSV",
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
        )

        if file_path:
            try:
                self.current_data.to_csv(file_path, index=False)
                messagebox.showinfo(
                    "Berhasil", f"Data berhasil diekspor ke:\n{file_path}"
                )
            except Exception as e:
                messagebox.showerror("Error", f"Gagal mengekspor data:\n{str(e)}")

    def setup_interactive_features(self):
        self.annotations = []
        self.interactive_mode = tk.BooleanVar(value=False)

        interactive_check = tk.Checkbutton(
            self.control_frame,
            text="Mode Interaktif (Click to Annotate)",
            variable=self.interactive_mode,
            command=self.toggle_interactive,
            font=("Arial", 10),
            bg="lightblue",
            wraplength=200,
        )
        interactive_check.pack(pady=10)

        clear_btn = tk.Button(
            self.control_frame,
            text="Clear Annotations",
            font=("Arial", 10),
            command=self.clear_annotations,
            bg="gray",
            fg="white",
            width=20,
        )
        clear_btn.pack(pady=5)

    def toggle_interactive(self):
        if self.interactive_mode.get():
            self.click_cid = self.canvas.mpl_connect(
                "button_press_event", self.on_plot_click
            )
        else:
            if hasattr(self, "click_cid"):
                self.canvas.mpl_disconnect(self.click_cid)

    def on_plot_click(self, event):
        if not self.interactive_mode.get() or event.inaxes != self.ax:
            return

        x, y = event.xdata, event.ydata
        if x is None or y is None:
            return

        annotation_text = f"({x:.2f}, {y:.2f})"
        annotation = self.ax.annotate(
            annotation_text,
            xy=(x, y),
            xytext=(10, 10),
            textcoords="offset points",
            bbox=dict(boxstyle="round,pad=0.3", facecolor="yellow", alpha=0.7),
            arrowprops=dict(arrowstyle="->", connectionstyle="arc3,rad=0"),
        )

        self.annotations.append(annotation)
        self.canvas.draw()

    def clear_annotations(self):
        if hasattr(self, "ax") and hasattr(self.ax, "texts"):
            for ann in list(self.ax.texts):
                try:
                    ann.remove()
                except NotImplementedError:
                    ann.set_visible(False)
                except ValueError:
                    pass

        for annotation in self.annotations:
            try:
                annotation.remove()
            except NotImplementedError:
                annotation.set_visible(False)
            except ValueError:
                pass

        self.annotations = []
        if hasattr(self, "canvas"):
            self.canvas.draw()

    def setup_theme_controls(self):
        theme_label = tk.Label(
            self.control_frame,
            text="TEMA & STYLE",
            font=("Arial", 14, "bold"),
            bg="lightblue",
        )
        theme_label.pack(pady=(20, 10))

        style_label = tk.Label(
            self.control_frame, text="Plot Style:", font=("Arial", 10), bg="lightblue"
        )
        style_label.pack(pady=(5, 2))

        self.plot_style = tk.StringVar(value="default")
        style_combo = ttk.Combobox(
            self.control_frame,
            textvariable=self.plot_style,
            values=["default", "ggplot", "seaborn", "classic", "dark_background"],
            state="readonly",
            width=18,
        )
        style_combo.pack(pady=5)
        style_combo.bind("<<ComboboxSelected>>", self.on_style_change)

        color_scheme_label = tk.Label(
            self.control_frame, text="Color Scheme:", font=("Arial", 10), bg="lightblue"
        )
        color_scheme_label.pack(pady=(10, 2))

        self.color_scheme = tk.StringVar(value="default")
        color_combo = ttk.Combobox(
            self.control_frame,
            textvariable=self.color_scheme,
            values=["default", "viridis", "plasma", "inferno", "cool", "warm"],
            state="readonly",
            width=18,
        )
        color_combo.pack(pady=5)
        color_combo.bind("<<ComboboxSelected>>", self.on_color_scheme_change)

        self.show_grid = tk.BooleanVar(value=True)
        grid_check = tk.Checkbutton(
            self.control_frame,
            text="Show Grid",
            variable=self.show_grid,
            command=self.update_grid,
            font=("Arial", 10),
            bg="lightblue",
        )
        grid_check.pack(pady=5)

    def on_style_change(self, event=None):
        style = self.plot_style.get()
        try:
            plt.style.use(style)
            if hasattr(self, "current_data") and self.current_data is not None:
                self.plot_data_advanced()
            else:
                self.update_plot()
        except Exception:
            messagebox.showerror("Error", f"Style '{style}' tidak tersedia")
            self.plot_style.set("default")
            plt.style.use("default")

    def on_color_scheme_change(self, event=None):
        if hasattr(self, "current_data") and self.current_data is not None:
            self.plot_data_advanced()
        else:
            self.update_plot()

    def update_grid(self):
            if hasattr(self, "ax"):
                if self.show_grid.get():
                    self.ax.grid(True, alpha=0.3)
                else:
                    self.ax.grid(False)
                self.canvas.draw()
                
    def get_colors(self, n_colors):
        scheme = self.color_scheme.get()
        if scheme == "default":
            base = ["blue", "red", "green", "orange", "purple", "brown"]
            return [base[i % len(base)] for i in range(n_colors)]
        try:
            cmap = plt.colormaps.get_cmap(scheme)
            return [cmap(i / max(1, n_colors - 1)) for i in range(n_colors)]
        except Exception:
            base = ["blue", "red", "green", "orange", "purple", "brown"]
            return [base[i % len(base)] for i in range(n_colors)]

    def setup_status_bar(self):
        self.status_bar = tk.Frame(self.root, bg="gray", height=30)
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)
        self.status_bar.pack_propagate(False)

        self.status_label = tk.Label(
            self.status_bar, text="Ready", bg="gray", fg="white", font=("Arial", 10)
        )
        self.status_label.pack(side=tk.LEFT, padx=10, pady=5)

        self.perf_label = tk.Label(
            self.status_bar, text="", bg="gray", fg="white", font=("Arial", 10)
        )
        self.perf_label.pack(side=tk.RIGHT, padx=10, pady=5)

    def update_status(self, message):
        self.status_label.config(text=message)
        self.root.update_idletasks()

    def update_performance_info(self, start_time):
        end_time = time.time()
        duration = (end_time - start_time) * 1000
        self.perf_label.config(text=f"Render time: {duration:.1f}ms")

    def update_plot(self):
        start_time = time.time()
        self.update_status("Plotting function...")

        self.current_data = None
        self.fig.clear()
        self.ax = self.fig.add_subplot(111)

        x = np.linspace(0, 10, 500)
        func = self.func_var.get()
        freq = self.freq_var.get()
        amp = self.amp_var.get()
        phase = self.phase_var.get()


        if func == "sin":
            y = amp * np.sin(freq * x + phase)
        elif func == "cos":
            y = amp * np.cos(freq * x + phase)
        elif func == "tan":
            y = np.clip(amp * np.tan(freq * x + phase), -10, 10)
        elif func == "exp":
            y = amp * np.exp(0.3 * freq * x)
        else:
            y = amp * np.log(freq * x + 1)

        colors = self.get_colors(1)
        self.ax.plot(
            x,
            y,
            color=colors[0],
            linestyle=self.line_style.get(),
            linewidth=self.line_width.get(),
            label=f"{func}(x)",
        )
        self.ax.set_title(f"Fungsi {func.upper()}")
        self.ax.set_xlabel("X")
        self.ax.set_ylabel("Y")
        self.ax.legend()
        if self.show_grid.get():
            self.ax.grid(True, alpha=0.3)
        else:
            self.ax.grid(False)

        self.canvas.draw()
        self.update_performance_info(start_time)
        self.update_status("Plot ready")

    def load_data(self):
        self.update_status("Loading data...")
        file_path = filedialog.askopenfilename(
            title="Pilih File CSV",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
        )
        if not file_path:
            self.update_status("Ready")
            return

        try:
            self.current_data = pd.read_csv(file_path)
            rows = len(self.current_data)
            self.plot_data_advanced()
            self.update_status(f"Data loaded: {rows} rows")
        except Exception as e:
            messagebox.showerror("Error", f"Gagal memuat data:\n{str(e)}")
            self.update_status("Ready")

    def generate_sample_data(self):
        months = [
            "Jan", "Feb", "Mar", "Apr", "Mei", "Jun",
            "Jul", "Agu", "Sep", "Okt", "Nov", "Des",
        ]
        self.current_data = pd.DataFrame(
            {
                "Bulan": months,
                "Penjualan": np.random.randint(100, 500, size=12),
                "Biaya": np.random.randint(50, 250, size=12),
                "Suhu": np.random.uniform(25.0, 34.0, size=12).round(1),
            }
        )
        self.plot_data_advanced()

    def plot_data_advanced(self):
        if self.current_data is None:
            messagebox.showwarning("Peringatan", "Muat atau generate data terlebih dahulu!")
            return

        start_time = time.time()
        self.update_status("Plotting data...")

        numeric_columns = self.current_data.select_dtypes(
            include=[np.number]
        ).columns.tolist()
        if not numeric_columns:
            messagebox.showwarning("Peringatan", "Tidak ada kolom numerik!")
            self.update_status("Ready")
            return

        colors = self.get_colors(len(numeric_columns))
        ptype = self.plot_type.get()
        self.fig.clear()

        x_col = self.current_data.columns[0]
        x_vals = (
            self.current_data[x_col].astype(str)
            if x_col not in numeric_columns
            else self.current_data.index
        )

        if ptype == "subplots":
            n = len(numeric_columns)
            for i, col in enumerate(numeric_columns):
                ax_sub = self.fig.add_subplot(n, 1, i + 1)
                ax_sub.plot(
                    x_vals,
                    self.current_data[col],
                    marker="o",
                    color=colors[i],
                    label=col,
                )
                ax_sub.set_ylabel(col)
                ax_sub.legend()
                if self.show_grid.get():
                    ax_sub.grid(True, alpha=0.3)
                else:
                    ax_sub.grid(False)
            self.ax = self.fig.axes[-1]
        else:
            self.ax = self.fig.add_subplot(111)
            for i, col in enumerate(numeric_columns):
                if ptype == "line":
                    self.ax.plot(
                        x_vals,
                        self.current_data[col],
                        marker="o",
                        color=colors[i],
                        label=col,
                    )
                elif ptype == "bar":
                    width = 0.8 / len(numeric_columns)
                    x_pos = np.arange(len(x_vals))
                    offset = (i - len(numeric_columns) / 2) * width + width / 2
                    self.ax.bar(
                        x_pos + offset,
                        self.current_data[col],
                        width=width,
                        color=colors[i],
                        label=col,
                    )
                    self.ax.set_xticks(x_pos)
                    self.ax.set_xticklabels(x_vals)
                elif ptype == "scatter":
                    self.ax.scatter(
                        x_vals, self.current_data[col], color=colors[i], label=col
                    )

            self.ax.set_title("Visualisasi Data")
            self.ax.legend()
            if self.show_grid.get():
                self.ax.grid(True, alpha=0.3)
            else:
                self.ax.grid(False)
        self.fig.tight_layout()
        self.canvas.draw()

        self.update_performance_info(start_time)
        self.update_status("Plot ready")

    def toggle_stream(self):
        if not self.is_streaming:
            self.is_streaming = True
            self.stream_btn.config(text="Stop Real-Time", bg="red")
            threading.Thread(target=self.stream_loop, daemon=True).start()
        else:
            self.is_streaming = False
            self.stream_btn.config(text="Start Real-Time", bg="orange")

    def stream_loop(self):
        t_data, s1, s2 = [], [], []
        t = 0
        while self.is_streaming:
            t_data.append(t)
            s1.append(25 + np.random.randn() * 2)
            s2.append(60 + np.random.randn() * 5)
            if len(t_data) > 30:
                t_data.pop(0)
                s1.pop(0)
                s2.pop(0)
            self.root.after(0, self.draw_stream, list(t_data), list(s1), list(s2))
            t += 1
            time.sleep(0.5)

    def draw_stream(self, t_data, s1, s2):
        if not self.is_streaming:
            return
        colors = self.get_colors(2)
        self.fig.clear()
        self.ax = self.fig.add_subplot(111)
        self.ax.plot(t_data, s1, color=colors[0], label="Sensor 1")
        self.ax.plot(t_data, s2, color=colors[1], label="Sensor 2")
        self.ax.set_title("Real-Time Data")
        self.ax.legend()
        if self.show_grid.get():
            self.ax.grid(True, alpha=0.3)
        else:
            self.ax.grid(False)
        self.canvas.draw()


if __name__ == "__main__":
    root = tk.Tk()
    app = DataVisualizerApp(root)
    root.mainloop()