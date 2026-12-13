import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime, timedelta
from pathlib import Path
import json, shutil, re

DATA_FILE = Path("parcels.json")
STATUSES = ["Зарегистрирована", "Принята на складе", "Отправлена", "В пути",
            "Прибыла", "Передана курьеру", "Готова к выдаче", "Доставлена",
            "Возвращена", "Отменена"]
CATEGORIES = ["Документы", "Одежда", "Техника", "Продукты", "Хрупкий груз", "Другое"]
DELIVERY = ["Стандартная", "Ускоренная", "Курьерская", "Экспресс"]
RECEIVE = ["Курьером", "В пункте выдачи", "В почтовом отделении"]
COEFFICIENTS = {"Стандартная": 1.0, "Ускоренная": 1.5, "Курьерская": 1.3, "Экспресс": 2.0}
BASE_RATE = 500
COURIER_FEE = 700
FRAGILE_FEE = 500

class ParcelApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Система доставки посылок")
        self.root.geometry("1250x820")
        self.root.minsize(1000, 700)
        self.root.configure(bg="#edf4fa")
        self.parcels = self.load_data()
        self.current_cost = None
        self.editing_track = None
        self.build_ui()
        self.refresh_all()

    def load_data(self):
        try:
            if not DATA_FILE.exists():
                return []
            with DATA_FILE.open("r", encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, list):
                raise ValueError("Неверная структура файла.")
            return data
        except (OSError, json.JSONDecodeError, ValueError) as e:
            messagebox.showerror("Ошибка загрузки", f"Не удалось загрузить данные:\n{e}")
            return []

    def save_data(self):
        try:
            with DATA_FILE.open("w", encoding="utf-8") as f:
                json.dump(self.parcels, f, ensure_ascii=False, indent=2)
        except OSError as e:
            messagebox.showerror("Ошибка сохранения", str(e))

    def style_button(self, parent, text, command):
        return tk.Button(parent, text=text, command=command, bg="#287db7", fg="white",
                         activebackground="#1d5f8d", activeforeground="white",
                         relief="flat", padx=11, pady=7, font=("Segoe UI", 9, "bold"),
                         cursor="hand2")

    def build_ui(self):
        header = tk.Frame(self.root, bg="#173e5c", height=66)
        header.pack(fill="x")
        tk.Label(header, text="СИСТЕМА ДОСТАВКИ ПОСЫЛОК", bg="#173e5c", fg="white",
                 font=("Segoe UI", 19, "bold")).pack(side="left", padx=22, pady=15)
        tk.Label(header, text="Управление отправлениями", bg="#173e5c", fg="#c9e4f7",
                 font=("Segoe UI", 10)).pack(side="right", padx=22)
        self.tabs = ttk.Notebook(self.root)
        self.tabs.pack(fill="both", expand=True, padx=14, pady=14)
        self.reg_tab = tk.Frame(self.tabs, bg="#edf4fa")
        self.list_tab = tk.Frame(self.tabs, bg="#edf4fa")
        self.status_tab = tk.Frame(self.tabs, bg="#edf4fa")
        self.track_tab = tk.Frame(self.tabs, bg="#edf4fa")
        self.report_tab = tk.Frame(self.tabs, bg="#edf4fa")
        for tab, title in [(self.reg_tab, "Регистрация посылки"),
                           (self.list_tab, "Список отправлений"),
                           (self.status_tab, "Изменение статуса"),
                           (self.track_tab, "Отслеживание"),
                           (self.report_tab, "Отчёты")]:
            self.tabs.add(tab, text=title)
        self.build_registration()
        self.build_list()
        self.build_status()
        self.build_tracking()
        self.build_reports()

    def section(self, parent, title):
        return tk.LabelFrame(parent, text=title, bg="white", fg="#173e5c",
                             font=("Segoe UI", 10, "bold"), padx=12, pady=10)

    def add_entry(self, parent, label, key, row, col=0, width=30):
        tk.Label(parent, text=label, bg="white", fg="#29465d").grid(
            row=row, column=col, sticky="w", padx=7, pady=5)
        var = tk.StringVar()
        ttk.Entry(parent, textvariable=var, width=width).grid(
            row=row, column=col+1, sticky="ew", padx=7, pady=5)
        return var

    def add_combo(self, parent, label, key, values, row, col=0, width=27):
        tk.Label(parent, text=label, bg="white", fg="#29465d").grid(
            row=row, column=col, sticky="w", padx=7, pady=5)
        var = tk.StringVar(value=values[0])
        ttk.Combobox(parent, textvariable=var, values=values, state="readonly",
                     width=width).grid(row=row, column=col+1, sticky="ew", padx=7, pady=5)
        return var

    def build_registration(self):
        canvas = tk.Canvas(self.reg_tab, bg="#edf4fa", highlightthickness=0)
        scroll = ttk.Scrollbar(self.reg_tab, orient="vertical", command=canvas.yview)
        body = tk.Frame(canvas, bg="#edf4fa")
        body.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=body, anchor="nw", width=1120)
        canvas.configure(yscrollcommand=scroll.set)
        canvas.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        tk.Label(body, text="Регистрация нового отправления", bg="#edf4fa",
                 fg="#173e5c", font=("Segoe UI", 16, "bold")).pack(anchor="w", padx=12, pady=12)
        people = tk.Frame(body, bg="#edf4fa")
        people.pack(fill="x", padx=8)
        sender = self.section(people, "Отправитель")
        receiver = self.section(people, "Получатель")
        sender.pack(side="left", fill="both", expand=True, padx=5)
        receiver.pack(side="left", fill="both", expand=True, padx=5)
        self.form = {}
        for target, prefix in [(sender, "s"), (receiver, "r")]:
            self.form[prefix+"name"] = self.add_entry(target, "Ф.И.О.", prefix+"name", 0)
            self.form[prefix+"phone"] = self.add_entry(target, "Телефон", prefix+"phone", 1)
            self.form[prefix+"city"] = self.add_entry(target, "Город", prefix+"city", 2)
            self.form[prefix+"address"] = self.add_entry(target, "Адрес", prefix+"address", 3)
            self.form[prefix+"email"] = self.add_entry(target, "Электронная почта", prefix+"email", 4)
        parcel = self.section(body, "Сведения о посылке")
        parcel.pack(fill="x", padx=13, pady=10)
        self.form["item"] = self.add_entry(parcel, "Наименование", "item", 0, 0)
        self.form["category"] = self.add_combo(parcel, "Категория", "category", CATEGORIES, 0, 2)
        self.form["weight"] = self.add_entry(parcel, "Вес (кг)", "weight", 1, 0)
        self.form["length"] = self.add_entry(parcel, "Длина (см)", "length", 1, 2)
        self.form["width"] = self.add_entry(parcel, "Ширина (см)", "width", 2, 0)
        self.form["height"] = self.add_entry(parcel, "Высота (см)", "height", 2, 2)
        self.form["declared"] = self.add_entry(parcel, "Объявленная стоимость (тг)", "declared", 3, 0)
        self.form["delivery"] = self.add_combo(parcel, "Способ доставки", "delivery", DELIVERY, 3, 2)
        self.form["receive"] = self.add_combo(parcel, "Способ получения", "receive", RECEIVE, 4, 0)
        tk.Label(parcel, text="Описание содержимого", bg="white").grid(row=5, column=0, sticky="w", padx=7, pady=5)
        self.description = tk.Text(parcel, height=3, width=75, font=("Segoe UI", 9))
        self.description.grid(row=5, column=1, columnspan=3, sticky="ew", padx=7, pady=5)
        for c in range(4): parcel.columnconfigure(c, weight=1)
        actions = tk.Frame(body, bg="#edf4fa")
        actions.pack(fill="x", padx=15, pady=8)
        self.cost_label = tk.Label(actions, text="Стоимость и срок доставки будут показаны здесь",
                                   bg="#edf4fa", fg="#173e5c", font=("Segoe UI", 10, "bold"))
        self.cost_label.pack(side="left", padx=5)
        self.style_button(actions, "Рассчитать стоимость", self.calculate_cost).pack(side="right", padx=5)
        self.style_button(actions, "Зарегистрировать посылку", self.register_parcel).pack(side="right", padx=5)
        self.style_button(actions, "Очистить форму", self.clear_form).pack(side="right", padx=5)

    def validate_form(self):
        data = {k: v.get().strip() for k, v in self.form.items() if isinstance(v, tk.StringVar)}
        data["description"] = self.description.get("1.0", "end").strip()
        required = ["sname","sphone","scity","saddress","semail","rname","rphone",
                    "rcity","raddress","remail","item","weight","length","width","height","declared"]
        missing = [k for k in required if not data.get(k)]
        if missing:
            messagebox.showwarning("Проверка данных", "Заполните все обязательные поля.")
            return None
        phone_pattern = re.compile(r"^\+?[0-9()\-\s]{7,20}$")
        email_pattern = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
        for key in ("sphone", "rphone"):
            if not phone_pattern.match(data[key]):
                messagebox.showwarning("Неверный телефон", "Введите корректный номер телефона.")
                return None
        for key in ("semail", "remail"):
            if not email_pattern.match(data[key]):
                messagebox.showwarning("Неверная почта", "Введите корректный адрес электронной почты.")
                return None
        try:
            for key in ("weight","length","width","height","declared"):
                data[key] = float(data[key].replace(",", "."))
                if data[key] < 0 or (key != "declared" and data[key] == 0):
                    raise ValueError
        except ValueError:
            messagebox.showwarning("Неверные значения", "Вес и размеры должны быть больше нуля, объявленная стоимость — не меньше нуля.")
            return None
        return data

    def cost_for(self, d):
        cost = BASE_RATE * d["weight"] * COEFFICIENTS[d["delivery"]]
        if d["delivery"] == "Курьерская" or d["receive"] == "Курьером":
            cost += COURIER_FEE
        if d["category"] == "Хрупкий груз":
            cost += FRAGILE_FEE
        cost += d["declared"] * 0.01
        return round(cost, 2)

    def calculate_cost(self):
        d = self.validate_form()
        if not d: return
        cost = self.cost_for(d)
        days = {"Стандартная": "5–7 дней", "Ускоренная": "3–4 дня",
                "Курьерская": "2–4 дня", "Экспресс": "1–2 дня"}[d["delivery"]]
        self.current_cost = cost
        self.cost_label.config(text=f"Стоимость: {cost:,.2f} тг | Срок: {days}")

    def next_track(self):
        nums = []
        for p in self.parcels:
            try: nums.append(int(p["track"].split("-")[1]))
            except (ValueError, IndexError, KeyError): pass
        return f"PKG-{max(nums, default=0)+1:06d}"

    def register_parcel(self):
        d = self.validate_form()
        if not d: return
        cost = self.cost_for(d)
        now = datetime.now()
        days = {"Стандартная": 6, "Ускоренная": 4, "Курьерская": 3, "Экспресс": 2}[d["delivery"]]
        parcel = {**d, "track": self.next_track(), "cost": cost,
                  "date": now.strftime("%d.%m.%Y %H:%M"),
                  "eta": (now + timedelta(days=days)).strftime("%d.%m.%Y"),
                  "status": "Зарегистрирована",
                  "history": [{"status":"Зарегистрирована","date":now.strftime("%d.%m.%Y %H:%M"),"note":"Создано отправление"}],
                  "cancel_reason": ""}
        self.parcels.append(parcel)
        self.save_data()
        self.refresh_all()
        messagebox.showinfo("Посылка зарегистрирована",
                            f"Трек-номер: {parcel['track']}\nСтоимость: {cost:,.2f} тг\nОжидаемая доставка: {parcel['eta']}")
        self.clear_form()
        self.tabs.select(self.list_tab)

    def clear_form(self):
        for v in self.form.values():
            if isinstance(v, tk.StringVar): v.set("")
        self.description.delete("1.0", "end")
        self.form["category"].set(CATEGORIES[0])
        self.form["delivery"].set(DELIVERY[0])
        self.form["receive"].set(RECEIVE[0])
        self.current_cost = None
        self.cost_label.config(text="Стоимость и срок доставки будут показаны здесь")

    def build_list(self):
        top = tk.Frame(self.list_tab, bg="#edf4fa")
        top.pack(fill="x", padx=10, pady=10)
        tk.Label(top, text="Поиск (Ф.И.О., телефон, трек-номер):", bg="#edf4fa").pack(side="left")
        self.search_var = tk.StringVar()
        ttk.Entry(top, textvariable=self.search_var, width=28).pack(side="left", padx=5)
        tk.Label(top, text="Статус:", bg="#edf4fa").pack(side="left", padx=(8,2))
        self.filter_status = tk.StringVar(value="Все")
        ttk.Combobox(top, textvariable=self.filter_status, values=["Все"]+STATUSES,
                     state="readonly", width=20).pack(side="left", padx=4)
        tk.Label(top, text="Город:", bg="#edf4fa").pack(side="left", padx=(8,2))
        self.filter_city = tk.StringVar(value="Все")
        self.city_box = ttk.Combobox(top, textvariable=self.filter_city, values=["Все"],
                                     state="readonly", width=15)
        self.city_box.pack(side="left", padx=4)
        tk.Label(top, text="Доставка:", bg="#edf4fa").pack(side="left", padx=(8,2))
        self.filter_delivery = tk.StringVar(value="Все")
        ttk.Combobox(top, textvariable=self.filter_delivery, values=["Все"]+DELIVERY,
                     state="readonly", width=14).pack(side="left", padx=4)
        self.style_button(top, "Применить", self.apply_filters).pack(side="left", padx=4)
        self.style_button(top, "Сброс", self.reset_filters).pack(side="left", padx=4)
        cols = ("track","sender","receiver","city","weight","delivery","cost","date","status")
        self.tree = ttk.Treeview(self.list_tab, columns=cols, show="headings")
        titles = ["Трек-номер","Отправитель","Получатель","Город назначения","Вес","Доставка","Стоимость","Дата","Статус"]
        widths = [115,145,145,125,65,100,95,125,145]
        for c,t,w in zip(cols,titles,widths):
            self.tree.heading(c,text=t,command=lambda col=c:self.sort_tree(col))
            self.tree.column(c,width=w,anchor="center")
        y = ttk.Scrollbar(self.list_tab, orient="vertical", command=self.tree.yview)
        x = ttk.Scrollbar(self.list_tab, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=y.set,xscrollcommand=x.set)
        self.tree.pack(fill="both",expand=True,padx=(10,0),pady=(0,0))
        y.pack(side="right",fill="y")
        x.pack(fill="x",padx=10)
        actions = tk.Frame(self.list_tab,bg="#edf4fa")
        actions.pack(fill="x",pady=10)
        for txt,fn in [("Редактировать",self.edit_parcel),("Удалить",self.delete_parcel),
                       ("История статусов",self.show_history),("Обновить",self.refresh_all)]:
            self.style_button(actions,txt,fn).pack(side="left",padx=5)

    def visible_items(self):
        return [self.parcels[int(i)] for i in self.tree.get_children()]

    def refresh_list(self, items=None):
        if not hasattr(self, "tree"): return
        for i in self.tree.get_children(): self.tree.delete(i)
        items = self.parcels if items is None else items
        for p in items:
            self.tree.insert("", "end", iid=str(self.parcels.index(p)), values=(
                p["track"],p["sname"],p["rname"],p["rcity"],p["weight"],
                p["delivery"],f'{p["cost"]:,.2f}',p["date"],p["status"]))
        cities = ["Все"] + sorted({p["rcity"] for p in self.parcels})
        self.city_box["values"] = cities

    def selected_parcel(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Выбор отправления","Сначала выберите посылку в таблице.")
            return None
        return self.parcels[int(sel[0])]

    def apply_filters(self):
        query = self.search_var.get().lower().strip()
        status, city, delivery = self.filter_status.get(), self.filter_city.get(), self.filter_delivery.get()
        rows = [p for p in self.parcels if
            (not query or any(query in str(p.get(k,"")).lower() for k in ("track","sname","rname","sphone","rphone")))
            and (status=="Все" or p["status"]==status)
            and (city=="Все" or p["rcity"]==city)
            and (delivery=="Все" or p["delivery"]==delivery)]
        self.refresh_list(rows)

    def reset_filters(self):
        self.search_var.set(""); self.filter_status.set("Все")
        self.filter_city.set("Все"); self.filter_delivery.set("Все")
        self.refresh_list()

    def sort_tree(self, col):
        mapping = {"date":"date","cost":"cost","weight":"weight"}
        if col not in mapping: return
        key = mapping[col]
        try:
            self.parcels.sort(key=lambda p: float(p[key]) if key in ("cost","weight")
                              else datetime.strptime(p[key],"%d.%m.%Y %H:%M"))
        except (ValueError, KeyError):
            self.parcels.sort(key=lambda p:str(p.get(key,"")))
        self.save_data(); self.refresh_list()

    def build_status(self):
        box = self.section(self.status_tab,"Изменение статуса отправления")
        box.pack(fill="x",padx=35,pady=30)
        tk.Label(box,text="Трек-номер:",bg="white").grid(row=0,column=0,padx=8,pady=12,sticky="w")
        self.status_track = tk.StringVar()
        ttk.Entry(box,textvariable=self.status_track,width=28).grid(row=0,column=1,padx=8,pady=12)
        tk.Label(box,text="Новый статус:",bg="white").grid(row=1,column=0,padx=8,pady=12,sticky="w")
        self.new_status = tk.StringVar(value=STATUSES[1])
        ttk.Combobox(box,textvariable=self.new_status,values=STATUSES,state="readonly",width=26).grid(row=1,column=1,padx=8,pady=12)
        tk.Label(box,text="Примечание / причина:",bg="white").grid(row=2,column=0,padx=8,pady=12,sticky="w")
        self.status_note = tk.StringVar()
        ttk.Entry(box,textvariable=self.status_note,width=55).grid(row=2,column=1,padx=8,pady=12)
        self.style_button(box,"Сохранить статус",self.change_status).grid(row=3,column=0,columnspan=2,pady=15)
        tk.Label(self.status_tab,text="Для статуса «Отменена» обязательно укажите причину.",
                 bg="#edf4fa",fg="#526b80").pack()

    def find_track(self, track):
        return next((p for p in self.parcels if p["track"].lower()==track.lower().strip()),None)

    def change_status(self):
        track = self.status_track.get().strip()
        p = self.find_track(track)
        if not p:
            messagebox.showerror("Не найдено","Посылка с таким трек-номером не найдена."); return
        status = self.new_status.get()
        note = self.status_note.get().strip()
        if status == "Отменена" and not note:
            messagebox.showwarning("Нужна причина","Для отмены обязательно укажите причину."); return
        if p["status"] in ("Доставлена","Возвращена","Отменена"):
            messagebox.showwarning("Операция недоступна","Нельзя менять статус завершённого или отменённого отправления."); return
        now = datetime.now().strftime("%d.%m.%Y %H:%M")
        p["status"] = status
        if status == "Отменена": p["cancel_reason"] = note
        p.setdefault("history",[]).append({"status":status,"date":now,"note":note})
        self.save_data(); self.refresh_all()
        messagebox.showinfo("Готово",f"Статус посылки {track} изменён на «{status}».")
        self.status_note.set("")

    def build_tracking(self):
        box = self.section(self.track_tab,"Отслеживание отправления")
        box.pack(fill="x",padx=30,pady=20)
        tk.Label(box,text="Введите трек-номер:",bg="white").pack(side="left",padx=8)
        self.track_query = tk.StringVar()
        ttk.Entry(box,textvariable=self.track_query,width=28).pack(side="left",padx=8)
        self.style_button(box,"Найти посылку",self.track_parcel).pack(side="left",padx=8)
        self.track_result = tk.Frame(self.track_tab,bg="#edf4fa")
        self.track_result.pack(fill="both",expand=True,padx=30,pady=5)

    def track_parcel(self):
        for w in self.track_result.winfo_children(): w.destroy()
        p = self.find_track(self.track_query.get())
        if not p:
            messagebox.showerror("Не найдено","Посылка с таким трек-номером не найдена."); return
        info = self.section(self.track_result,"Информация об отправлении")
        info.pack(fill="x",pady=5)
        values = [("Трек-номер",p["track"]),("Отправитель",p["sname"]),
                  ("Получатель",p["rname"]),("Город назначения",p["rcity"]),
                  ("Вес",f'{p["weight"]} кг'),("Способ доставки",p["delivery"]),
                  ("Стоимость",f'{p["cost"]:,.2f} тг'),("Текущий статус",p["status"]),
                  ("Последнее изменение",p.get("history",[{}])[-1].get("date","")),
                  ("Предполагаемая дата доставки",p["eta"])]
        for i,(k,v) in enumerate(values):
            tk.Label(info,text=k+":",bg="white",font=("Segoe UI",9,"bold")).grid(row=i//2,column=(i%2)*2,sticky="w",padx=8,pady=5)
            tk.Label(info,text=v,bg="white",fg="#286699").grid(row=i//2,column=(i%2)*2+1,sticky="w",padx=8,pady=5)
        hist = self.section(self.track_result,"История перемещения")
        hist.pack(fill="both",expand=True,pady=8)
        for h in p.get("history",[]):
            tk.Label(hist,text=f'{h.get("date","")}  —  {h.get("status","")}  {h.get("note","")}',
                     bg="white",anchor="w").pack(fill="x",pady=3)

    def show_history(self):
        p = self.selected_parcel()
        if not p: return
        win = tk.Toplevel(self.root); win.title("История статусов — "+p["track"]); win.geometry("650x400")
        tk.Label(win,text=f'История отправления {p["track"]}',font=("Segoe UI",13,"bold")).pack(pady=12)
        tree = ttk.Treeview(win,columns=("date","status","note"),show="headings")
        for c,t,w in [("date","Дата и время",150),("status","Статус",170),("note","Примечание",300)]:
            tree.heading(c,text=t); tree.column(c,width=w)
        tree.pack(fill="both",expand=True,padx=12,pady=12)
        for h in p.get("history",[]): tree.insert("","end",values=(h.get("date"),h.get("status"),h.get("note")))

    def edit_parcel(self):
        p = self.selected_parcel()
        if not p: return
        if p["status"] in ("Отправлена","В пути","Прибыла","Передана курьеру","Готова к выдаче","Доставлена","Возвращена","Отменена"):
            messagebox.showwarning("Редактирование запрещено","Данные можно менять только до статуса «Отправлена»."); return
        win = tk.Toplevel(self.root); win.title("Редактирование посылки"); win.geometry("600x600")
        win.transient(self.root); win.grab_set()
        vars_ = {}
        editable = [("Ф.И.О. отправителя","sname"),("Телефон отправителя","sphone"),
                    ("Город отправителя","scity"),("Адрес отправителя","saddress"),
                    ("Почта отправителя","semail"),("Ф.И.О. получателя","rname"),
                    ("Телефон получателя","rphone"),("Город получателя","rcity"),
                    ("Адрес получателя","raddress"),("Почта получателя","remail"),
                    ("Наименование","item"),("Вес (кг)","weight"),("Объявленная стоимость","declared")]
        for label,key in editable:
            row=tk.Frame(win); row.pack(fill="x",padx=12,pady=4)
            tk.Label(row,text=label,width=23,anchor="w").pack(side="left")
            vars_[key]=tk.StringVar(value=str(p.get(key,"")))
            ttk.Entry(row,textvariable=vars_[key],width=42).pack(side="left")
        def save():
            for key,var in vars_.items():
                value=var.get().strip()
                if not value:
                    messagebox.showwarning("Ошибка","Поля не должны быть пустыми.",parent=win); return
                if key in ("weight","declared"):
                    try:
                        num=float(value.replace(",","."))
                        if num < 0 or (key=="weight" and num==0): raise ValueError
                        p[key]=num
                    except ValueError:
                        messagebox.showwarning("Ошибка","Проверьте числовые значения.",parent=win); return
                else: p[key]=value
            p["cost"]=self.cost_for(p)
            win.destroy(); self.save_data(); self.refresh_all()
            messagebox.showinfo("Сохранено","Данные посылки обновлены.")
        self.style_button(win,"Сохранить изменения",save).pack(pady=12)

    def delete_parcel(self):
        p=self.selected_parcel()
        if not p:return
        if p["status"] in ("Отправлена","В пути","Прибыла","Передана курьеру","Готова к выдаче","Доставлена"):
            messagebox.showwarning("Удаление запрещено","Нельзя удалять отправленные и доставленные посылки.");return
        if messagebox.askyesno("Подтверждение удаления",f'Удалить посылку {p["track"]}?'):
            self.parcels.remove(p);self.save_data();self.refresh_all()

    def build_reports(self):
        period=self.section(self.report_tab,"Отчёт за период")
        period.pack(fill="x",padx=25,pady=18)
        tk.Label(period,text="Дата начала (ДД.ММ.ГГГГ):",bg="white").grid(row=0,column=0,padx=8,pady=10)
        self.date_from=tk.StringVar(value="01.01.2000")
        ttk.Entry(period,textvariable=self.date_from,width=15).grid(row=0,column=1,padx=8)
        tk.Label(period,text="Дата окончания (ДД.ММ.ГГГГ):",bg="white").grid(row=0,column=2,padx=8)
        self.date_to=tk.StringVar(value=datetime.now().strftime("%d.%m.%Y"))
        ttk.Entry(period,textvariable=self.date_to,width=15).grid(row=0,column=3,padx=8)
        self.style_button(period,"Сформировать отчёт",self.make_report).grid(row=0,column=4,padx=10)
        self.report_text=tk.Text(self.report_tab,height=20,font=("Consolas",10),wrap="word")
        self.report_text.pack(fill="both",expand=True,padx=25,pady=10)
        bottom=tk.Frame(self.report_tab,bg="#edf4fa");bottom.pack(fill="x",padx=25,pady=8)
        self.style_button(bottom,"Создать резервную копию",self.backup).pack(side="left")
        self.style_button(bottom,"Экспорт отчёта в TXT",self.export_report).pack(side="left",padx=8)
        self.make_report()

    def make_report(self):
        try:
            start=datetime.strptime(self.date_from.get(),"%d.%m.%Y")
            end=datetime.strptime(self.date_to.get(),"%d.%m.%Y")+timedelta(days=1)
            if start>=end: raise ValueError
        except ValueError:
            messagebox.showwarning("Неверный период","Введите корректные даты ДД.ММ.ГГГГ; начало должно быть раньше окончания.");return
        rows=[]
        for p in self.parcels:
            try:
                dt=datetime.strptime(p["date"],"%d.%m.%Y %H:%M")
                if start<=dt<end: rows.append(p)
            except (ValueError,KeyError): continue
        delivered=sum(p["status"]=="Доставлена" for p in rows)
        cancelled=sum(p["status"]=="Отменена" for p in rows)
        returned=sum(p["status"]=="Возвращена" for p in rows)
        total_cost=sum(float(p.get("cost",0)) for p in rows)
        avg_weight=sum(float(p.get("weight",0)) for p in rows)/len(rows) if rows else 0
        lines=["ОТЧЁТ ПО СИСТЕМЕ ДОСТАВКИ ПОСЫЛОК",
               f"Период: {self.date_from.get()} — {self.date_to.get()}",
               "="*54,f"Всего отправлений: {len(rows)}",
               f"Доставлено: {delivered}",f"Отменено: {cancelled}",
               f"Возвращено: {returned}",f"Общая стоимость доставок: {total_cost:,.2f} тг",
               f"Средний вес: {avg_weight:.2f} кг","","СТАТИСТИКА ПО СТАТУСАМ:"]
        for status in STATUSES:
            lines.append(f"  {status}: {sum(p['status']==status for p in rows)}")
        lines += ["","ОБЩАЯ СТАТИСТИКА ПО ВСЕМ ЗАПИСЯМ:"]
        for status in STATUSES:
            lines.append(f"  {status}: {sum(p['status']==status for p in self.parcels)}")
        self.report_content="\n".join(lines)
        self.report_text.delete("1.0","end");self.report_text.insert("1.0",self.report_content)

    def backup(self):
        if not DATA_FILE.exists():
            self.save_data()
        try:
            folder=Path("backups");folder.mkdir(exist_ok=True)
            target=folder/f'parcels_backup_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json'
            shutil.copy2(DATA_FILE,target)
            messagebox.showinfo("Резервная копия",f"Копия создана:\n{target.resolve()}")
        except OSError as e: messagebox.showerror("Ошибка резервирования",str(e))

    def export_report(self):
        path=filedialog.asksaveasfilename(defaultextension=".txt",
                filetypes=[("Текстовый файл","*.txt")],initialfile="Отчёт_доставки.txt")
        if not path:return
        try:
            Path(path).write_text(getattr(self,"report_content",""),encoding="utf-8")
            messagebox.showinfo("Экспорт","Отчёт успешно сохранён.")
        except OSError as e:messagebox.showerror("Ошибка экспорта",str(e))

    def refresh_all(self):
        if hasattr(self,"tree"): self.refresh_list()
        if hasattr(self,"report_text"): self.make_report()

if __name__ == "__main__":
    root=tk.Tk()
    app=ParcelApp(root)
    root.mainloop()
