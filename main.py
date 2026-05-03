import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import json
import os

DATA_FILE = "books.json"

class BookTracker(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Book Tracker")
        self.geometry("760x480")
        self.books = []  # list of dicts: {"title","author","genre","pages"}
        self._load()
        self._build_ui()
        self._refresh_table()

    def _build_ui(self):
        frm = ttk.Frame(self, padding=10)
        frm.pack(fill="both", expand=True)

        # Input fields
        inp = ttk.LabelFrame(frm, text="Добавить книгу", padding=8)
        inp.pack(fill="x")

        ttk.Label(inp, text="Название:").grid(row=0, column=0, sticky="w")
        self.title_var = tk.StringVar()
        ttk.Entry(inp, textvariable=self.title_var, width=30).grid(row=0, column=1, padx=6, pady=2)

        ttk.Label(inp, text="Автор:").grid(row=0, column=2, sticky="w")
        self.author_var = tk.StringVar()
        ttk.Entry(inp, textvariable=self.author_var, width=25).grid(row=0, column=3, padx=6, pady=2)

        ttk.Label(inp, text="Жанр:").grid(row=1, column=0, sticky="w")
        self.genre_var = tk.StringVar()
        ttk.Entry(inp, textvariable=self.genre_var, width=30).grid(row=1, column=1, padx=6, pady=2)

        ttk.Label(inp, text="Страницы:").grid(row=1, column=2, sticky="w")
        self.pages_var = tk.StringVar()
        ttk.Entry(inp, textvariable=self.pages_var, width=10).grid(row=1, column=3, padx=6, pady=2)

        add_btn = ttk.Button(inp, text="Добавить книгу", command=self.add_book)
        add_btn.grid(row=2, column=0, columnspan=4, pady=(8,0))

        for i in range(4):
            inp.grid_columnconfigure(i, weight=1)

        # Filters
        filt = ttk.LabelFrame(frm, text="Фильтры", padding=8)
        filt.pack(fill="x", pady=(10,0))

        ttk.Label(filt, text="Жанр:").grid(row=0, column=0, sticky="w")
        self.filter_genre = tk.StringVar()
        genre_entry = ttk.Entry(filt, textvariable=self.filter_genre, width=20)
        genre_entry.grid(row=0, column=1, padx=6)
        genre_entry.bind("<KeyRelease>", lambda e: self._refresh_table())

        ttk.Label(filt, text="Мин. страниц:").grid(row=0, column=2, sticky="w")
        self.filter_min_pages = tk.StringVar()
        min_pages_entry = ttk.Entry(filt, textvariable=self.filter_min_pages, width=10)
        min_pages_entry.grid(row=0, column=3, padx=6)
        min_pages_entry.bind("<KeyRelease>", lambda e: self._refresh_table())

        clear_filter_btn = ttk.Button(filt, text="Сбросить фильтры", command=self._clear_filters)
        clear_filter_btn.grid(row=0, column=4, padx=6)

        # Table
        table_frame = ttk.Frame(frm)
        table_frame.pack(fill="both", expand=True, pady=(10,0))

        cols = ("title", "author", "genre", "pages")
        self.tree = ttk.Treeview(table_frame, columns=cols, show="headings", selectmode="browse")
        self.tree.heading("title", text="Название")
        self.tree.heading("author", text="Автор")
        self.tree.heading("genre", text="Жанр")
        self.tree.heading("pages", text="Страницы")
        self.tree.column("title", width=300)
        self.tree.column("author", width=160)
        self.tree.column("genre", width=120)
        self.tree.column("pages", width=80, anchor="center")

        vsb = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=vsb.set)
        vsb.pack(side="right", fill="y")
        self.tree.pack(fill="both", expand=True, side="left")

        # Buttons
        buttons = ttk.Frame(frm)
        buttons.pack(fill="x", pady=(8,0))

        del_btn = ttk.Button(buttons, text="Удалить выбранную", command=self.delete_selected)
        del_btn.pack(side="left")

        save_btn = ttk.Button(buttons, text="Сохранить в файл", command=self._save)
        save_btn.pack(side="right")

        load_btn = ttk.Button(buttons, text="Загрузить из файла...", command=self._load_from_dialog)
        load_btn.pack(side="right", padx=(0,8))

    def add_book(self):
        title = self.title_var.get().strip()
        author = self.author_var.get().strip()
        genre = self.genre_var.get().strip()
        pages_s = self.pages_var.get().strip()

        if not title or not author or not genre or not pages_s:
            messagebox.showwarning("Валидация", "Все поля должны быть заполнены.")
            return
        try:
            pages = int(pages_s)
            if pages <= 0:
                raise ValueError
        except ValueError:
            messagebox.showwarning("Валидация", "Количество страниц должно быть положительным целым числом.")
            return

        self.books.append({"title": title, "author": author, "genre": genre, "pages": pages})
        self.title_var.set(""); self.author_var.set(""); self.genre_var.set(""); self.pages_var.set("")
        self._refresh_table()
        self._save()  # автосохранение

    def _get_filtered(self):
        g = self.filter_genre.get().strip().lower()
        min_p = self.filter_min_pages.get().strip()
        try:
            min_p_val = int(min_p) if min_p else None
        except ValueError:
            min_p_val = None
        result = []
        for b in self.books:
            if g and g not in b["genre"].lower():
                continue
            if min_p_val is not None and b["pages"] < min_p_val:
                continue
            result.append(b)
        return result

    def _refresh_table(self):
        for r in self.tree.get_children():
            self.tree.delete(r)
        for b in self._get_filtered():
            self.tree.insert("", "end", values=(b["title"], b["author"], b["genre"], b["pages"]))

    def delete_selected(self):
        sel = self.tree.selection()
        if not sel:
            return
        vals = self.tree.item(sel[0])["values"]
        title = vals[0]
        # find first matching book (title+author+pages) and remove
        for i, b in enumerate(self.books):
            if b["title"] == vals[0] and b["author"] == vals[1] and b["pages"] == vals[3]:
                del self.books[i]
                self._refresh_table()
                self._save()
                return

    def _clear_filters(self):
        self.filter_genre.set("")
        self.filter_min_pages.set("")
        self._refresh_table()

    def _save(self):
        try:
            with open(DATA_FILE, "w", encoding="utf-8") as f:
                json.dump(self.books, f, ensure_ascii=False, indent=2)
            messagebox.showinfo("Сохранено", f"Данные сохранены в {DATA_FILE}")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось сохранить: {e}")

    def _load(self):
        if not os.path.exists(DATA_FILE):
            self.books = []
            return
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            # validate
            out = []
            for item in data:
                t = str(item.get("title","")).strip()
                a = str(item.get("author","")).strip()
                g = str(item.get("genre","")).strip()
                p = item.get("pages",0)
                try:
                    p = int(p)
                except Exception:
                    p = 0
                if t and a and g and p>0:
                    out.append({"title":t,"author":a,"genre":g,"pages":p})
            self.books = out
        except Exception:
            self.books = []

    def _load_from_dialog(self):
        path = filedialog.askopenfilename(title="Выберите JSON файл", filetypes=[("JSON files","*.json"),("All files","*.*")])
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            # merge validated entries
            added = 0
            for item in data:
                t = str(item.get("title","")).strip()
                a = str(item.get("author","")).strip()
                g = str(item.get("genre","")).strip()
                p = item.get("pages",0)
                try:
                    p = int(p)
                except Exception:
                    continue
                if t and a and g and p>0:
                    self.books.append({"title":t,"author":a,"genre":g,"pages":p})
                    added += 1
            if added:
                self._refresh_table()
                self._save()
                messagebox.showinfo("Загрузка", f"Добавлено {added} книг.")
            else:
                messagebox.showinfo("Загрузка", "Ничего подходящего не найдено в файле.")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось загрузить: {e}")

if __name__ == "__main__":
    app = BookTracker()
    app.mainloop()
