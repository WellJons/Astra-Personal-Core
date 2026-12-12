"""Local desktop control panel. No web listener, no model invocation."""
import argparse
import json
import queue
import threading
from .profile import OPTIONS,config_dir,load,save,profile_path
from .store import Store,SCOPES
from .devices import Devices,KINDS
from .inventory import installed_apps
from .diagnostics import snapshot

LABELS={"language":"Язык","tone":"Стиль общения","detail":"Подробность","commands":"Формат команд","initiative":"Инициативность","diagnostics":"Передача диагностики Астре"}

def launch(db_path):
    import tkinter as tk
    from tkinter import ttk,messagebox
    store=Store(db_path); devices=Devices(store)
    root=tk.Tk(); root.title("Astra Personal Core • локальная панель"); root.geometry("920x680"); root.minsize(720,520)
    root.configure(background="#181620")
    style=ttk.Style(root); style.theme_use("clam")
    style.configure(".",font=("Segoe UI",10))
    style.configure("Title.TLabel",font=("Segoe UI",18,"bold"),foreground="#dbc3ef",background="#181620")
    ttk.Label(root,text="ASTRA / PERSONAL CORE",style="Title.TLabel").pack(anchor="w",padx=20,pady=(18,10))
    tabs=ttk.Notebook(root); tabs.pack(fill="both",expand=True,padx=16,pady=(0,12))
    status=tk.StringVar(value="Локальный режим • данные не отправляются в облако")
    ttk.Label(root,textvariable=status).pack(fill="x",padx=18,pady=(0,12))
    def tab(name):
        frame=ttk.Frame(tabs,padding=16); tabs.add(frame,text=name); return frame
    def guard(fn):
        def wrapped():
            try: fn()
            except Exception as exc: messagebox.showerror("Personal Core",str(exc),parent=root)
        return wrapped
    p=tab("Личность")
    vars={}
    for i,(key,values) in enumerate(OPTIONS.items()):
        ttk.Label(p,text=LABELS[key]).grid(row=i,column=0,sticky="w",pady=8,padx=(0,20))
        var=tk.StringVar(); vars[key]=var
        ttk.Combobox(p,textvariable=var,values=values,state="readonly",width=27).grid(row=i,column=1,sticky="w")
    def reload_profile():
        values=load()
        for key,var in vars.items(): var.set(values[key])
    def save_profile():
        values={k:v.get() for k,v in vars.items()}
        old=load()
        if values["diagnostics"]=="on" and old["diagnostics"]!="on" and not messagebox.askyesno("Передача данных","Разрешить Астре получать сведения об ОС и диске? Они могут обрабатываться облачной моделью.",parent=root): return
        save(profile_path(),values); status.set("Профиль сохранён локально")
    ttk.Button(p,text="Сохранить профиль",command=guard(save_profile)).grid(row=7,column=0,sticky="w",pady=18)
    ttk.Button(p,text="Перечитать",command=guard(reload_profile)).grid(row=7,column=1,sticky="w")
    ttk.Label(p,text="Предпочтения применяются, когда Астра вызывает наш инструмент.",wraplength=550).grid(row=8,column=0,columnspan=2,sticky="w")
    guard(reload_profile)()
    m=tab("Память")
    scope=tk.StringVar(value="personal"); query=tk.StringVar(); kind=tk.StringVar(value="note")
    toolbar=ttk.Frame(m); toolbar.pack(fill="x")
    ttk.Combobox(toolbar,textvariable=scope,values=SCOPES,state="readonly",width=15).pack(side="left")
    ttk.Entry(toolbar,textvariable=query).pack(side="left",fill="x",expand=True,padx=8)
    tree=ttk.Treeview(m,columns=("kind","body"),show="headings",height=9,selectmode="browse")
    tree.heading("kind",text="Тип"); tree.heading("body",text="Воспоминание")
    tree.column("kind",width=110,stretch=False); tree.column("body",width=520)
    tree.pack(fill="both",expand=True,pady=8)
    rows={}
    def refresh_memory():
        tree.delete(*tree.get_children()); rows.clear()
        for row in store.search(scope.get(),query.get()):
            ident=str(row["id"]); rows[ident]=row
            tree.insert("","end",iid=ident,values=(row["kind"],row["body"][:250].replace("\n"," ")))
        status.set("Показано до 50 результатов; только текущий профиль")
    ttk.Button(toolbar,text="Поиск",command=guard(refresh_memory)).pack(side="left")
    editor=tk.Text(m,height=5,wrap="word",undo=True); editor.pack(fill="x")
    def selected_memory(_event=None):
        ids=tree.selection()
        if ids and ids[0] in rows:
            editor.delete("1.0","end"); editor.insert("1.0",rows[ids[0]]["body"])
            kind.set(rows[ids[0]]["kind"])
    tree.bind("<<TreeviewSelect>>",selected_memory)
    def change_scope(_event=None):
        editor.delete("1.0","end"); kind.set("note"); guard(refresh_memory)()
    for child in toolbar.winfo_children():
        if isinstance(child,ttk.Combobox): child.bind("<<ComboboxSelected>>",change_scope)
    controls=ttk.Frame(m); controls.pack(fill="x",pady=8)
    ttk.Entry(controls,textvariable=kind,width=18).pack(side="left")
    def add_memory():
        store.remember(scope.get(),kind.get(),editor.get("1.0","end-1c")); editor.delete("1.0","end"); refresh_memory()
    def delete_memory():
        ids=tree.selection()
        if not ids: return
        row=rows.get(ids[0])
        if row and row["scope"]==scope.get() and messagebox.askyesno("Удалить","Удалить выбранное воспоминание из локальной базы?",parent=root):
            store.forget(scope.get(),row["id"]); editor.delete("1.0","end"); refresh_memory()
    ttk.Button(controls,text="Добавить как новое",command=guard(add_memory)).pack(side="left",padx=8)
    ttk.Button(controls,text="Удалить выбранное",command=guard(delete_memory)).pack(side="left")
    guard(refresh_memory)()
    d=tab("Устройства")
    devtree=ttk.Treeview(d,columns=("label","kind","alias"),show="headings",selectmode="browse")
    for key,label in (("label","Название"),("kind","Тип"),("alias","SSH alias")): devtree.heading(key,text=label)
    devtree.pack(fill="both",expand=True)
    def refresh_devices():
        devtree.delete(*devtree.get_children())
        for row in devices.list(): devtree.insert("","end",iid=row["id"],values=(row["label"],row["kind"],row["ssh_alias"] or ""))
    fields=ttk.Frame(d); fields.pack(fill="x",pady=10)
    name=tk.StringVar(); dtype=tk.StringVar(value="mac"); alias=tk.StringVar()
    for text,var in (("Название",name),("SSH alias (необязательно)",alias)):
        ttk.Label(fields,text=text).pack(side="left"); ttk.Entry(fields,textvariable=var,width=18).pack(side="left",padx=4)
    ttk.Combobox(fields,textvariable=dtype,values=KINDS,state="readonly",width=10).pack(side="left")
    def add_device():
        devices.add(name.get(),dtype.get(),alias.get() or None); name.set(""); alias.set(""); refresh_devices()
    def remove_device():
        ids=devtree.selection()
        if ids and messagebox.askyesno("Удалить","Убрать запись из каталога? Само устройство не изменится.",parent=root):
            devices.remove(ids[0]); refresh_devices()
    buttons=ttk.Frame(d); buttons.pack(fill="x")
    ttk.Button(buttons,text="Добавить устройство",command=guard(add_device)).pack(side="left")
    ttk.Button(buttons,text="Удалить запись",command=guard(remove_device)).pack(side="left",padx=8)
    ttk.Label(d,text="Каталог вручную. Не сканирует сеть и не хранит пароли.").pack(anchor="w",pady=6)
    guard(refresh_devices)()
    i=tab("Инвентаризация")
    output=tk.Text(i,wrap="none",state="disabled"); output.pack(fill="both",expand=True)
    results=queue.Queue(); busy=False
    def show(value):
        output.configure(state="normal"); output.delete("1.0","end"); output.insert("1.0",json.dumps(value,ensure_ascii=False,indent=2)); output.configure(state="disabled")
    def scan(fn):
        nonlocal busy
        if busy: return
        busy=True; status.set("Чтение локальных данных…")
        def worker():
            try: results.put((True,fn()))
            except Exception as exc: results.put((False,type(exc).__name__))
        threading.Thread(target=worker,daemon=True).start()
    def poll():
        nonlocal busy
        try:
            ok,value=results.get_nowait(); busy=False; show(value if ok else {"error":value}); status.set("Инвентаризация завершена • локально")
        except queue.Empty: pass
        root.after(100,poll)
    ib=ttk.Frame(i); ib.pack(fill="x",pady=8)
    ttk.Button(ib,text="Установленные программы",command=lambda:scan(installed_apps)).pack(side="left")
    ttk.Button(ib,text="Сведения о системе",command=lambda:scan(snapshot)).pack(side="left",padx=8)
    root.after(100,poll); root.mainloop()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db",default=str(config_dir()/"core.sqlite3"))
    a=p.parse_args(); launch(a.db)

if __name__=="__main__": main()
