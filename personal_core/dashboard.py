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
from .workspaces import Workspaces
from .share import Handoffs,share_db
from .apps import app_store
from .projects import git_summary
from .knowledge import Knowledge,SCOPES as KNOWLEDGE_SCOPES
from .experience import Experience
from .checkpoints import local_checkpoints
from .research_journal import ResearchJournal
from pathlib import Path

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
    p=tab("Предпочтения")
    vars={}
    for i,(key,values) in enumerate((k,v) for k,v in OPTIONS.items() if k!="tone"):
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
        save(profile_path(),old|values); status.set("Профиль сохранён локально")
    ttk.Button(p,text="Сохранить профиль",command=guard(save_profile)).grid(row=7,column=0,sticky="w",pady=18)
    ttk.Button(p,text="Перечитать",command=guard(reload_profile)).grid(row=7,column=1,sticky="w")
    ttk.Label(p,text="Характер и голос остаются штатными. Предпочтения применяются при вызове инструмента.",wraplength=550).grid(row=8,column=0,columnspan=2,sticky="w")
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
    wtab=tab("Проекты / файлы")
    workspaces=Workspaces(store)
    ws_scope=tk.StringVar(value="development"); ws_name=tk.StringVar(); ws_query=tk.StringVar()
    wbar=ttk.Frame(wtab); wbar.pack(fill="x")
    ttk.Combobox(wbar,textvariable=ws_scope,values=SCOPES,state="readonly",width=14).pack(side="left")
    chooser=ttk.Combobox(wbar,textvariable=ws_name,state="readonly",width=24); chooser.pack(side="left",padx=6)
    ttk.Entry(wbar,textvariable=ws_query,width=20).pack(side="left",padx=4)
    wtree=ttk.Treeview(wtab,columns=("path","bytes"),show="headings",height=8,selectmode="browse")
    wtree.heading("path",text="Файл"); wtree.heading("bytes",text="Байт")
    wtree.column("path",width=540); wtree.column("bytes",width=90,stretch=False)
    wtree.pack(fill="both",expand=True,pady=8)
    wt=tk.Text(wtab,height=6,wrap="word"); wt.pack(fill="both",expand=True)
    def refresh_workspaces():
        names=[r["name"] for r in workspaces.list(ws_scope.get())]
        chooser.configure(values=names)
        if ws_name.get() not in names: ws_name.set(names[0] if names else "")
        wtree.delete(*wtree.get_children()); wt.delete("1.0","end")
    def add_workspace():
        from tkinter import filedialog,simpledialog
        folder=filedialog.askdirectory(parent=root)
        if not folder: return
        label=simpledialog.askstring("Название","Короткое имя: a-z, 0-9, дефис",parent=root)
        if not label: return
        workspaces.add(ws_scope.get(),label,folder,"project"); refresh_workspaces(); ws_name.set(label)
    def scan_workspace():
        result=workspaces.scan(ws_scope.get(),ws_name.get(),ws_query.get())
        wtree.delete(*wtree.get_children()); wt.delete("1.0","end")
        for idx,row in enumerate(result["items"]):
            wtree.insert("","end",iid=str(idx),values=(row["path"],row["bytes"]))
        status.set("Поиск завершён" + (" • результаты ограничены" if result["truncated"] else ""))
    def preview_workspace():
        ids=wtree.selection()
        if not ids: return
        relative=wtree.item(ids[0],"values")[0]
        result=workspaces.preview(ws_scope.get(),ws_name.get(),relative)
        wt.delete("1.0","end"); wt.insert("1.0",result["text"])
    def share_preview():
        body=wt.get("1.0","end-1c")
        if not body.strip(): return
        if not messagebox.askyesno("Передача облачной Астре","Передать именно текст из редактора? Проверь, что в нём нет паролей, ключей, личных данных или данных клиентов. Одноразовый доступ на 10 минут.",parent=root): return
        h=Handoffs(Store(share_db())); draft=h.draft(body)
        h.approve(draft["id"],draft["hash"],confirmed=True)
        root.clipboard_clear(); root.clipboard_append("Получи выбранный текст через personal_read_handoff с handoff_id "+draft["id"])
        status.set("Одноразовый ID скопирован • вставь в чат Астры")
    def ws_change(_event=None): guard(refresh_workspaces)()
    for child in wbar.winfo_children():
        if isinstance(child,ttk.Combobox) and child is not chooser: child.bind("<<ComboboxSelected>>",ws_change)
    chooser.bind("<<ComboboxSelected>>",ws_change)
    wb=ttk.Frame(wtab); wb.pack(fill="x",pady=8)
    ttk.Button(wb,text="Добавить папку",command=guard(add_workspace)).pack(side="left")
    ttk.Button(wb,text="Поиск",command=guard(scan_workspace)).pack(side="left",padx=4)
    ttk.Button(wb,text="Предпросмотр",command=guard(preview_workspace)).pack(side="left",padx=4)
    ttk.Button(wb,text="Поделиться текстом",command=guard(share_preview)).pack(side="left",padx=4)
    guard(refresh_workspaces)()
    def project_summary():
        data=git_summary(workspaces,ws_scope.get(),ws_name.get())
        wt.delete("1.0","end"); wt.insert("1.0",json.dumps(data,ensure_ascii=False,indent=2))
    ttk.Button(wb,text="Git",command=guard(project_summary)).pack(side="left",padx=4)
    at=tab("Приложения")
    apps=app_store()
    atree=ttk.Treeview(at,columns=("alias","path"),show="headings",height=6,selectmode="browse")
    atree.heading("alias",text="Псевдоним"); atree.heading("path",text="Исполняемый файл")
    atree.column("alias",width=140,stretch=False); atree.column("path",width=500)
    atree.pack(fill="both",expand=True)
    ttk.Label(at,text="Запросы Астры • подтверждение запуска локально").pack(anchor="w",pady=(12,3))
    req=ttk.Treeview(at,columns=("alias","expires"),show="headings",height=5,selectmode="browse")
    req.heading("alias",text="Приложение"); req.heading("expires",text="Срок действия")
    req.pack(fill="both",expand=True)
    def refresh_apps():
        selected=req.selection()
        atree.delete(*atree.get_children())
        for row in apps.list(): atree.insert("","end",iid=row["alias"],values=(row["alias"],row["path"]))
        req.delete(*req.get_children())
        from datetime import datetime
        for row in apps.pending(): req.insert("","end",iid=row["id"],values=(row["alias"],datetime.fromtimestamp(row["expires"]).strftime("%H:%M:%S")))
        if selected and req.exists(selected[0]): req.selection_set(selected[0])
    def add_app():
        from tkinter import filedialog,simpledialog
        path=filedialog.askopenfilename(parent=root,filetypes=[("Windows executable","*.exe")])
        if not path: return
        alias=simpledialog.askstring("Псевдоним","Имя для Астры: a-z, 0-9, дефис",parent=root)
        if not alias: return
        if not messagebox.askyesno("Доверенное приложение","Добавить именно этот исполняемый файл? Регистрируй только проверенные программы.\n"+path,parent=root): return
        apps.add(alias,path,confirmed=True); refresh_apps()
    def remove_app():
        ids=atree.selection()
        if ids and messagebox.askyesno("Удалить разрешение","Убрать приложение из каталога и отозвать ожидающие запросы?",parent=root):
            apps.remove(ids[0]); refresh_apps()
    def approve_app():
        ids=req.selection()
        if not ids: return
        alias=req.item(ids[0],"values")[0]
        if not messagebox.askyesno("Запуск приложения","Открыть "+alias+"?",parent=root): return
        data=apps.approve(ids[0],confirmed=True); status.set("Результат запуска: "+data["status"]); refresh_apps()
    def reject_app():
        ids=req.selection()
        if ids: apps.reject(ids[0]); refresh_apps()
    ab=ttk.Frame(at); ab.pack(fill="x",pady=8)
    for label,fn in (("Добавить",add_app),("Удалить",remove_app),("Обновить",refresh_apps),("Запустить",approve_app),("Отклонить",reject_app)):
        ttk.Button(ab,text=label,command=guard(fn)).pack(side="left",padx=3)
    ttk.Label(at,text="Никаких произвольных команд. Запуск не гарантирует открытие окна.").pack(anchor="w")
    guard(refresh_apps)()
    kt=tab("Технический опыт")
    knowledge=Knowledge(store)
    ks=tk.StringVar(value="work")
    kbar=ttk.Frame(kt); kbar.pack(fill="x")
    kscope=ttk.Combobox(kbar,textvariable=ks,values=KNOWLEDGE_SCOPES,state="readonly",width=18); kscope.pack(side="left")
    ktree=ttk.Treeview(kt,columns=("symptom","state","share"),show="headings",height=7,selectmode="browse")
    for key,label in (("symptom","Симптом"),("state","Проверка"),("share","Доступ Астре")): ktree.heading(key,text=label)
    ktree.column("symptom",width=420); ktree.column("state",width=110,stretch=False); ktree.column("share",width=110,stretch=False)
    ktree.pack(fill="both",expand=True,pady=8)
    ktext=tk.Text(kt,height=9,wrap="word",state="disabled"); ktext.pack(fill="both",expand=True)
    records={}
    def display_lesson(row=None):
        ktext.configure(state="normal"); ktext.delete("1.0","end")
        if row:
            for field,label in (("symptom","Симптом"),("remedy","Решение"),("evidence","Доказательство")):
                ktext.insert("end",label+":\n"+row[field]+"\n\n")
            stats=row["outcomes"]
            ktext.insert("end",f"Результаты по отзывам: помогло — {stats['helped']}; не помогло — {stats['failed']}; не подошло — {stats['not_applicable']}\n")
        ktext.configure(state="disabled")
    def refresh_knowledge():
        ktree.delete(*ktree.get_children()); records.clear(); display_lesson()
        for row in knowledge.list_local(ks.get()):
            ident=str(row["id"]); records[ident]=row
            ktree.insert("","end",iid=ident,values=(row["symptom"][:120],row["state"],"Да" if row["published"] else "Нет"))
    def selected_lesson():
        ids=ktree.selection()
        if not ids: raise ValueError("Выбери запись")
        old=records[ids[0]]
        current=knowledge.inspect(ks.get(),old["id"])
        if old["scope"]!=ks.get() or current["hash"]!=old["hash"] or current["state"]!=old["state"]:
            refresh_knowledge(); raise ValueError("Запись изменилась; просмотри снова")
        return current
    def select_lesson(_event=None):
        ids=ktree.selection()
        display_lesson(records.get(ids[0]) if ids else None)
    def verify_lesson():
        row=selected_lesson()
        if row["state"]!="draft": raise ValueError("Только черновик")
        if not messagebox.askyesno("Проверка","Ты проверил решение и доказательства? Это не независимая автоматическая проверка.",parent=root): return
        Experience(store).review(ks.get(),row["id"],True,confirmed=True); refresh_knowledge()
    def reject_lesson():
        row=selected_lesson()
        if row["state"]!="draft": raise ValueError("Только черновик")
        if not messagebox.askyesno("Отклонить","Отклонить черновик?",parent=root): return
        Experience(store).review(ks.get(),row["id"],False,confirmed=True); refresh_knowledge()
    def publish_lesson():
        row=selected_lesson()
        if row["state"]!="verified": raise ValueError("Сначала проверь решение")
        if not messagebox.askyesno("Доступ облачной Астре","Разрешить повторное получение именно этой записи из любого чата с доступом к плагину? Проверь, что нет секретов и данных клиентов.",parent=root): return
        knowledge.publish(ks.get(),row["id"],row["hash"],confirmed=True); refresh_knowledge()
    def revoke_lesson():
        row=selected_lesson(); knowledge.revoke(ks.get(),row["id"]); refresh_knowledge()
    def reset_lesson_feedback():
        row=selected_lesson()
        if messagebox.askyesno("Отзывы","Сбросить оценки применимости этой записи?",parent=root):
            knowledge.clear_feedback(ks.get(),row["id"],confirmed=True); refresh_knowledge()
    kscope.bind("<<ComboboxSelected>>",lambda _e:guard(refresh_knowledge)())
    ktree.bind("<<TreeviewSelect>>",select_lesson)
    kb=ttk.Frame(kt); kb.pack(fill="x",pady=8)
    for label,fn in (("Обновить",refresh_knowledge),("Проверено",verify_lesson),("Отклонить",reject_lesson),("Доступ Астре",publish_lesson),("Отозвать",revoke_lesson),("Сброс оценок",reset_lesson_feedback)):
        ttk.Button(kb,text=label,command=guard(fn)).pack(side="left",padx=3)
    ttk.Label(kt,text="Только обезличенные рабочие знания. Доступ к личной памяти не выдаётся.").pack(anchor="w")
    guard(refresh_knowledge)()
    ct=tab("Контекст проектов")
    cp=local_checkpoints()
    ctree=ttk.Treeview(ct,columns=("alias","title","access","revision","autosave"),show="headings",selectmode="browse",height=7)
    for key,label in (("alias","Псевдоним"),("title","Название"),("access","Доступ"),("revision","Версия"),("autosave","Автосохранение")):
        ctree.heading(key,text=label)
    ctree.column("alias",width=120); ctree.column("title",width=300); ctree.column("access",width=70); ctree.column("revision",width=70); ctree.column("autosave",width=110)
    ctree.pack(fill="both",expand=True)
    ctext=tk.Text(ct,height=9,wrap="word",state="disabled"); ctext.pack(fill="both",expand=True,pady=8)
    def refresh_cp():
        ctree.delete(*ctree.get_children())
        ctext.configure(state="normal"); ctext.delete("1.0","end"); ctext.configure(state="disabled")
        for r in cp.list_local(): ctree.insert("","end",iid=r["alias"],values=(r["alias"],r["title"],"Да" if r["enabled"] else "Нет",r["revision"],"Да" if r["autosave"] else "Нет"))
    def cp_selection():
        ids=ctree.selection()
        if not ids: raise ValueError("Выбери проект")
        return ids[0]
    def cp_history(_event=None):
        ids=ctree.selection()
        if not ids: return
        ctext.configure(state="normal"); ctext.delete("1.0","end")
        for r in cp.history_local(ids[0]):
            ctext.insert("end","Версия "+str(r["revision"])+" • "+r["created_at"]+" • "+r["state"]+"\n"+r["summary"]+"\nСледующий шаг: "+r["next_step"]+"\nПрепятствия: "+r["blockers"]+"\n\n")
        ctext.configure(state="disabled")
    def cp_journal():
        alias=cp_selection()
        rows=ResearchJournal(cp).local_records(alias)
        ctext.configure(state="normal"); ctext.delete("1.0","end")
        for row in rows:
            ctext.insert("end",row["created_at"]+" • "+row["state"]+"\n"+row["query"]+"\n"+json.dumps(row["results"],ensure_ascii=False,indent=2)+"\n\n")
        if not rows: ctext.insert("end","Нет сохранённых поисковых запросов.")
        ctext.configure(state="disabled")
    def cp_add():
        from tkinter import simpledialog
        alias=simpledialog.askstring("Проект","Псевдоним: a-z, 0-9, дефис",parent=root)
        if not alias: return
        title=simpledialog.askstring("Проект","Несекретное название",parent=root)
        if not title: return
        if not messagebox.askyesno("Доступ к контексту","Разрешить Астре читать и сохранять несекретные краткие записи этого проекта по твоей просьбе? Они доступны из любого чата с плагином. Не сохраняй секреты.",parent=root): return
        cp.register(alias,title,confirmed=True); refresh_cp()
    def cp_toggle(enabled):
        alias=cp_selection()
        if messagebox.askyesno("Доступ к контексту",("Разрешить доступ к несекретным записям?" if enabled else "Отключить дальнейший доступ?"),parent=root):
            cp.set_enabled(alias,enabled,confirmed=True); refresh_cp()
    def cp_autosave(enabled):
        alias=cp_selection()
        if messagebox.askyesno("Автосохранение",("Разрешить Астре сохранять несекретные итоги текущей работы по этому проекту без отдельной просьбы? Не записывает историю чата." if enabled else "Отключить автосохранение этого проекта?"),parent=root):
            cp.set_autosave(alias,enabled,confirmed=True); refresh_cp()
    def cp_remove():
        alias=cp_selection()
        if messagebox.askyesno("Удалить","Удалить локальную историю этого проекта?",parent=root):
            cp.remove(alias,confirmed=True); refresh_cp()
    ctree.bind("<<TreeviewSelect>>",cp_history)
    cb=ttk.Frame(ct); cb.pack(fill="x")
    for label,fn in (("Добавить",cp_add),("Обновить",refresh_cp),("Журнал поиска",cp_journal),("Разрешить",lambda:cp_toggle(True)),("Отключить",lambda:cp_toggle(False)),("Удалить",cp_remove)):
        ttk.Button(cb,text=label,command=guard(fn)).pack(side="left",padx=3)
    ab=ttk.Frame(ct); ab.pack(fill="x")
    ttk.Button(ab,text="Автосохранение вкл.",command=guard(lambda:cp_autosave(True))).pack(side="left",padx=3)
    ttk.Button(ab,text="Автосохранение выкл.",command=guard(lambda:cp_autosave(False))).pack(side="left",padx=3)
    ttk.Label(ct,text="Краткие записи по просьбе или с отдельным разрешением автосохранения; исходные файлы не читаются.").pack(anchor="w",pady=6)
    guard(refresh_cp)()
    root.after(100,poll); root.mainloop()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db",default=str(config_dir()/"core.sqlite3"))
    a=p.parse_args(); launch(a.db)

if __name__=="__main__": main()
