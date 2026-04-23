import tkinter as tk

class OutlierTracker:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Outlier $$$")
        self.root.attributes('-topmost', True)
        self.root.geometry("200x150")
        self.root.resizable(False, False)

        self.total = 0.0
        self.tasks = 0
        self.per_task = 2.52

        # Money display
        self.money_label = tk.Label(self.root, text="$0.00", font=("Arial", 24, "bold"), fg="green")
        self.money_label.pack(pady=5)

        # Tasks display
        self.tasks_label = tk.Label(self.root, text="0 tasks", font=("Arial", 12))
        self.tasks_label.pack()

        # Buttons frame
        btn_frame = tk.Frame(self.root)
        btn_frame.pack(pady=10)

        # Minus button
        minus_btn = tk.Button(btn_frame, text=" - ", font=("Arial", 16), width=3, command=self.subtract)
        minus_btn.pack(side=tk.LEFT, padx=10)

        # Plus button
        plus_btn = tk.Button(btn_frame, text=" + ", font=("Arial", 16, "bold"), width=3, command=self.add, bg="lightgreen")
        plus_btn.pack(side=tk.LEFT, padx=10)

        self.root.mainloop()

    def add(self):
        self.total += self.per_task
        self.tasks += 1
        self.update_display()

    def subtract(self):
        if self.tasks > 0:
            self.total -= self.per_task
            self.tasks -= 1
            self.update_display()

    def update_display(self):
        self.money_label.config(text=f"${self.total:.2f}")
        self.tasks_label.config(text=f"{self.tasks} tasks")

if __name__ == "__main__":
    OutlierTracker()
