import tkinter as tk
from tkinter import messagebox, filedialog
import json
import datetime
import threading
import time
import os

# Файл для збереження бази даних (Lab 2 Requirement: DCN 04 - Автономність)
DB_FILE = "notes_db.json"

class Note:
    """Клас, що описує структуру нотатки (Lab 3: Class Diagram)"""
    def __init__(self, title, content, is_done=False, reminder_time=None):
        self.title = title
        self.content = content
        self.is_done = is_done
        self.reminder_time = reminder_time  # Формат: "HH:MM"

    def to_dict(self):
        return {
            "title": self.title,
            "content": self.content,
            "is_done": self.is_done,
            "reminder_time": self.reminder_time
        }

    @staticmethod
    def from_dict(data):
        return Note(data["title"], data["content"], data["is_done"], data.get("reminder_time"))

class SmartNotesApp:
    def __init__(self, root):
        self.root = root
        self.root.title("SmartNotes - Lab Project")
        self.root.geometry("600x500")

        self.notes = []
        self.load_notes()

        # --- UI COMPONENTS (Lab 4: GUI Implementation) ---
        
        # Ліва панель (Список)
        self.left_frame = tk.Frame(root, width=200, bg="#f0f0f0")
        self.left_frame.pack(side=tk.LEFT, fill=tk.Y)

        self.listbox = tk.Listbox(self.left_frame, font=("Arial", 12))
        self.listbox.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        self.listbox.bind("<<ListboxSelect>>", self.on_select_note)

        # Кнопки управління
        btn_frame = tk.Frame(self.left_frame)
        btn_frame.pack(fill=tk.X)
        tk.Button(btn_frame, text="+ Нова", command=self.new_note, bg="#d9ffcc").pack(side=tk.LEFT, expand=True, fill=tk.X)
        tk.Button(btn_frame, text="🗑 Видалити", command=self.delete_note, bg="#ffcccc").pack(side=tk.LEFT, expand=True, fill=tk.X)

        # Права панель (Редактор)
        self.right_frame = tk.Frame(root, bg="white")
        self.right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        tk.Label(self.right_frame, text="Заголовок:", bg="white").pack(anchor="w", padx=10, pady=(10, 0))
        self.entry_title = tk.Entry(self.right_frame, font=("Arial", 14, "bold"))
        self.entry_title.pack(fill=tk.X, padx=10, pady=5)

        tk.Label(self.right_frame, text="Текст нотатки:", bg="white").pack(anchor="w", padx=10)
        self.text_content = tk.Text(self.right_frame, font=("Arial", 12), height=15)
        self.text_content.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        # Панель функцій (Нагадування та Викреслення)
        action_frame = tk.Frame(self.right_frame, bg="#e6e6e6", height=50)
        action_frame.pack(fill=tk.X, side=tk.BOTTOM)

        # Поле для часу (Нагадування)
        tk.Label(action_frame, text="Час (HH:MM):", bg="#e6e6e6").pack(side=tk.LEFT, padx=5)
        self.entry_time = tk.Entry(action_frame, width=8)
        self.entry_time.pack(side=tk.LEFT, padx=5)
        
        # Кнопки дій
        tk.Button(action_frame, text="💾 Зберегти", command=self.save_current_note).pack(side=tk.RIGHT, padx=10, pady=10)
        
        # Кнопка "Mark as Done" (Lab 2: DCF 03)
        self.btn_done = tk.Button(action_frame, text="✅ Викреслити", command=self.toggle_done)
        self.btn_done.pack(side=tk.RIGHT, padx=5)

        self.current_note_index = None
        self.refresh_list()

        # Запуск фонового потоку для перевірки нагадувань (Lab 3: NotificationService)
        self.stop_threads = False
        self.reminder_thread = threading.Thread(target=self.check_reminders_loop)
        self.reminder_thread.daemon = True
        self.reminder_thread.start()

    # --- LOGIC METHODS ---

    def new_note(self):
        self.current_note_index = None
        self.entry_title.delete(0, tk.END)
        self.text_content.delete("1.0", tk.END)
        self.entry_time.delete(0, tk.END)
        # Скидання стилю закреслення
        self.text_content.tag_remove("strike", "1.0", tk.END)

    def save_current_note(self):
        title = self.entry_title.get()
        content = self.text_content.get("1.0", tk.END).strip()
        time_str = self.entry_time.get().strip()
        
        if not title:
            messagebox.showwarning("Помилка", "Введіть заголовок!")
            return

        # Валідація часу
        if time_str and len(time_str) == 5:
            try:
                datetime.datetime.strptime(time_str, "%H:%M")
            except ValueError:
                messagebox.showerror("Помилка", "Невірний формат часу. Використовуйте HH:MM")
                return
        else:
            time_str = None

        note = Note(title, content, is_done=False, reminder_time=time_str)

        if self.current_note_index is not None:
            # Зберігаємо статус виконання при редагуванні
            note.is_done = self.notes[self.current_note_index].is_done
            self.notes[self.current_note_index] = note
        else:
            self.notes.append(note)

        self.save_to_file()
        self.refresh_list()
        self.new_note()

    def delete_note(self):
        if self.listbox.curselection():
            index = self.listbox.curselection()[0]
            del self.notes[index]
            self.save_to_file()
            self.refresh_list()
            self.new_note()

    def toggle_done(self):
        """Реалізація вимоги про візуальне викреслення (DCF 03)"""
        if self.current_note_index is not None:
            note = self.notes[self.current_note_index]
            note.is_done = not note.is_done  # Перемикач
            self.save_to_file()
            self.refresh_list()
            # Відобразити зміни в редакторі
            self.on_select_note(None)

    def on_select_note(self, event):
        if not self.listbox.curselection():
            if self.current_note_index is not None:
                # Це хак, щоб відновити вибір, якщо ми просто оновлюємо UI
                pass
            return
        
        try:
            index = self.listbox.curselection()[0]
            self.current_note_index = index
            note = self.notes[index]

            self.entry_title.delete(0, tk.END)
            self.entry_title.insert(0, note.title)
            
            self.text_content.delete("1.0", tk.END)
            self.text_content.insert("1.0", note.content)

            self.entry_time.delete(0, tk.END)
            if note.reminder_time:
                self.entry_time.insert(0, note.reminder_time)

            # Візуалізація закреслення в редакторі
            self.text_content.tag_config("strike", overstrike=True, foreground="gray")
            if note.is_done:
                self.text_content.tag_add("strike", "1.0", tk.END)
                self.btn_done.config(text="↩️ Відновити")
            else:
                self.text_content.tag_remove("strike", "1.0", tk.END)
                self.btn_done.config(text="✅ Викреслити")
                
        except IndexError:
            pass

    def refresh_list(self):
        self.listbox.delete(0, tk.END)
        for note in self.notes:
            status = "✅ " if note.is_done else ""
            time_lbl = f"⏰ {note.reminder_time}" if note.reminder_time else ""
            display_text = f"{status}{note.title} {time_lbl}"
            self.listbox.insert(tk.END, display_text)
            
            # Якщо нотатка виконана, робимо її сірою у списку
            if note.is_done:
                self.listbox.itemconfig(tk.END, {'fg': 'gray'})

    # --- STORAGE (Lab 2: DCN 04) ---
    def save_to_file(self):
        data = [note.to_dict() for note in self.notes]
        with open(DB_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=4)

    def load_notes(self):
        if os.path.exists(DB_FILE):
            try:
                with open(DB_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.notes = [Note.from_dict(item) for item in data]
            except:
                self.notes = []

    # --- NOTIFICATIONS (Lab 2: DCF 02) ---
    def check_reminders_loop(self):
        """Фоновий потік, що перевіряє час щохвилини"""
        while not self.stop_threads:
            now = datetime.datetime.now().strftime("%H:%M")
            for note in self.notes:
                if note.reminder_time == now and not note.is_done:
                    # Використовуємо after, щоб викликати GUI з головного потоку
                    self.root.after(0, lambda n=note: messagebox.showinfo(
                        "Нагадування ⏰", f"Час виконати: {n.title}\n\n{n.content}"
                    ))
                    # Щоб не спамити, можна скинути час або зробити прапорець "нагадав"
                    # Для простоти - просто чекаємо хвилину, щоб час змінився
            time.sleep(60) 

if __name__ == "__main__":
    root = tk.Tk()
    app = SmartNotesApp(root)
    root.mainloop()