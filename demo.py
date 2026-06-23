import tkinter as tk
from tkinter import messagebox
import pandas as pd
import datetime
import os


class LeitnerBox:
    def __init__(self, filename='leitner_data.xlsx'):
        self.filename = filename
        self.csv_fallback = os.path.splitext(filename)[0] + '.csv'
        self.demo_mode = False  # 🔹 حالت دمو (پیش‌فرض خاموش)

        if os.path.exists(self.filename):
            try:
                self.df = pd.read_excel(self.filename)
            except ModuleNotFoundError:
                print("⚠️ openpyxl نصب نیست → استفاده از CSV")
                if os.path.exists(self.csv_fallback):
                    self.df = pd.read_csv(self.csv_fallback)
                else:
                    self.df = self._empty_df()
        elif os.path.exists(self.csv_fallback):
            self.df = pd.read_csv(self.csv_fallback)
        else:
            self.df = self._empty_df()

        self._normalize_dataframe()

    def _empty_df(self):
        return pd.DataFrame(columns=['question', 'answer', 'box', 'last_review', 'next_review', 'interval_days'])

    def _normalize_dataframe(self):
        for col in ['question', 'answer', 'box', 'last_review', 'next_review', 'interval_days']:
            if col not in self.df.columns:
                self.df[col] = None

        for col in ['last_review', 'next_review']:
            self.df[col] = pd.to_datetime(self.df[col], errors='coerce').dt.date

        self.df['box'] = pd.to_numeric(self.df['box'], errors='coerce').fillna(0).astype(int)
        self.df['interval_days'] = pd.to_numeric(self.df['interval_days'], errors='coerce').fillna(1).astype(int)

    def add_question(self, question, answer):
        today = datetime.date.today()
        new_entry = {
            'question': question,
            'answer': answer,
            'box': 0,   # شروع از جعبه 0
            'last_review': today,
            'interval_days': 1,
            'next_review': today + datetime.timedelta(days=1)
        }
        self.df = pd.concat([self.df, pd.DataFrame([new_entry])], ignore_index=True)
        self.save()

    def get_due_cards(self):
        if self.demo_mode:  # 🔹 حالت دمو: همه کارت‌ها نمایش داده می‌شن
            return self.df
        today = datetime.date.today()
        mask = pd.to_datetime(self.df['next_review'], errors='coerce').dt.date <= (today + datetime.timedelta(days=1))
        return self.df[mask.fillna(False)]

    def update_card(self, idx, correct):
        today = datetime.date.today()
        row = self.df.loc[idx]
        if correct:
            new_box = min(int(row.get('box', 0)) + 1, 5)  # 0 تا 5
            new_interval = self.get_interval(new_box)
        else:
            new_box = 0
            new_interval = 1

        self.df.at[idx, 'box'] = new_box
        self.df.at[idx, 'last_review'] = today
        self.df.at[idx, 'interval_days'] = new_interval
        self.df.at[idx, 'next_review'] = today + datetime.timedelta(days=new_interval)
        self.save()
        return new_box

    def get_interval(self, box):
        intervals = {0: 1, 1: 1, 2: 2, 3: 4, 4: 8, 5: 16}
        return intervals.get(box, 1)

    def save(self):
        try:
            self.df.to_excel(self.filename, index=False)
        except ModuleNotFoundError:
            self.df.to_csv(self.csv_fallback, index=False)
            print(f"⚠️ ذخیره در CSV: {self.csv_fallback}")


class LeitnerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("جعبه لایتنر")
        self.box = LeitnerBox()

        self.current_card_index = None
        self.current_index_pos = 0
        self.due_cards = None
        self.mode_add = False
        self.mode_review = False

        self.setup_ui()

    def setup_ui(self):
        frame = tk.Frame(self.root, padx=20, pady=20)
        frame.pack()

        tk.Label(frame, text="سوال:", font=('Arial', 12)).pack(anchor="w")
        self.question_entry = tk.Text(frame, height=3, width=40, font=('Arial', 12))
        self.question_entry.pack(pady=5)

        tk.Label(frame, text="جواب:", font=('Arial', 12)).pack(anchor="w")
        self.answer_entry = tk.Text(frame, height=3, width=40, font=('Arial', 12))
        self.answer_entry.pack(pady=5)

        btn_frame = tk.Frame(frame)
        btn_frame.pack(pady=10)

        self.add_btn = tk.Button(btn_frame, text="فلش کارت جدید", width=20, command=self.toggle_add_mode)
        self.add_btn.grid(row=0, column=0, padx=5)

        self.review_btn = tk.Button(btn_frame, text="مرور", width=20, command=self.toggle_review_mode)
        self.review_btn.grid(row=0, column=1, padx=5)

        # حالت دمو
        self.demo_var = tk.BooleanVar()
        demo_check = tk.Checkbutton(frame, text="حالت دمو (نمایش همه کارت‌ها)", variable=self.demo_var, command=self.toggle_demo)
        demo_check.pack(pady=5)

        # نمایش تعداد کارت‌ها
        self.status_label = tk.Label(frame, text="کارت‌های باقی مانده: 0", font=('Arial', 12), fg="blue")
        self.status_label.pack(pady=10)

        # نمایش جعبه لایتنر (0 تا 5)
        self.canvas = tk.Canvas(frame, width=600, height=100, bg="white")
        self.canvas.pack(pady=10)
        self.draw_leitner_boxes()

    # ------------------ UI Elements ------------------
    def draw_leitner_boxes(self, highlight_box=None):
        self.canvas.delete("all")
        box_width = 80
        box_height = 60
        spacing = 15
        for i in range(6):  # جعبه‌های 0 تا 5
            x1 = 20 + i * (box_width + spacing)
            y1 = 20
            x2 = x1 + box_width
            y2 = y1 + box_height
            color = "lightgray"
            if highlight_box == i:
                color = "lightgreen"
            self.canvas.create_rectangle(x1, y1, x2, y2, fill=color, outline="black")
            self.canvas.create_text((x1 + x2) / 2, (y1 + y2) / 2, text=f"جعبه {i}", font=('Arial', 10))

    # ------------------ حالت دمو ------------------
    def toggle_demo(self):
        self.box.demo_mode = self.demo_var.get()
        if self.box.demo_mode:
            messagebox.showinfo("حالت دمو", "🔹 حالت دمو فعال شد: همه کارت‌ها هر روز مرور می‌شوند.")
        else:
            messagebox.showinfo("حالت دمو", "🔹 حالت واقعی فعال شد: مرور بر اساس تاریخ.")

    # ------------------ دکمه اضافه کردن ------------------
    def toggle_add_mode(self):
        if not self.mode_add:
            self.question_entry.delete("1.0", tk.END)
            self.answer_entry.delete("1.0", tk.END)
            self.add_btn.config(text="ذخیره")
            self.mode_add = True
        else:
            q = self.question_entry.get("1.0", tk.END).strip()
            a = self.answer_entry.get("1.0", tk.END).strip()
            if not q or not a:
                messagebox.showwarning("خطا", "سوال و جواب نباید خالی باشند.")
                return
            self.box.add_question(q, a)
            messagebox.showinfo("موفق", "فلش کارت ذخیره شد!")
            self.add_btn.config(text="فلش کارت جدید")
            self.mode_add = False
            self.draw_leitner_boxes()

    # ------------------ دکمه مرور ------------------
    def toggle_review_mode(self):
        if not self.mode_review:
            self.due_cards = self.box.get_due_cards().sort_values(by="next_review")
            if self.due_cards.empty:
                messagebox.showinfo("مرور", "امروز کارتی برای مرور ندارید.")
                return
            self.current_index_pos = 0
            self.current_card_index = self.due_cards.index[self.current_index_pos]
            self.show_question()
            self.update_status()
            self.review_btn.config(text="بررسی جواب")
            self.mode_review = True
        else:
            user_ans = self.answer_entry.get("1.0", tk.END).strip().lower()
            correct_ans = str(self.box.df.at[self.current_card_index, 'answer']).strip().lower()

            if user_ans == correct_ans:
                messagebox.showinfo("نتیجه", "جواب درست است!")
                box_num = self.box.update_card(self.current_card_index, True)
            else:
                messagebox.showinfo("نتیجه", f"جواب اشتباه است!\nجواب درست: {correct_ans}")
                box_num = self.box.update_card(self.current_card_index, False)

            self.draw_leitner_boxes(highlight_box=box_num)
            self.current_index_pos += 1
            self.update_status()

            if self.current_index_pos >= len(self.due_cards):
                messagebox.showinfo("مرور", "تمام کارت‌های امروز مرور شدند.")
                self.question_entry.delete("1.0", tk.END)
                self.answer_entry.delete("1.0", tk.END)
                self.review_btn.config(text="مرور")
                self.mode_review = False
                self.draw_leitner_boxes()
            else:
                self.current_card_index = self.due_cards.index[self.current_index_pos]
                self.show_question()

    def show_question(self):
        row = self.box.df.loc[self.current_card_index]
        self.question_entry.delete("1.0", tk.END)
        self.question_entry.insert(tk.END, row['question'])
        self.answer_entry.delete("1.0", tk.END)
        self.draw_leitner_boxes(highlight_box=row['box'])

    def update_status(self):
        remaining = len(self.due_cards) - self.current_index_pos
        self.status_label.config(text=f"کارت‌های باقی مانده: {remaining}")


if __name__ == "__main__":
    root = tk.Tk()
    app = LeitnerApp(root)
    root.mainloop()
