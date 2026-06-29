#!/usr/bin/env python3
# catalog_brass_strings.py
# Требует: pip install pillow
# Запуск: python catalog_brass_strings.py

import os
import sqlite3
import random
import shutil
import csv
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DB_FILE = os.path.join(APP_DIR, "brass_strings.db")
IMAGES_DIR = os.path.join(APP_DIR, "images")
os.makedirs(IMAGES_DIR, exist_ok=True)

# --- Категории и 10 инструментов на категорию (примерно как на фото) ---
CATEGORIES = {
    "Акустические гитары": [
        "Классическая гитара", "Dreadnought", "Парлор", "12-струнная гитара", "Резонатор",
        "Фолк-гитара", "Портативная гитара", "Jumbo", "OM-гитара", "Концертная гитара"
    ],
    "Электрогитары": [
        "Стратокастер", "Телекастер", "Les Paul", "SG", "Полуакустика",
        "Суперстрат", "Экспериментал", "Сингл-койл", "Хамбакер", "Сигнейчер"
    ],
    "Бас-гитары": [
        "4-струнный бас", "5-струнный бас", "Фретлесс", "Активный бас", "Джаз-бас",
        "Precision", "Boutique bass", "Про-бас", "Акустический бас", "Короткий гриф"
    ],
    "Смычковые": [
        "Скрипка 4/4", "Альт", "Виолончель", "Контрабас", "Электроскрипка",
        "Барочная скрипка", "Студенческая скрипка", "Концертная виола", "Проф. смычок", "Набор струн"
    ],
    "Клавишные": [
        "Рояль", "Пианино вертикальное", "Цифровое пианино", "Синтезатор",
        "MIDI-клавиатура", "Клавесин", "Челеста", "Орган", "Stage Piano", "Workstation"
    ],
    "Деревянные духовые": [
        "Флейта", "Кларнет", "Гобой", "Фагот", "Альт-сакс",
        "Тенор-сакс", "Пикколо", "Блокфлейта", "Английский рог", "Бас-кларнет"
    ],
    "Медные духовые": [
        "Труба", "Тромбон", "Валторна", "Туба", "Корнет",
        "Флюгельгорн", "Баритон", "Пикколо-труба", "Капельная труба", "Брасс-комплект"
    ],
    "Ударные": [
        "Ударная установка", "Малый барабан", "Том-том", "Бас-бочка", "Хай-хэт",
        "Крэш", "Райд", "Литавры", "Кахон", "Электронный набор"
    ],
    "Народные / этно": [
        "Балалайка", "Домра", "Ситар", "Калимба", "Ханг",
        "Диджериду", "Банджо", "Укулеле", "Гусли", "Шаманский барабан"
    ],
    "Оборудование и аксессуары": [
        "Аудиоинтерфейс", "Студийный микрофон", "Мониторная колонка", "Микшерный пульт", "Наушники",
        "Педаль эффектов", "Кабель XLR", "DI-box", "Поп-фильтр", "Стойка для микрофона"
    ]
}

SHORT_DESCS = [
    "Качественный инструмент для учебы и выступлений.",
    "Лёгкий в настройке, надёжный звук.",
    "Подходит как для новичков, так и для профи.",
    "Компактный и удобный для путешествий.",
    "Классическое звучание и долговечность.",
    "Отличное соотношение цена/качество.",
    "Профессиональная модель с насыщенным тоном.",
    "Удобная эргономика, приятный тембр.",
    "Стандартный комплект для школ и оркестров.",
    "Яркий звук, лёгкий уход."
]

def format_price(p):
    # p: float -> "77 164,83 ₽" (разделитель тысяч пробел, десятичный - запятая)
    s = f"{p:,.2f}"
    s = s.replace(",", "X").replace(".", ",").replace("X", " ")
    return f"{s} ₽"

# --- База данных ---
def connect_db():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = connect_db()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            price REAL NOT NULL,
            stock INTEGER NOT NULL,
            image TEXT,
            description TEXT
        )
    """)
    conn.commit()
    cur.execute("SELECT COUNT(*) FROM items")
    if cur.fetchone()[0] < 100:
        # populate 100 items (10x10)
        for cat, names in CATEGORIES.items():
            for name in names:
                stock = random.randint(5,15)
                price = round(random.uniform(6000,120000), 2)  # generate with cents like on photo
                desc = random.choice(SHORT_DESCS)
                cur.execute("INSERT INTO items (name,category,price,stock,image,description) VALUES (?,?,?,?,?,?)",
                            (name,cat,price,stock,None,desc))
    conn.commit()
    conn.close()

# --- GUI приложение ---
class CatalogApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Brass strings — каталог")
        self.geometry("1200x720")
        self.minsize(900,600)
        self.conn = connect_db()
        self.selected_id = None
        self.img_tk = None
        self.btn_bg = "#FFF59D"  # светло-жёлтый
        self._build_ui()
        self.load_items()

    def _build_ui(self):
        # шапка
        header = tk.Frame(self, bg="#2b2b2b")
        header.pack(fill="x")
        tk.Label(header, text="BRASS STRINGS", font=("Helvetica", 30, "bold"), fg="#FFF9C4", bg="#2b2b2b", pady=10).pack()

        # верхняя панель: поиск / фильтр / экспорт
        top = tk.Frame(self)
        top.pack(fill="x", padx=10, pady=6)
        tk.Label(top, text="Поиск:").pack(side="left")
        self.search_var = tk.StringVar()
        ent = tk.Entry(top, textvariable=self.search_var)
        ent.pack(side="left", padx=6)
        ent.bind("<Return>", lambda e: self.load_items())

        tk.Label(top, text="Категория:").pack(side="left", padx=(10,0))
        self.filter_cat = ttk.Combobox(top, values=list(CATEGORIES.keys()), state="readonly", width=30)
        self.filter_cat.pack(side="left", padx=6)
        self.filter_cat.set("")

        tk.Button(top, text="Найти", bg=self.btn_bg, command=self.load_items).pack(side="left", padx=6)
        tk.Button(top, text="Сбросить", bg=self.btn_bg, command=self.reset_filters).pack(side="left", padx=6)

        tk.Button(top, text="Экспорт CSV", bg=self.btn_bg, command=self.export_csv).pack(side="right", padx=6)
        tk.Button(top, text="Экспорт TXT", bg=self.btn_bg, command=self.export_txt).pack(side="right", padx=6)
        tk.Button(top, text="Сохранить БД как...", bg=self.btn_bg, command=self.save_db_as).pack(side="right", padx=6)

        # главный блок: слева таблица, справа детали
        paned = tk.PanedWindow(self, orient=tk.HORIZONTAL)
        paned.pack(fill="both", expand=True, padx=10, pady=6)

        # левая часть — Treeview
        left = tk.Frame(paned)
        cols = ("Название","Категория","Цена","На складе")
        self.tree = ttk.Treeview(left, columns=cols, show="headings", selectmode="browse")
        for c in cols:
            self.tree.heading(c, text=c)
        self.tree.column("Название", width=420)
        self.tree.column("Категория", width=180, anchor="center")
        self.tree.column("Цена", width=140, anchor="e")
        self.tree.column("На складе", width=90, anchor="center")
        self.tree.bind("<<TreeviewSelect>>", self.on_select)
        vsb = ttk.Scrollbar(left, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscroll=vsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        paned.add(left, stretch="always")

        # правая часть — детали + изображение
        right = tk.Frame(paned, width=420)

        img_frame = tk.LabelFrame(right, text="Изображение", padx=8, pady=8)
        img_frame.pack(fill="x", pady=(0,8))
        self.img_label = tk.Label(img_frame, width=28, height=10, relief="groove", bg="#ffffff", text="(пусто)")
        self.img_label.pack()
        tk.Button(img_frame, text="Загрузить изображение", bg=self.btn_bg, command=self.upload_image).pack(pady=6)

        details = tk.LabelFrame(right, text="Детали товара", padx=6, pady=6)
        details.pack(fill="both", expand=True)

        tk.Label(details, text="Название:").grid(row=0, column=0, sticky="w")
        self.ent_name = tk.Entry(details, width=40)
        self.ent_name.grid(row=0, column=1, sticky="w")

        tk.Label(details, text="Категория:").grid(row=1, column=0, sticky="w", pady=(6,0))
        self.cmb_cat = ttk.Combobox(details, values=list(CATEGORIES.keys()), width=37, state="readonly")
        self.cmb_cat.grid(row=1, column=1, sticky="w", pady=(6,0))

        tk.Label(details, text="Цена:").grid(row=2, column=0, sticky="w", pady=(6,0))
        self.ent_price = tk.Entry(details, width=14)
        self.ent_price.grid(row=2, column=1, sticky="w", pady=(6,0))

        tk.Label(details, text="На складе:").grid(row=3, column=0, sticky="w", pady=(6,0))
        self.spin_stock = tk.Spinbox(details, from_=0, to=1000, width=6)
        self.spin_stock.grid(row=3, column=1, sticky="w", pady=(6,0))

        tk.Label(details, text="Краткое описание:").grid(row=4, column=0, sticky="nw", pady=(6,0))
        self.txt_desc = tk.Text(details, width=30, height=5)
        self.txt_desc.grid(row=4, column=1, sticky="w", pady=(6,0))

        btns = tk.Frame(right)
        btns.pack(fill="x", pady=8)
        tk.Button(btns, text="Добавить новый", bg=self.btn_bg, command=self.add_new).pack(fill="x", pady=3)
        tk.Button(btns, text="Сохранить изменения", bg=self.btn_bg, command=self.save_changes).pack(fill="x", pady=3)
        tk.Button(btns, text="Удалить выбранный", bg=self.btn_bg, command=self.delete_selected).pack(fill="x", pady=3)

        paned.add(right, minsize=360)

    def reset_filters(self):
        self.search_var.set("")
        self.filter_cat.set("")
        self.load_items()

    def load_items(self):
        cur = self.conn.cursor()
        q = self.search_var.get().strip()
        cat = self.filter_cat.get().strip()
        sql = "SELECT id,name,category,price,stock FROM items"
        params = []
        cond = []
        if q:
            cond.append("name LIKE ?")
            params.append(f"%{q}%")
        if cat:
            cond.append("category = ?")
            params.append(cat)
        if cond:
            sql += " WHERE " + " AND ".join(cond)
        sql += " ORDER BY category, name"
        rows = cur.execute(sql, params).fetchall()
        for r in self.tree.get_children():
            self.tree.delete(r)
        for row in rows:
            price_str = format_price(row["price"])
            self.tree.insert("", "end", iid=row["id"], values=(row["name"], row["category"], price_str, row["stock"]))
        self.selected_id = None
        self.clear_details()

    def on_select(self, ev):
        sel = self.tree.selection()
        if not sel:
            return
        item_id = int(sel[0])
        self.load_details(item_id)

    def load_details(self, item_id):
        cur = self.conn.cursor()
        row = cur.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
        if not row:
            return
        self.selected_id = row["id"]
        self.ent_name.delete(0, tk.END); self.ent_name.insert(0, row["name"])
        self.cmb_cat.set(row["category"])
        self.ent_price.delete(0, tk.END); self.ent_price.insert(0, str(row["price"]))
        self.spin_stock.delete(0, tk.END); self.spin_stock.insert(0, str(row["stock"]))
        self.txt_desc.delete("1.0", tk.END); self.txt_desc.insert("1.0", row["description"] or "")
        self.display_image(row["image"])

    def clear_details(self):
        self.ent_name.delete(0, tk.END)
        self.cmb_cat.set("")
        self.ent_price.delete(0, tk.END)
        self.spin_stock.delete(0, tk.END); self.spin_stock.insert(0, "0")
        self.txt_desc.delete("1.0", tk.END)
        self.img_label.config(image="", text="(пусто)", bg="#ffffff")
        self.img_tk = None

    def display_image(self, imgname):
        if not imgname:
            self.img_label.config(image="", text="(пусто)", bg="#ffffff")
            self.img_tk = None
            return
        full = imgname if os.path.isabs(imgname) else os.path.join(IMAGES_DIR, imgname)
        if not os.path.exists(full):
            self.img_label.config(image="", text="(пусто)", bg="#ffffff")
            self.img_tk = None
            return
        try:
            img = Image.open(full)
            img.thumbnail((320,240))
            self.img_tk = ImageTk.PhotoImage(img)
            self.img_label.config(image=self.img_tk, text="")
        except Exception:
            self.img_label.config(image="", text="(ошибка изображения)")

    def upload_image(self):
        if not self.selected_id:
            messagebox.showinfo("Загрузить изображение", "Выберите товар слева.")
            return
        fpath = filedialog.askopenfilename(title="Выберите изображение",
                                           filetypes=[("Image files","*.png;*.jpg;*.jpeg;*.gif;*.bmp"),("All files","*.*")])
        if not fpath:
            return
        ext = os.path.splitext(fpath)[1]
        dest_name = f"item_{self.selected_id}{ext}"
        dest = os.path.join(IMAGES_DIR, dest_name)
        try:
            shutil.copyfile(fpath, dest)
            cur = self.conn.cursor()
            cur.execute("UPDATE items SET image = ? WHERE id = ?", (dest_name, self.selected_id))
            self.conn.commit()
            self.display_image(dest_name)
            messagebox.showinfo("Готово", "Изображение загружено.")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось сохранить изображение:\n{e}")

    def add_new(self):
        cur = self.conn.cursor()
        default_cat = list(CATEGORIES.keys())[0]
        name = "Новый товар"
        price = round(random.uniform(6000,20000), 2)
        stock = 5
        desc = random.choice(SHORT_DESCS)
        cur.execute("INSERT INTO items (name,category,price,stock,image,description) VALUES (?,?,?,?,?,?)",
                    (name,default_cat,price,stock,None,desc))
        self.conn.commit()
        new_id = cur.lastrowid
        self.load_items()
        self.tree.selection_set(str(new_id))
        self.tree.see(str(new_id))
        self.load_details(new_id)

    def save_changes(self):
        if not self.selected_id:
            messagebox.showinfo("Сохранить", "Выберите товар или добавьте новый.")
            return
        name = self.ent_name.get().strip()
        cat = self.cmb_cat.get().strip()
        try:
            price = float(self.ent_price.get())
        except:
            price = 0.0
        try:
            stock = int(self.spin_stock.get())
        except:
            stock = 0
        desc = self.txt_desc.get("1.0", tk.END).strip()
        if not name or not cat:
            messagebox.showwarning("Ошибка", "Название и категория обязательны.")
            return
        cur = self.conn.cursor()
        cur.execute("UPDATE items SET name=?,category=?,price=?,stock=?,description=? WHERE id=?",
                    (name,cat,price,stock,desc,self.selected_id))
        self.conn.commit()
        self.load_items()
        messagebox.showinfo("Сохранено", "Изменения сохранены.")

    def delete_selected(self):
        if not self.selected_id:
            messagebox.showinfo("Удалить", "Выберите товар для удаления.")
            return
        if not messagebox.askyesno("Подтвердите", "Удалить выбранный товар?"):
            return
        cur = self.conn.cursor()
        row = cur.execute("SELECT image FROM items WHERE id = ?", (self.selected_id,)).fetchone()
        if row and row["image"]:
            try:
                os.remove(os.path.join(IMAGES_DIR, row["image"]))
            except: pass
        cur.execute("DELETE FROM items WHERE id = ?", (self.selected_id,))
        self.conn.commit()
        self.selected_id = None
        self.load_items()
        messagebox.showinfo("Удалено", "Товар удалён.")

    def export_csv(self):
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV","*.csv"),("All files","*.*")])
        if not path:
            return
        cur = self.conn.cursor()
        rows = cur.execute("SELECT name,category,price,stock,description FROM items ORDER BY category,name").fetchall()
        try:
            with open(path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f, delimiter=";")
                writer.writerow(["Название","Категория","Цена","На складе","Описание"])
                for r in rows:
                    writer.writerow([r["name"], r["category"], f"{r['price']:.2f}", r["stock"], r["description"] or ""])
            messagebox.showinfo("Готово", f"Экспортировано в {path}")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось экспортировать CSV:\n{e}")

    def export_txt(self):
        path = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text","*.txt"),("All files","*.*")])
        if not path:
            return
        cur = self.conn.cursor()
        rows = cur.execute("SELECT name,category,price,stock,description FROM items ORDER BY category,name").fetchall()
        try:
            with open(path, "w", encoding="utf-8") as f:
                for r in rows:
                    f.write(f"{r['name']}\t{r['category']}\t{format_price(r['price'])}\tшт:{r['stock']}\t{r['description'] or ''}\n")
            messagebox.showinfo("Готово", f"Экспортировано в {path}")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось экспортировать TXT:\n{e}")

    def save_db_as(self):
        path = filedialog.asksaveasfilename(defaultextension=".db", filetypes=[("SQLite DB","*.db"),("All files","*.*")])
        if not path:
            return
        try:
            self.conn.commit()
            self.conn.close()
            shutil.copyfile(DB_FILE, path)
            self.conn = connect_db()
            messagebox.showinfo("Готово", f"БД сохранена как: {path}")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось сохранить БД:\n{e}")

    def on_closing(self):
        try:
            self.conn.commit()
            self.conn.close()
        except:
            pass
        self.destroy()

def main():
    init_db()
    app = CatalogApp()
    app.protocol("WM_DELETE_WINDOW", app.on_closing)
    app.mainloop()

if __name__ == "__main__":
    main()