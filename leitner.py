import tkinter as tk
from tkinter import messagebox, simpledialog
import pandas as pd
import datetime
import os

class LeitnerBox:
    def __init__(self, filename='leitner_data.xlsx'):
        self.filename = filename
        if os.path.exists(filename):
            self.df = pd.read_excel(filename)
        else:
            self.df = pd.DataFrame(columns=['question', 'answer', 'box', 'last_review', 'next_review', 'interval_days'])
    
    def add_question(self, question, answer):
        today = datetime.date.today()
        new_entry = {
            'question': question,
            'answer': answer,
            'box': 1,
            'last_review': today,
            'interval_days': 1,
            'next_review': today + datetime.timedelta(days=1)
        }
        self.df = pd.concat([self.df, pd.DataFrame([new_entry])], ignore_index=True)
        self.save()

    def get_due_cards(self):
        today = datetime.date.today()
        return self.df[self.df['next_review'] <= today+ datetime.timedelta(days=1)]

    def update_card(self, idx, correct):
        today = datetime.date.today()
        row = self.df.loc[idx]
        if correct:
            new_box = min(row['box'] + 1, 5)
            new_interval = self.get_interval(new_box)
        else:
            new_box = 1
            new_interval = 1

        self.df.at[idx, 'box'] = new_box
        self.df.at[idx, 'last_review'] = today
        self.df.at[idx, 'interval_days'] = new_interval
        self.df.at[idx, 'next_review'] = today + datetime.timedelta(days=new_interval)
        self.save()

    def get_interval(self, box):
        intervals = {
            1: 1,
            2: 2,
            3: 4,
            4: 8,
            5: 16
        }
        return intervals.get(box, 1)

    def save(self):
        self.df.to_excel(self.filename, index=False)

class LeitnerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("برنامه جعبه لایتنر")
        self.box = LeitnerBox()
        self.current_card_index = None
        self.due_cards = self.box.get_due_cards()
        self.setup_ui()

    def setup_ui(self):
        self.frame = tk.Frame(self.root, padx=20, pady=20)
        self.frame.pack()

        self.question_label = tk.Label(self.frame, text="برای شروع، سوال اضافه کنید یا مرور کنید.", font=('Arial', 14))
        self.question_label.pack(pady=10)

        self.answer_entry = tk.Entry(self.frame, font=('Arial', 14))
        self.answer_entry.pack(pady=5)

        self.check_btn = tk.Button(self.frame, text="بررسی جواب", command=self.check_answer)
        self.check_btn.pack(pady=5)
        self.check_btn.config(state='disabled')

        self.add_btn = tk.Button(self.frame, text="اضافه کردن سوال جدید", command=self.add_question)
        self.add_btn.pack(pady=10)

        self.review_btn = tk.Button(self.frame, text="مرور سوالات امروز", command=self.start_review)
        self.review_btn.pack(pady=10)

    def add_question(self):
        q = simpledialog.askstring("سوال جدید", "سوال را وارد کنید:")
        if not q:
            return
        a = simpledialog.askstring("جواب سوال", "جواب را وارد کنید:")
        if not a:
            return
        self.box.add_question(q, a)
        messagebox.showinfo("موفق", "سوال با موفقیت اضافه شد!")

    def start_review(self):
        self.due_cards = self.box.get_due_cards()
        if self.due_cards.empty:
            messagebox.showinfo("مرور", "امروز کارت جدیدی برای مرور ندارید.")
            return

        self.current_index_pos = 0
        self.current_card_index = self.due_cards.index[self.current_index_pos]
        self.show_card()

    def show_card(self):
        row = self.box.df.loc[self.current_card_index]
        self.question_label.config(text=f"سوال: {row['question']}")
        self.answer_entry.delete(0, tk.END)
        self.check_btn.config(state='normal')

    def check_answer(self):
        user_ans = self.answer_entry.get().strip().lower()
        correct_ans = str(self.box.df.at[self.current_card_index, 'answer']).strip().lower()

        if user_ans == correct_ans:
            messagebox.showinfo("نتیجه", "جواب درست است!")
            self.box.update_card(self.current_card_index, True)
        else:
            messagebox.showinfo("نتیجه", f"جواب اشتباه است!\nجواب درست: {correct_ans}")
            self.box.update_card(self.current_card_index, False)

        # برو کارت بعدی
        self.current_index_pos += 1
        if self.current_index_pos >= len(self.due_cards):
            messagebox.showinfo("مرور", "تمام کارت‌های امروز مرور شدند.")
            self.question_label.config(text="برای شروع، سوال اضافه کنید یا مرور کنید.")
            self.answer_entry.delete(0, tk.END)
            self.check_btn.config(state='disabled')
            self.current_card_index = None
        else:
            self.current_card_index = self.due_cards.index[self.current_index_pos]
            self.show_card()

if __name__ == "__main__":
    root = tk.Tk()
    app = LeitnerApp(root)
    root.mainloop()
