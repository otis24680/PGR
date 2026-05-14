import colorsys
import math
import unicodedata
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageOps, ImageTk

try:
    import sv_ttk
except ImportError:
    sv_ttk = None


MAX_PREVIEW_SIZE = (440, 360)
SUPPORTED_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp"}
COLOR_TEST_FOLDER_NAME = "obrazky barvocitu"
DEFAULT_THEME = "dark"

THEMES = {
    "light": {
        "app_bg": "#f5f7fb",
        "panel_bg": "#ffffff",
        "canvas_bg": "#fbfcfe",
        "canvas_border": "#d0d5dd",
        "text": "#111827",
        "muted": "#667085",
        "matrix_bg": "#f8fafc",
        "list_bg": "#f8fafc",
        "grid": "#e5e7eb",
        "axis": "#98a2b3",
        "histogram": "#2563eb",
        "accent": "#2563eb",
        "empty": "#8a94a6",
    },
    "dark": {
        "app_bg": "#202124",
        "panel_bg": "#2b2d31",
        "canvas_bg": "#24262b",
        "canvas_border": "#3f444d",
        "text": "#f2f4f7",
        "muted": "#aeb6c2",
        "matrix_bg": "#23252a",
        "list_bg": "#24262b",
        "grid": "#343840",
        "axis": "#687080",
        "histogram": "#60a5fa",
        "accent": "#60a5fa",
        "empty": "#98a2b3",
    },
}


def normalized_text(text):
    text = unicodedata.normalize("NFKD", text)
    return "".join(char for char in text if not unicodedata.combining(char)).casefold()


def find_color_test_folder():
    project_dir = Path(__file__).resolve().parent
    expected_name = normalized_text(COLOR_TEST_FOLDER_NAME)

    for child in project_dir.iterdir():
        if child.is_dir() and normalized_text(child.name) == expected_name:
            return child

    fallback = project_dir / COLOR_TEST_FOLDER_NAME
    fallback.mkdir(exist_ok=True)
    return fallback


def list_image_files(folder):
    return sorted(
        [
            path
            for path in folder.iterdir()
            if path.is_file() and path.suffix.casefold() in SUPPORTED_IMAGE_EXTENSIONS
        ],
        key=lambda path: normalized_text(path.name),
    )


def hex_to_rgb(color):
    color = color.lstrip("#")
    return tuple(int(color[index : index + 2], 16) for index in (0, 2, 4))


def clamp(value):
    return max(0, min(255, int(round(value))))


def image_to_grayscale(image):
    source = image.convert("RGB")
    result = Image.new("RGB", source.size)
    src = source.load()
    dst = result.load()

    for y in range(source.height):
        for x in range(source.width):
            r, g, b = src[x, y]
            gray = clamp(0.299 * r + 0.587 * g + 0.114 * b)
            dst[x, y] = (gray, gray, gray)

    return result


def adjust_brightness(image, delta):
    source = image.convert("RGB")
    result = Image.new("RGB", source.size)
    src = source.load()
    dst = result.load()

    for y in range(source.height):
        for x in range(source.width):
            r, g, b = src[x, y]
            dst[x, y] = (clamp(r + delta), clamp(g + delta), clamp(b + delta))

    return result


def reduce_colors(image, levels=4):
    source = image.convert("RGB")
    result = Image.new("RGB", source.size)
    src = source.load()
    dst = result.load()
    step = 255 / (levels - 1)

    for y in range(source.height):
        for x in range(source.width):
            r, g, b = src[x, y]
            nr = clamp(round(r / step) * step)
            ng = clamp(round(g / step) * step)
            nb = clamp(round(b / step) * step)
            dst[x, y] = (nr, ng, nb)

    return result


def increase_saturation(image, factor=1.8):
    source = image.convert("RGB")
    result = Image.new("RGB", source.size)
    src = source.load()
    dst = result.load()

    for y in range(source.height):
        for x in range(source.width):
            r, g, b = src[x, y]
            h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
            s = min(1.0, s * factor)
            nr, ng, nb = colorsys.hsv_to_rgb(h, s, v)
            dst[x, y] = (clamp(nr * 255), clamp(ng * 255), clamp(nb * 255))

    return result


def increase_contrast(image, factor=1.45):
    source = image.convert("RGB")
    result = Image.new("RGB", source.size)
    src = source.load()
    dst = result.load()

    for y in range(source.height):
        for x in range(source.width):
            r, g, b = src[x, y]
            dst[x, y] = (
                clamp((r - 128) * factor + 128),
                clamp((g - 128) * factor + 128),
                clamp((b - 128) * factor + 128),
            )

    return result


def show_color_difference(image, mode):
    source = image.convert("RGB")
    result = Image.new("RGB", source.size)
    src = source.load()
    dst = result.load()

    for y in range(source.height):
        for x in range(source.width):
            r, g, b = src[x, y]

            if mode == "red_green":
                value = 128 + (r - g) * 1.4
            elif mode == "blue_yellow":
                yellow = (r + g) / 2
                value = 128 + (b - yellow) * 1.4
            else:
                value = (max(r, g, b) - min(r, g, b)) * 2.2

            gray = clamp(value)
            dst[x, y] = (gray, gray, gray)

    return result


def apply_convolution(image, kernel, divisor=1, offset=0):
    source = image.convert("RGB")
    result = Image.new("RGB", source.size)
    src = source.load()
    dst = result.load()
    width, height = source.size

    for y in range(height):
        for x in range(width):
            total_r = 0
            total_g = 0
            total_b = 0

            for ky in range(3):
                for kx in range(3):
                    px = min(width - 1, max(0, x + kx - 1))
                    py = min(height - 1, max(0, y + ky - 1))
                    weight = kernel[ky][kx]
                    r, g, b = src[px, py]
                    total_r += r * weight
                    total_g += g * weight
                    total_b += b * weight

            dst[x, y] = (
                clamp(total_r / divisor + offset),
                clamp(total_g / divisor + offset),
                clamp(total_b / divisor + offset),
            )

    return result


def apply_sobel(image):
    gray = image_to_grayscale(image)
    result = Image.new("RGB", gray.size)
    src = gray.load()
    dst = result.load()
    width, height = gray.size

    gx_kernel = [
        [-1, 0, 1],
        [-2, 0, 2],
        [-1, 0, 1],
    ]
    gy_kernel = [
        [-1, -2, -1],
        [0, 0, 0],
        [1, 2, 1],
    ]

    for y in range(height):
        for x in range(width):
            gx = 0
            gy = 0

            for ky in range(3):
                for kx in range(3):
                    px = min(width - 1, max(0, x + kx - 1))
                    py = min(height - 1, max(0, y + ky - 1))
                    intensity = src[px, py][0]
                    gx += intensity * gx_kernel[ky][kx]
                    gy += intensity * gy_kernel[ky][kx]

            edge = clamp(math.sqrt(gx * gx + gy * gy))
            dst[x, y] = (edge, edge, edge)

    return result


def calculate_histogram(image):
    gray = image_to_grayscale(image)
    pixels = gray.load()
    histogram = [0] * 256

    for y in range(gray.height):
        for x in range(gray.width):
            histogram[pixels[x, y][0]] += 1

    return histogram


def resize_for_preview(image):
    preview = image.copy()
    preview.thumbnail(MAX_PREVIEW_SIZE, Image.Resampling.LANCZOS)
    return preview


def multiply_matrices(a, b):
    result = []
    for row in range(3):
        result_row = []
        for col in range(3):
            result_row.append(
                a[row][0] * b[0][col]
                + a[row][1] * b[1][col]
                + a[row][2] * b[2][col]
            )
        result.append(result_row)
    return result


def transform_point(matrix, point):
    x, y = point
    return (
        matrix[0][0] * x + matrix[0][1] * y + matrix[0][2],
        matrix[1][0] * x + matrix[1][1] * y + matrix[1][2],
    )


def build_transform_matrix(move_x, move_y, angle_degrees, scale):
    angle = math.radians(angle_degrees)
    cos_a = math.cos(angle)
    sin_a = math.sin(angle)

    scale_matrix = [
        [scale, 0, 0],
        [0, scale, 0],
        [0, 0, 1],
    ]
    rotation_matrix = [
        [cos_a, -sin_a, 0],
        [sin_a, cos_a, 0],
        [0, 0, 1],
    ]
    translation_matrix = [
        [1, 0, move_x],
        [0, 1, move_y],
        [0, 0, 1],
    ]

    return multiply_matrices(
        translation_matrix,
        multiply_matrices(rotation_matrix, scale_matrix),
    )


class GraphicsMiniLab(tk.Tk):
    def __init__(self):
        super().__init__()

        self.title("Graficky Mini-Lab")
        self.geometry("1280x820")
        self.minsize(1080, 700)
        self.theme_mode = tk.StringVar(value=DEFAULT_THEME)
        self.configure(background=self._color("app_bg"))

        self.original_image = None
        self.edited_image = None
        self.original_preview = None
        self.edited_preview = None
        self.color_test_folder = find_color_test_folder()
        self.transform_image_files = []
        self.transform_source_image = None
        self.transform_source_path = None
        self.transform_preview = None

        self.move_x = tk.DoubleVar(value=0)
        self.move_y = tk.DoubleVar(value=0)
        self.rotation = tk.DoubleVar(value=0)
        self.scale = tk.DoubleVar(value=1.0)
        self.transform_filter = tk.StringVar(value="Original")
        self.transform_status = tk.StringVar(value="")

        self._setup_style()
        self._build_ui()
        self._draw_empty_histogram()
        self._redraw_transform_demo()

    def _color(self, name):
        return THEMES[self.theme_mode.get()][name]

    def _setup_style(self):
        self._apply_theme_styles()

    def _apply_theme_styles(self):
        style = ttk.Style(self)
        if sv_ttk is not None:
            sv_ttk.set_theme(self.theme_mode.get())
        else:
            style.theme_use("clam")

        colors = THEMES[self.theme_mode.get()]
        self.configure(background=colors["app_bg"])
        style.configure(".", font=("Segoe UI", 10))
        style.configure("App.TFrame", background=colors["app_bg"])
        style.configure("Panel.TFrame", background=colors["panel_bg"])
        style.configure("TButton", padding=(12, 8))
        style.configure("Accent.TButton", padding=(12, 8))
        style.configure(
            "TLabel",
            padding=4,
            background=colors["panel_bg"],
            foreground=colors["text"],
        )
        style.configure(
            "Title.TLabel",
            font=("Segoe UI", 18, "bold"),
            background=colors["app_bg"],
            foreground=colors["text"],
        )
        style.configure(
            "Subtitle.TLabel",
            foreground=colors["muted"],
            background=colors["app_bg"],
        )
        style.configure(
            "Header.TLabel",
            font=("Segoe UI", 11, "bold"),
            background=colors["panel_bg"],
            foreground=colors["text"],
        )
        style.configure(
            "Info.TLabel",
            foreground=colors["muted"],
            background=colors["panel_bg"],
        )
        style.configure(
            "Matrix.TLabel",
            background=colors["matrix_bg"],
            foreground=colors["text"],
        )
        style.configure("TNotebook", background=colors["app_bg"], borderwidth=0)
        style.configure("TNotebook.Tab", padding=(18, 9), font=("Segoe UI", 10, "bold"))

    def _toggle_theme(self):
        next_theme = "light" if self.theme_mode.get() == "dark" else "dark"
        self.theme_mode.set(next_theme)
        self._apply_theme_styles()
        self._refresh_theme_widgets()

    def _refresh_theme_widgets(self):
        colors = THEMES[self.theme_mode.get()]

        for canvas_name in (
            "original_canvas",
            "edited_canvas",
            "histogram_canvas",
            "transform_canvas",
        ):
            if hasattr(self, canvas_name):
                canvas = getattr(self, canvas_name)
                canvas.configure(
                    background=colors["canvas_bg"],
                    highlightbackground=colors["canvas_border"],
                )

        if hasattr(self, "transform_listbox"):
            self.transform_listbox.configure(
                background=colors["list_bg"],
                foreground=colors["text"],
                selectbackground=colors["accent"],
                selectforeground="#101114" if self.theme_mode.get() == "dark" else "#ffffff",
                highlightbackground=colors["canvas_border"],
            )

        if hasattr(self, "theme_button"):
            self.theme_button.configure(
                text="Light mode" if self.theme_mode.get() == "dark" else "Dark mode"
            )

        if self.edited_image is not None:
            self._refresh_image_views()
        elif hasattr(self, "histogram_canvas"):
            self._draw_empty_histogram()

        self._redraw_transform_demo()

    def _build_ui(self):
        shell = ttk.Frame(self, style="App.TFrame", padding=18)
        shell.pack(fill=tk.BOTH, expand=True)

        header = ttk.Frame(shell, style="App.TFrame")
        header.pack(fill=tk.X, pady=(0, 14))
        header.columnconfigure(0, weight=1)

        title_block = ttk.Frame(header, style="App.TFrame")
        title_block.grid(row=0, column=0, sticky="w")

        ttk.Label(
            title_block,
            text="Graficky Mini-Lab",
            style="Title.TLabel",
        ).pack(anchor="w")
        ttk.Label(
            title_block,
            text="Upravy obrazu, barvocitove filtry a 2D transformace v jednom modernim demu.",
            style="Subtitle.TLabel",
        ).pack(anchor="w", pady=(2, 0))

        self.theme_button = ttk.Button(
            header,
            text="Light mode" if self.theme_mode.get() == "dark" else "Dark mode",
            command=self._toggle_theme,
        )
        self.theme_button.grid(row=0, column=1, sticky="e")

        tabs = ttk.Notebook(shell)
        tabs.pack(fill=tk.BOTH, expand=True)

        image_tab = ttk.Frame(tabs)
        transform_tab = ttk.Frame(tabs)
        tabs.add(image_tab, text="Upravy obrazku")
        tabs.add(transform_tab, text="2D transformace")

        self._build_image_tab(image_tab)
        self._build_transform_tab(transform_tab)

    def _build_image_tab(self, parent):
        parent.configure(style="App.TFrame")
        parent.columnconfigure(1, weight=1)
        parent.rowconfigure(0, weight=1)

        controls = ttk.Frame(parent, style="Panel.TFrame", padding=16)
        controls.grid(row=0, column=0, sticky="ns", padx=(0, 12), pady=12)

        buttons = [
            ("Nacist obrazek", self.load_image),
            ("Ulozit obrazek", self.save_image),
            ("Reset", self.reset_image),
            ("Odstiny sedi", self.apply_grayscale),
            ("Jas +", lambda: self.apply_brightness(30)),
            ("Jas -", lambda: self.apply_brightness(-30)),
            ("Mene barev", self.apply_reduce_colors),
            ("Vice barev", self.apply_more_colors),
            ("Vetsi kontrast", self.apply_more_contrast),
            ("Auto kontrast", self.apply_auto_contrast),
            ("Cervena vs zelena", self.apply_red_green_difference),
            ("Modra vs zluta", self.apply_blue_yellow_difference),
            ("Barevne rozdily", self.apply_color_difference),
            ("Rozmazani", self.apply_blur),
            ("Ostreni", self.apply_sharpen),
            ("Hrany - Sobel", self.apply_edges),
        ]

        for index, (text, command) in enumerate(buttons):
            style_name = "Accent.TButton" if index == 0 else "TButton"
            ttk.Button(
                controls,
                text=text,
                command=command,
                width=20,
                style=style_name,
            ).pack(fill=tk.X, pady=4)

        ttk.Label(
            controls,
            text=(
                "Tip k prezentaci:\n"
                "Kazde tlacitko ukazuje\n"
                "jednoduchou operaci\n"
                "nad pixely obrazku.\n\n"
                "U colorblind testu zkus:\n"
                "Vice barev, Vetsi kontrast,\n"
                "Cervena vs zelena."
            ),
            style="Info.TLabel",
            justify=tk.LEFT,
        ).pack(pady=(20, 0), anchor="w")

        work_area = ttk.Frame(parent, style="Panel.TFrame", padding=16)
        work_area.grid(row=0, column=1, sticky="nsew", pady=12)
        work_area.columnconfigure(0, weight=1)
        work_area.columnconfigure(1, weight=1)
        work_area.rowconfigure(1, weight=1)

        ttk.Label(work_area, text="Puvodni obrazek", style="Header.TLabel").grid(
            row=0, column=0
        )
        ttk.Label(work_area, text="Upraveny obrazek", style="Header.TLabel").grid(
            row=0, column=1
        )

        self.original_canvas = tk.Canvas(
            work_area,
            width=440,
            height=360,
            background=self._color("canvas_bg"),
            highlightthickness=1,
            highlightbackground=self._color("canvas_border"),
        )
        self.original_canvas.grid(row=1, column=0, padx=(0, 8), pady=8, sticky="nsew")

        self.edited_canvas = tk.Canvas(
            work_area,
            width=440,
            height=360,
            background=self._color("canvas_bg"),
            highlightthickness=1,
            highlightbackground=self._color("canvas_border"),
        )
        self.edited_canvas.grid(row=1, column=1, padx=(8, 0), pady=8, sticky="nsew")

        ttk.Label(work_area, text="Histogram jasu", style="Header.TLabel").grid(
            row=2, column=0, columnspan=2, sticky="w", pady=(12, 0)
        )
        self.histogram_canvas = tk.Canvas(
            work_area,
            height=130,
            background=self._color("canvas_bg"),
            highlightthickness=1,
            highlightbackground=self._color("canvas_border"),
        )
        self.histogram_canvas.grid(
            row=3, column=0, columnspan=2, sticky="ew", pady=(8, 0)
        )

    def _build_transform_tab(self, parent):
        parent.configure(style="App.TFrame")
        parent.columnconfigure(0, weight=0)
        parent.columnconfigure(1, weight=1)
        parent.columnconfigure(2, weight=0)
        parent.rowconfigure(0, weight=1)

        browser = ttk.Frame(parent, style="Panel.TFrame", padding=16)
        browser.grid(row=0, column=0, sticky="ns", padx=(0, 12), pady=12)
        browser.rowconfigure(2, weight=1)

        ttk.Label(browser, text="Obrazky barvocitu", style="Header.TLabel").grid(
            row=0, column=0, columnspan=2, sticky="w"
        )
        ttk.Label(
            browser,
            text=f"Slozka:\n{self.color_test_folder.name}",
            style="Info.TLabel",
            justify=tk.LEFT,
        ).grid(row=1, column=0, columnspan=2, sticky="ew", pady=(2, 8))

        self.transform_listbox = tk.Listbox(
            browser,
            width=30,
            height=18,
            activestyle="none",
            exportselection=False,
            relief=tk.FLAT,
            borderwidth=0,
            background=self._color("list_bg"),
            foreground=self._color("text"),
            selectbackground=self._color("accent"),
            selectforeground="#101114" if self.theme_mode.get() == "dark" else "#ffffff",
            highlightthickness=1,
            highlightbackground=self._color("canvas_border"),
            font=("Segoe UI", 10),
        )
        self.transform_listbox.grid(row=2, column=0, sticky="nsew")
        self.transform_listbox.bind("<<ListboxSelect>>", self._on_transform_image_select)

        scrollbar = ttk.Scrollbar(
            browser, orient=tk.VERTICAL, command=self.transform_listbox.yview
        )
        scrollbar.grid(row=2, column=1, sticky="ns")
        self.transform_listbox.configure(yscrollcommand=scrollbar.set)

        ttk.Button(
            browser,
            text="Obnovit seznam",
            command=self._refresh_transform_image_list,
        ).grid(row=3, column=0, columnspan=2, sticky="ew", pady=(10, 4))
        ttk.Button(
            browser,
            text="Pouzit v editoru",
            command=self.use_transform_image_in_editor,
        ).grid(row=4, column=0, columnspan=2, sticky="ew")

        ttk.Label(
            browser,
            textvariable=self.transform_status,
            style="Info.TLabel",
            justify=tk.LEFT,
            wraplength=210,
        ).grid(row=5, column=0, columnspan=2, sticky="ew", pady=(12, 0))

        drawing_frame = ttk.Frame(parent, style="Panel.TFrame", padding=16)
        drawing_frame.grid(row=0, column=1, sticky="nsew", pady=12)
        drawing_frame.rowconfigure(1, weight=1)
        drawing_frame.columnconfigure(0, weight=1)

        ttk.Label(
            drawing_frame,
            text="Transformace vybraneho testu",
            style="Header.TLabel",
        ).grid(row=0, column=0, sticky="w")

        self.transform_canvas = tk.Canvas(
            drawing_frame,
            width=620,
            height=520,
            background=self._color("canvas_bg"),
            highlightthickness=1,
            highlightbackground=self._color("canvas_border"),
        )
        self.transform_canvas.grid(row=1, column=0, sticky="nsew", pady=8)

        side = ttk.Frame(parent, style="Panel.TFrame", padding=16)
        side.grid(row=0, column=2, sticky="ns", padx=(12, 0), pady=12)

        ttk.Label(side, text="Rezim zobrazeni", style="Header.TLabel").pack(anchor="w")
        filter_box = ttk.Combobox(
            side,
            textvariable=self.transform_filter,
            values=[
                "Original",
                "Vice barev",
                "Vetsi kontrast",
                "Auto kontrast",
                "Cervena vs zelena",
                "Modra vs zluta",
                "Barevne rozdily",
            ],
            state="readonly",
            width=20,
        )
        filter_box.pack(fill=tk.X, pady=(4, 12))
        filter_box.bind("<<ComboboxSelected>>", lambda _event: self._redraw_transform_demo())

        self._add_slider(side, "Posun X", self.move_x, -220, 220)
        self._add_slider(side, "Posun Y", self.move_y, -180, 180)
        self._add_slider(side, "Rotace", self.rotation, -180, 180)
        self._add_slider(side, "Meritko", self.scale, 0.3, 2.0, resolution=0.05)

        ttk.Button(side, text="Reset transformace", command=self.reset_transform).pack(
            fill=tk.X, pady=(10, 16)
        )

        ttk.Label(side, text="Matice 3x3", style="Header.TLabel").pack(anchor="w")
        self.matrix_label = ttk.Label(
            side,
            text="",
            font=("Consolas", 11),
            justify=tk.LEFT,
            style="Matrix.TLabel",
            padding=10,
        )
        self.matrix_label.pack(fill=tk.X, pady=6)

        ttk.Label(
            side,
            text=(
                "Obrazek bereme jako 2D objekt.\n"
                "Transformace meni jeho polohu,\n"
                "rotaci a velikost v rovine.\n\n"
                "Rezim zobrazeni muze navic\n"
                "zvyraznit barevne rozdily."
            ),
            style="Info.TLabel",
            justify=tk.LEFT,
        ).pack(anchor="w", pady=(10, 0))

        self._refresh_transform_image_list()

    def _add_slider(self, parent, label, variable, minimum, maximum, resolution=1):
        row = ttk.Frame(parent)
        row.pack(fill=tk.X, pady=8)
        ttk.Label(row, text=label).pack(anchor="w")
        value_label = ttk.Label(row, width=8)
        value_label.pack(anchor="e")

        def update_label(*_):
            value_label.configure(text=f"{variable.get():.2f}")
            self._redraw_transform_demo()

        variable.trace_add("write", update_label)
        ttk.Scale(
            row,
            from_=minimum,
            to=maximum,
            variable=variable,
            command=lambda _value: update_label(),
        ).pack(fill=tk.X)

        if resolution != 1:
            ttk.Label(row, text=f"krok cca {resolution}", style="Info.TLabel").pack(
                anchor="w"
            )
        update_label()

    def _require_image(self):
        if self.edited_image is None:
            messagebox.showinfo("Neni nacten obrazek", "Nejdrive nacti obrazek.")
            return False
        return True

    def load_image(self):
        path = filedialog.askopenfilename(
            title="Vyber obrazek",
            initialdir=str(self.color_test_folder),
            filetypes=[
                ("Obrazky", "*.png;*.jpg;*.jpeg;*.bmp"),
                ("Vsechny soubory", "*.*"),
            ],
        )
        if not path:
            return

        try:
            image = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
        except OSError as exc:
            messagebox.showerror("Chyba", f"Obrazek se nepodarilo nacist:\n{exc}")
            return

        self.original_image = image
        self.edited_image = image.copy()
        self._refresh_image_views()

    def save_image(self):
        if not self._require_image():
            return

        path = filedialog.asksaveasfilename(
            title="Ulozit upraveny obrazek",
            defaultextension=".png",
            filetypes=[
                ("PNG", "*.png"),
                ("JPEG", "*.jpg"),
                ("BMP", "*.bmp"),
                ("Vsechny soubory", "*.*"),
            ],
        )
        if not path:
            return

        try:
            self.edited_image.save(path)
        except OSError as exc:
            messagebox.showerror("Chyba", f"Obrazek se nepodarilo ulozit:\n{exc}")

    def reset_image(self):
        if self.original_image is None:
            return
        self.edited_image = self.original_image.copy()
        self._refresh_image_views()

    def apply_grayscale(self):
        if self._require_image():
            self.edited_image = image_to_grayscale(self.edited_image)
            self._refresh_image_views()

    def apply_brightness(self, delta):
        if self._require_image():
            self.edited_image = adjust_brightness(self.edited_image, delta)
            self._refresh_image_views()

    def apply_reduce_colors(self):
        if self._require_image():
            self.edited_image = reduce_colors(self.edited_image, levels=4)
            self._refresh_image_views()

    def apply_more_colors(self):
        if self._require_image():
            self.edited_image = increase_saturation(self.edited_image)
            self._refresh_image_views()

    def apply_more_contrast(self):
        if self._require_image():
            self.edited_image = increase_contrast(self.edited_image)
            self._refresh_image_views()

    def apply_auto_contrast(self):
        if self._require_image():
            self.edited_image = ImageOps.autocontrast(self.edited_image.convert("RGB"))
            self._refresh_image_views()

    def apply_red_green_difference(self):
        if self._require_image():
            self.edited_image = show_color_difference(self.edited_image, "red_green")
            self._refresh_image_views()

    def apply_blue_yellow_difference(self):
        if self._require_image():
            self.edited_image = show_color_difference(self.edited_image, "blue_yellow")
            self._refresh_image_views()

    def apply_color_difference(self):
        if self._require_image():
            self.edited_image = show_color_difference(self.edited_image, "all")
            self._refresh_image_views()

    def apply_blur(self):
        if self._require_image():
            kernel = [
                [1, 1, 1],
                [1, 1, 1],
                [1, 1, 1],
            ]
            self.edited_image = apply_convolution(self.edited_image, kernel, divisor=9)
            self._refresh_image_views()

    def apply_sharpen(self):
        if self._require_image():
            kernel = [
                [0, -1, 0],
                [-1, 5, -1],
                [0, -1, 0],
            ]
            self.edited_image = apply_convolution(self.edited_image, kernel)
            self._refresh_image_views()

    def apply_edges(self):
        if self._require_image():
            self.edited_image = apply_sobel(self.edited_image)
            self._refresh_image_views()

    def _refresh_image_views(self):
        self._draw_image_on_canvas(
            self.original_canvas,
            self.original_image,
            "original_preview",
            "Puvodni obrazek",
        )
        self._draw_image_on_canvas(
            self.edited_canvas,
            self.edited_image,
            "edited_preview",
            "Upraveny obrazek",
        )
        self._draw_histogram(calculate_histogram(self.edited_image))

    def _draw_image_on_canvas(self, canvas, image, attribute_name, empty_text):
        canvas.delete("all")
        width = max(canvas.winfo_width(), int(canvas["width"]))
        height = max(canvas.winfo_height(), int(canvas["height"]))

        if image is None:
            canvas.create_text(
                width / 2,
                height / 2,
                text=empty_text,
                fill=self._color("empty"),
                font=("Segoe UI", 13),
            )
            return

        preview = resize_for_preview(image)
        photo = ImageTk.PhotoImage(preview)
        setattr(self, attribute_name, photo)
        canvas.create_image(width / 2, height / 2, image=photo, anchor=tk.CENTER)
        canvas.create_text(
            8,
            height - 18,
            text=f"{image.width} x {image.height} px",
            fill=self._color("muted"),
            anchor="w",
        )

    def _draw_empty_histogram(self):
        self.histogram_canvas.delete("all")
        self.histogram_canvas.create_text(
            20,
            65,
            text="Histogram se zobrazi po nacteni obrazku.",
            fill=self._color("empty"),
            anchor="w",
            font=("Segoe UI", 11),
        )

    def _draw_histogram(self, histogram):
        canvas = self.histogram_canvas
        canvas.delete("all")
        width = max(canvas.winfo_width(), int(canvas["width"]))
        height = max(canvas.winfo_height(), int(canvas["height"]))

        maximum = max(histogram) if histogram else 1
        bar_width = width / 256

        for index, count in enumerate(histogram):
            bar_height = 0 if maximum == 0 else (count / maximum) * (height - 20)
            x0 = index * bar_width
            x1 = (index + 1) * bar_width
            y0 = height - bar_height - 12
            y1 = height - 12
            canvas.create_rectangle(x0, y0, x1, y1, outline="", fill=self._color("histogram"))

        canvas.create_line(0, height - 12, width, height - 12, fill=self._color("axis"))
        canvas.create_text(4, height - 4, text="0", anchor="sw", fill=self._color("muted"))
        canvas.create_text(width - 4, height - 4, text="255", anchor="se", fill=self._color("muted"))

    def _refresh_transform_image_list(self):
        if not hasattr(self, "transform_listbox"):
            return

        previous_path = self.transform_source_path
        self.transform_image_files = list_image_files(self.color_test_folder)
        self.transform_listbox.delete(0, tk.END)

        for path in self.transform_image_files:
            self.transform_listbox.insert(tk.END, path.name)

        if not self.transform_image_files:
            self.transform_source_image = None
            self.transform_source_path = None
            self.transform_status.set(
                "Do slozky vloz PNG/JPG obrazky a klikni na Obnovit seznam."
            )
            self._redraw_transform_demo()
            return

        selected_index = 0
        if previous_path in self.transform_image_files:
            selected_index = self.transform_image_files.index(previous_path)

        self.transform_listbox.selection_set(selected_index)
        self.transform_listbox.activate(selected_index)
        self._load_transform_image(self.transform_image_files[selected_index])

    def _on_transform_image_select(self, _event):
        selection = self.transform_listbox.curselection()
        if not selection:
            return
        self._load_transform_image(self.transform_image_files[selection[0]])

    def _load_transform_image(self, path):
        try:
            image = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
        except OSError as exc:
            self.transform_status.set(f"Obrazek se nepodarilo nacist: {exc}")
            return

        self.transform_source_image = image
        self.transform_source_path = path
        self.transform_status.set(f"Vybrano: {path.name}\n{image.width} x {image.height} px")
        self._redraw_transform_demo()

    def use_transform_image_in_editor(self):
        if self.transform_source_image is None:
            messagebox.showinfo("Neni vybran obrazek", "Nejdrive vyber test ze seznamu.")
            return

        self.original_image = self.transform_source_image.copy()
        self.edited_image = self.transform_source_image.copy()
        self._refresh_image_views()
        messagebox.showinfo(
            "Obrazek prenesen",
            "Vybrany test je nyni nacteny i v zalozce Upravy obrazku.",
        )

    def _get_filtered_transform_image(self):
        if self.transform_source_image is None:
            return None

        mode = self.transform_filter.get()
        image = self.transform_source_image

        if mode == "Vice barev":
            return increase_saturation(image)
        if mode == "Vetsi kontrast":
            return increase_contrast(image)
        if mode == "Auto kontrast":
            return ImageOps.autocontrast(image.convert("RGB"))
        if mode == "Cervena vs zelena":
            return show_color_difference(image, "red_green")
        if mode == "Modra vs zluta":
            return show_color_difference(image, "blue_yellow")
        if mode == "Barevne rozdily":
            return show_color_difference(image, "all")

        return image.copy()

    def reset_transform(self):
        self.move_x.set(0)
        self.move_y.set(0)
        self.rotation.set(0)
        self.scale.set(1.0)
        self._redraw_transform_demo()

    def _redraw_transform_demo(self):
        if not hasattr(self, "transform_canvas"):
            return

        canvas = self.transform_canvas
        canvas.delete("all")
        width = max(canvas.winfo_width(), int(canvas["width"]))
        height = max(canvas.winfo_height(), int(canvas["height"]))
        center = (width / 2, height / 2)

        matrix = build_transform_matrix(
            self.move_x.get(),
            self.move_y.get(),
            self.rotation.get(),
            self.scale.get(),
        )

        self._draw_grid(canvas, width, height, center)
        self._draw_transformed_test_image(canvas, width, height, center, matrix)
        self._update_matrix_label(matrix)

    def _draw_grid(self, canvas, width, height, center):
        step = 40
        cx, cy = center

        for x in range(int(cx % step), int(width), step):
            canvas.create_line(x, 0, x, height, fill=self._color("grid"))
        for y in range(int(cy % step), int(height), step):
            canvas.create_line(0, y, width, y, fill=self._color("grid"))

        canvas.create_line(0, cy, width, cy, fill=self._color("axis"), width=2)
        canvas.create_line(cx, 0, cx, height, fill=self._color("axis"), width=2)
        canvas.create_text(width - 12, cy - 10, text="X", anchor="e", fill=self._color("muted"))
        canvas.create_text(cx + 12, 12, text="Y", anchor="w", fill=self._color("muted"))

    def _draw_transformed_test_image(self, canvas, width, height, center, matrix):
        image = self._get_filtered_transform_image()

        if image is None:
            canvas.create_text(
                width / 2,
                height / 2,
                text=(
                    "Ve slozce nejsou zadne obrazky.\n"
                    "Vloz PNG/JPG testy do slozky obrazky barvocitu."
                ),
                fill=self._color("empty"),
                font=("Segoe UI", 13),
                justify=tk.CENTER,
            )
            return

        available_width = max(100, width - 120)
        available_height = max(100, height - 120)
        fit_scale = min(available_width / image.width, available_height / image.height, 1.0)
        display_scale = fit_scale * self.scale.get()
        display_width = max(1, int(image.width * display_scale))
        display_height = max(1, int(image.height * display_scale))

        display_image = image.resize(
            (display_width, display_height), Image.Resampling.LANCZOS
        )
        rotated = display_image.rotate(
            -self.rotation.get(),
            expand=True,
            resample=Image.Resampling.BICUBIC,
            fillcolor=hex_to_rgb(self._color("canvas_bg")),
        )

        self.transform_preview = ImageTk.PhotoImage(rotated)
        draw_x = center[0] + self.move_x.get()
        draw_y = center[1] + self.move_y.get()

        canvas.create_image(draw_x, draw_y, image=self.transform_preview, anchor=tk.CENTER)
        canvas.create_rectangle(
            draw_x - rotated.width / 2,
            draw_y - rotated.height / 2,
            draw_x + rotated.width / 2,
            draw_y + rotated.height / 2,
            outline=self._color("accent"),
            width=2,
        )
        canvas.create_oval(
            draw_x - 4,
            draw_y - 4,
            draw_x + 4,
            draw_y + 4,
            fill=self._color("accent"),
            outline="",
        )
        canvas.create_text(
            14,
            height - 18,
            text=f"Rezim: {self.transform_filter.get()} | meritko nahledu: {display_scale:.2f}x",
            anchor="w",
            fill=self._color("muted"),
        )

    def _update_matrix_label(self, matrix):
        if not hasattr(self, "matrix_label"):
            return
        lines = []
        for row in matrix:
            lines.append("[ " + "  ".join(f"{value:8.2f}" for value in row) + " ]")
        self.matrix_label.configure(text="\n".join(lines))


def main():
    app = GraphicsMiniLab()
    app.mainloop()


if __name__ == "__main__":
    main()
