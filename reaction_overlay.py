import tkinter as tk
from tkinter import ttk, messagebox
import math

# Windows-only transparent overlay using Tk's color-key transparency.
# OBS should capture the separate "Reaction Overlay" window, not this control panel.

KEY_COLOR = "#010203"
EMOJIS = ["👍", "👏", "😂", "❤️", "🎉", "🙌", "😮", "💡", "🥳", "🙏", "🔥", "✨"]

class ReactionApp:
    def __init__(self, root):
        self.root = root
        root.title("リアクション操作パネル")
        root.geometry("390x500")
        root.resizable(False, False)

        self.mode = tk.StringVar(value="bounce")
        self.duration = tk.DoubleVar(value=1.8)
        self.size = tk.IntVar(value=180)
        self.custom_emoji = tk.StringVar(value="")

        self.overlay = tk.Toplevel(root)
        self.overlay.title("Reaction Overlay")
        self.overlay.overrideredirect(True)
        self.overlay.attributes("-topmost", True)
        self.overlay.configure(bg=KEY_COLOR)
        try:
            self.overlay.wm_attributes("-transparentcolor", KEY_COLOR)
        except tk.TclError:
            messagebox.showerror(
                "透明表示に対応していません",
                "この環境では透明ウィンドウを作れません。Windows版Pythonで実行してください。"
            )
        self.overlay.withdraw()

        self.canvas = tk.Canvas(
            self.overlay, bg=KEY_COLOR, highlightthickness=0, bd=0
        )
        self.canvas.pack(fill="both", expand=True)
        self.current_item = None
        self.animation_after = None
        self.hide_after = None
        self.anim_start = None
        self.anim_duration = 450
        self.current_emoji = ""

        self._build_ui()
        self.root.protocol("WM_DELETE_WINDOW", self.close)

    def _build_ui(self):
        outer = ttk.Frame(self.root, padding=14)
        outer.pack(fill="both", expand=True)

        ttk.Label(outer, text="リアクション操作パネル",
                  font=("Yu Gothic UI", 16, "bold")).pack(anchor="w")
        ttk.Label(outer, text="ボタンを押すと、OBS用の別ウィンドウに絵文字だけを表示します。",
                  wraplength=350).pack(anchor="w", pady=(4, 12))

        grid = ttk.Frame(outer)
        grid.pack(fill="x")
        for i, emoji in enumerate(EMOJIS):
            b = ttk.Button(grid, text=emoji, command=lambda e=emoji: self.show_reaction(e))
            b.grid(row=i // 4, column=i % 4, sticky="nsew", padx=3, pady=3, ipady=7)
        for c in range(4):
            grid.columnconfigure(c, weight=1)

        ttk.Separator(outer).pack(fill="x", pady=12)

        custom = ttk.Frame(outer)
        custom.pack(fill="x")
        ttk.Label(custom, text="追加の絵文字").pack(side="left")
        ttk.Entry(custom, textvariable=self.custom_emoji, width=8,
                  font=("Segoe UI Emoji", 14)).pack(side="left", padx=8)
        ttk.Button(custom, text="表示", command=self.show_custom).pack(side="left")

        ttk.Label(outer, text="表示方法").pack(anchor="w", pady=(14, 4))
        modes = ttk.Frame(outer)
        modes.pack(fill="x")
        ttk.Radiobutton(modes, text="① ポンッと表示", variable=self.mode,
                        value="simple").pack(side="left")
        ttk.Radiobutton(modes, text="② 拡大・縮小アニメーション",
                        variable=self.mode, value="bounce").pack(side="left", padx=(10, 0))

        ttk.Label(outer, text="表示時間（秒）").pack(anchor="w", pady=(12, 2))
        duration_row = ttk.Frame(outer)
        duration_row.pack(fill="x")
        ttk.Scale(duration_row, from_=0.5, to=5.0, variable=self.duration,
                  orient="horizontal").pack(side="left", fill="x", expand=True)
        self.duration_label = ttk.Label(duration_row, width=5, text="1.8")
        self.duration_label.pack(side="right", padx=(8, 0))
        self.duration.trace_add("write", self._update_duration_label)

        ttk.Label(outer, text="絵文字サイズ").pack(anchor="w", pady=(10, 2))
        size_row = ttk.Frame(outer)
        size_row.pack(fill="x")
        ttk.Scale(size_row, from_=100, to=300, variable=self.size,
                  orient="horizontal").pack(side="left", fill="x", expand=True)
        self.size_label = ttk.Label(size_row, width=5, text="180")
        self.size_label.pack(side="right", padx=(8, 0))
        self.size.trace_add("write", self._update_size_label)

        ttk.Button(outer, text="表示を消す", command=self.hide_overlay).pack(
            fill="x", pady=(15, 0)
        )
        ttk.Label(outer, text="OBSでは「ウィンドウキャプチャ」→「Reaction Overlay」を選択。",
                  foreground="#555", wraplength=350).pack(anchor="w", pady=(10, 0))

    def _update_duration_label(self, *_):
        self.duration_label.config(text=f"{self.duration.get():.1f}")

    def _update_size_label(self, *_):
        self.size_label.config(text=str(int(self.size.get())))

    def show_custom(self):
        emoji = self.custom_emoji.get().strip()
        if emoji:
            self.show_reaction(emoji)

    def show_reaction(self, emoji):
        self._cancel_timers()
        self.current_emoji = emoji

        # Fixed overlay canvas; OBS can crop/resize this source as desired.
        w, h = 640, 480
        self.overlay.geometry(f"{w}x{h}+100+100")
        self.overlay.deiconify()
        self.overlay.lift()
        self.overlay.attributes("-topmost", True)
        self.canvas.delete("all")

        if self.mode.get() == "simple":
            self._draw_emoji(emoji, int(self.size.get()))
        else:
            self.anim_start = self.root.tk.call("clock", "milliseconds")
            self._animate()

        self.hide_after = self.root.after(
            int(self.duration.get() * 1000), self.hide_overlay
        )

    def _draw_emoji(self, emoji, font_size):
        self.canvas.delete("all")
        self.canvas.create_text(
            320, 240, text=emoji, font=("Segoe UI Emoji", font_size),
            fill="white", anchor="center"
        )

    def _animate(self):
        if not self.overlay.winfo_viewable():
            return
        now = int(self.root.tk.call("clock", "milliseconds"))
        elapsed = now - self.anim_start
        t = min(1.0, elapsed / self.anim_duration)
        # Overshoot-and-settle pop effect.
        scale = 0.25 + 1.05 * (1 - math.exp(-7 * t) * math.cos(10 * t))
        scale = max(0.25, min(1.18, scale))
        self._draw_emoji(self.current_emoji, int(self.size.get() * scale))
        if t < 1.0:
            self.animation_after = self.root.after(16, self._animate)
        else:
            self._draw_emoji(self.current_emoji, int(self.size.get()))

    def _cancel_timers(self):
        for job in (self.animation_after, self.hide_after):
            if job is not None:
                try:
                    self.root.after_cancel(job)
                except tk.TclError:
                    pass
        self.animation_after = None
        self.hide_after = None

    def hide_overlay(self):
        self._cancel_timers()
        self.overlay.withdraw()

    def close(self):
        self._cancel_timers()
        self.overlay.destroy()
        self.root.destroy()


def main():
    root = tk.Tk()
    try:
        app = ReactionApp(root)
        root.mainloop()
    except Exception as exc:
        messagebox.showerror("起動エラー", str(exc))

if __name__ == "__main__":
    main()
