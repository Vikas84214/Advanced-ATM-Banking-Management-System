import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, scrolledtext
import sqlite3
import os
import sys
from datetime import datetime

from authentication import Authentication
from account import Account
from transaction import Transaction
from admin import Admin
from reports import Reports
from utils import (
    calculate_emi, calculate_simple_interest, calculate_compound_interest,
    calculate_fd_maturity, check_loan_eligibility, format_currency,
    convert_currency, get_current_datetime, check_password_strength
)

DB_PATH = "database.db"

COLORS = {
    "bg": "#1a1f2e",
    "card": "#242938",
    "accent": "#4f8ef7",
    "accent2": "#6c63ff",
    "success": "#2ecc71",
    "danger": "#e74c3c",
    "warning": "#f39c12",
    "text": "#e8eaf0",
    "subtext": "#8892a4",
    "border": "#2e3648",
    "entry_bg": "#1e2432",
    "hover": "#3a4158",
}

FONT_TITLE = ("Segoe UI", 18, "bold")
FONT_HEADING = ("Segoe UI", 13, "bold")
FONT_BODY = ("Segoe UI", 10)
FONT_BODY_BOLD = ("Segoe UI", 10, "bold")
FONT_SMALL = ("Segoe UI", 9)
FONT_MONO = ("Courier New", 10)
FONT_BIG = ("Segoe UI", 28, "bold")


def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS accounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            account_number TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            pin_hash TEXT NOT NULL,
            mobile TEXT NOT NULL,
            email TEXT NOT NULL,
            address TEXT NOT NULL,
            account_type TEXT DEFAULT 'Savings',
            balance REAL DEFAULT 0.0,
            created_at TEXT NOT NULL,
            is_locked INTEGER DEFAULT 0,
            login_attempts INTEGER DEFAULT 0,
            last_login TEXT,
            is_active INTEGER DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            account_number TEXT NOT NULL,
            transaction_id TEXT NOT NULL,
            type TEXT NOT NULL,
            amount REAL NOT NULL,
            balance_after REAL NOT NULL,
            description TEXT,
            timestamp TEXT NOT NULL,
            status TEXT DEFAULT 'SUCCESS'
        );
        CREATE TABLE IF NOT EXISTS login_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            account_number TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            success INTEGER NOT NULL,
            note TEXT
        );
    """)
    conn.commit()
    conn.close()


def styled_button(parent, text, command, color=None, width=18, font=None):
    c = color or COLORS["accent"]
    btn = tk.Button(
        parent, text=text, command=command,
        bg=c, fg="white", font=font or FONT_BODY_BOLD,
        relief="flat", bd=0, cursor="hand2",
        activebackground=COLORS["hover"], activeforeground="white",
        padx=14, pady=8, width=width
    )
    btn.bind("<Enter>", lambda e: btn.config(bg=COLORS["hover"]))
    btn.bind("<Leave>", lambda e: btn.config(bg=c))
    return btn


def styled_entry(parent, show=None, width=30):
    e = tk.Entry(parent, bg=COLORS["entry_bg"], fg=COLORS["text"],
                 insertbackground=COLORS["text"], relief="flat",
                 font=FONT_BODY, width=width, show=show or "")
    e.config(highlightthickness=1, highlightbackground=COLORS["border"], highlightcolor=COLORS["accent"])
    return e


def styled_label(parent, text, font=None, color=None, anchor="w"):
    return tk.Label(parent, text=text, bg=COLORS["card"], fg=color or COLORS["text"],
                    font=font or FONT_BODY, anchor=anchor)


def card_frame(parent, padx=18, pady=14):
    f = tk.Frame(parent, bg=COLORS["card"], relief="flat", bd=0)
    f.config(highlightthickness=1, highlightbackground=COLORS["border"])
    return f


class ATMApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Advanced ATM Banking Management System")
        self.geometry("1100x720")
        self.minsize(900, 600)
        self.configure(bg=COLORS["bg"])
        self.resizable(True, True)

        self.auth = Authentication(DB_PATH)
        self.account_manager = Account(DB_PATH)
        self.transaction_manager = Transaction(DB_PATH)
        self.admin_manager = Admin(DB_PATH)
        self.reports_manager = Reports(DB_PATH)

        self.current_account = None
        self.is_admin = False
        self.session_timer = None

        self._container = tk.Frame(self, bg=COLORS["bg"])
        self._container.pack(fill="both", expand=True)

        self.frames = {}
        self.show_login_screen()

    def clear_container(self):
        for w in self._container.winfo_children():
            w.destroy()

    def show_login_screen(self):
        if self.session_timer:
            self.after_cancel(self.session_timer)
        self.current_account = None
        self.is_admin = False
        self.clear_container()
        LoginScreen(self._container, self)

    def show_dashboard(self):
        self.clear_container()
        Dashboard(self._container, self)
        self._start_session_timer()

    def show_admin_dashboard(self):
        self.clear_container()
        AdminDashboard(self._container, self)

    def _start_session_timer(self):
        if self.session_timer:
            self.after_cancel(self.session_timer)
        self.session_timer = self.after(300000, self._session_timeout)

    def _session_timeout(self):
        messagebox.showwarning("Session Timeout", "Your session has expired due to inactivity.")
        self.auth.logout()
        self.show_login_screen()

    def logout(self):
        if self.session_timer:
            self.after_cancel(self.session_timer)
        self.auth.logout()
        self.show_login_screen()


class LoginScreen(tk.Frame):
    def __init__(self, parent, app: ATMApp):
        super().__init__(parent, bg=COLORS["bg"])
        self.pack(fill="both", expand=True)
        self.app = app
        self._build()

    def _build(self):
        outer = tk.Frame(self, bg=COLORS["bg"])
        outer.place(relx=0.5, rely=0.5, anchor="center")

        header = tk.Frame(outer, bg=COLORS["bg"])
        header.pack(pady=(0, 28))
        tk.Label(header, text="🏦", font=("Segoe UI", 36), bg=COLORS["bg"], fg=COLORS["accent"]).pack()
        tk.Label(header, text="Advanced ATM Banking System",
                 font=FONT_TITLE, bg=COLORS["bg"], fg=COLORS["text"]).pack(pady=(6, 2))
        tk.Label(header, text="Secure • Fast • Reliable",
                 font=FONT_SMALL, bg=COLORS["bg"], fg=COLORS["subtext"]).pack()

        card = card_frame(outer)
        card.pack(padx=0, pady=0, ipadx=32, ipady=24)

        nb = ttk.Notebook(card)
        nb.pack()

        self.style = ttk.Style()
        self.style.theme_use("clam")
        self.style.configure("TNotebook", background=COLORS["card"], borderwidth=0)
        self.style.configure("TNotebook.Tab", background=COLORS["border"], foreground=COLORS["subtext"],
                             padding=[14, 6], font=FONT_BODY)
        self.style.map("TNotebook.Tab", background=[("selected", COLORS["accent"])],
                       foreground=[("selected", "white")])

        login_tab = tk.Frame(nb, bg=COLORS["card"])
        create_tab = tk.Frame(nb, bg=COLORS["card"])
        forgot_tab = tk.Frame(nb, bg=COLORS["card"])
        admin_tab = tk.Frame(nb, bg=COLORS["card"])

        nb.add(login_tab, text="  Login  ")
        nb.add(create_tab, text="  New Account  ")
        nb.add(forgot_tab, text="  Forgot PIN  ")
        nb.add(admin_tab, text="  Admin  ")

        self._build_login_tab(login_tab)
        self._build_create_tab(create_tab)
        self._build_forgot_tab(forgot_tab)
        self._build_admin_tab(admin_tab)

    def _build_login_tab(self, parent):
        f = tk.Frame(parent, bg=COLORS["card"], padx=24, pady=18)
        f.pack()
        styled_label(f, "Account Number").grid(row=0, column=0, pady=(0, 4), sticky="w")
        self.acc_entry = styled_entry(f, width=32)
        self.acc_entry.grid(row=1, column=0, pady=(0, 12))
        styled_label(f, "ATM PIN").grid(row=2, column=0, pady=(0, 4), sticky="w")
        self.pin_entry = styled_entry(f, show="•", width=32)
        self.pin_entry.grid(row=3, column=0, pady=(0, 18))
        self.pin_entry.bind("<Return>", lambda e: self._do_login())
        btn = styled_button(f, "🔐  Login", self._do_login, width=32)
        btn.grid(row=4, column=0, pady=6)

    def _do_login(self):
        acc = self.acc_entry.get().strip()
        pin = self.pin_entry.get().strip()
        if not acc or not pin:
            messagebox.showerror("Error", "Please enter account number and PIN")
            return
        result = self.app.auth.login(acc, pin)
        if result["success"]:
            self.app.current_account = result["account"]
            self.app.show_dashboard()
        else:
            messagebox.showerror("Login Failed", result["message"])
            self.pin_entry.delete(0, "end")

    def _build_create_tab(self, parent):
        f = tk.Frame(parent, bg=COLORS["card"], padx=24, pady=12)
        f.pack()
        fields = [
            ("Full Name", False), ("Mobile (10-digit)", False),
            ("Email Address", False), ("Address", False),
            ("Initial Deposit (₹)", False), ("ATM PIN (4+ digits)", True),
            ("Confirm PIN", True),
        ]
        self.create_entries = {}
        for i, (label, secret) in enumerate(fields):
            styled_label(f, label).grid(row=i*2, column=0, sticky="w", pady=(4, 0))
            e = styled_entry(f, show="•" if secret else None, width=32)
            e.grid(row=i*2+1, column=0, pady=(0, 6))
            self.create_entries[label] = e

        acc_type_frame = tk.Frame(f, bg=COLORS["card"])
        acc_type_frame.grid(row=len(fields)*2, column=0, sticky="w", pady=(6, 4))
        styled_label(acc_type_frame, "Account Type:  ").pack(side="left")
        self.acc_type_var = tk.StringVar(value="Savings")
        for t in ["Savings", "Current", "Fixed"]:
            rb = tk.Radiobutton(acc_type_frame, text=t, variable=self.acc_type_var, value=t,
                                bg=COLORS["card"], fg=COLORS["text"], selectcolor=COLORS["entry_bg"],
                                activebackground=COLORS["card"], font=FONT_BODY)
            rb.pack(side="left", padx=6)

        styled_button(f, "📋  Create Account", self._do_create, width=32).grid(
            row=len(fields)*2+1, column=0, pady=10)

    def _do_create(self):
        e = self.create_entries
        name = e["Full Name"].get().strip()
        mobile = e["Mobile (10-digit)"].get().strip()
        email = e["Email Address"].get().strip()
        address = e["Address"].get().strip()
        dep_str = e["Initial Deposit (₹)"].get().strip()
        pin = e["ATM PIN (4+ digits)"].get().strip()
        pin2 = e["Confirm PIN"].get().strip()

        if not all([name, mobile, email, address, dep_str, pin, pin2]):
            messagebox.showerror("Error", "All fields are required"); return
        if pin != pin2:
            messagebox.showerror("Error", "PINs do not match"); return
        ok, msg = check_password_strength(pin)
        if not ok:
            messagebox.showerror("Weak PIN", msg); return
        try:
            dep = float(dep_str)
        except ValueError:
            messagebox.showerror("Error", "Invalid deposit amount"); return

        result = self.app.account_manager.create_account(
            name, pin, mobile, email, address, self.acc_type_var.get(), dep
        )
        if result["success"]:
            messagebox.showinfo("Success",
                f"Account created!\nYour Account Number: {result['account_number']}\n\nPlease note it down.")
            for entry in self.create_entries.values():
                entry.delete(0, "end")
        else:
            messagebox.showerror("Error", result["message"])

    def _build_forgot_tab(self, parent):
        f = tk.Frame(parent, bg=COLORS["card"], padx=24, pady=18)
        f.pack()
        fields = ["Account Number", "Registered Mobile", "New PIN", "Confirm New PIN"]
        self.forgot_entries = {}
        for i, label in enumerate(fields):
            styled_label(f, label).grid(row=i*2, column=0, sticky="w", pady=(4, 0))
            secret = "PIN" in label
            e = styled_entry(f, show="•" if secret else None, width=32)
            e.grid(row=i*2+1, column=0, pady=(0, 8))
            self.forgot_entries[label] = e
        styled_button(f, "🔄  Reset PIN", self._do_forgot, width=32).grid(row=len(fields)*2, column=0, pady=10)

    def _do_forgot(self):
        acc = self.forgot_entries["Account Number"].get().strip()
        mobile = self.forgot_entries["Registered Mobile"].get().strip()
        new_pin = self.forgot_entries["New PIN"].get().strip()
        confirm = self.forgot_entries["Confirm New PIN"].get().strip()
        if new_pin != confirm:
            messagebox.showerror("Error", "PINs do not match"); return
        ok, msg = check_password_strength(new_pin)
        if not ok:
            messagebox.showerror("Weak PIN", msg); return
        result = self.app.auth.forgot_pin(acc, mobile, new_pin)
        if result["success"]:
            messagebox.showinfo("Success", result["message"])
            for e in self.forgot_entries.values(): e.delete(0, "end")
        else:
            messagebox.showerror("Error", result["message"])

    def _build_admin_tab(self, parent):
        f = tk.Frame(parent, bg=COLORS["card"], padx=24, pady=28)
        f.pack()
        tk.Label(f, text="👤 Admin Portal", font=FONT_HEADING, bg=COLORS["card"], fg=COLORS["accent"]).pack(pady=(0, 16))
        styled_label(f, "Username").pack(anchor="w")
        self.admin_user = styled_entry(f, width=32); self.admin_user.pack(pady=(2, 10))
        styled_label(f, "Password").pack(anchor="w")
        self.admin_pass = styled_entry(f, show="•", width=32); self.admin_pass.pack(pady=(2, 14))
        styled_button(f, "🔑  Admin Login", self._do_admin_login, color=COLORS["accent2"], width=32).pack(pady=6)

    def _do_admin_login(self):
        result = self.app.admin_manager.login(self.admin_user.get().strip(), self.admin_pass.get().strip())
        if result["success"]:
            self.app.is_admin = True
            self.app.show_admin_dashboard()
        else:
            messagebox.showerror("Access Denied", result["message"])


class Dashboard(tk.Frame):
    def __init__(self, parent, app: ATMApp):
        super().__init__(parent, bg=COLORS["bg"])
        self.pack(fill="both", expand=True)
        self.app = app
        self.acc = app.current_account
        self._build()

    def _build(self):
        top = tk.Frame(self, bg=COLORS["card"], pady=12)
        top.pack(fill="x")
        tk.Label(top, text=f"  🏦 Advanced ATM Banking System", font=FONT_HEADING,
                 bg=COLORS["card"], fg=COLORS["accent"]).pack(side="left", padx=12)
        tk.Label(top, text=f"Welcome, {self.acc['name']}  |  A/C: {self.acc['account_number']}",
                 font=FONT_BODY, bg=COLORS["card"], fg=COLORS["subtext"]).pack(side="left", padx=8)
        styled_button(top, "🚪 Logout", self.app.logout, color=COLORS["danger"], width=12).pack(side="right", padx=12)

        main = tk.Frame(self, bg=COLORS["bg"])
        main.pack(fill="both", expand=True, padx=16, pady=14)

        sidebar = tk.Frame(main, bg=COLORS["card"], width=220)
        sidebar.pack(side="left", fill="y", padx=(0, 12))
        sidebar.pack_propagate(False)

        self.content = tk.Frame(main, bg=COLORS["bg"])
        self.content.pack(side="left", fill="both", expand=True)

        self._build_sidebar(sidebar)
        self._show_home()

    def _build_sidebar(self, parent):
        tk.Label(parent, text="MENU", font=("Segoe UI", 9, "bold"), bg=COLORS["card"],
                 fg=COLORS["subtext"], anchor="w").pack(fill="x", padx=14, pady=(16, 6))

        menus = [
            ("🏠 Home", self._show_home),
            ("💰 Balance", self._show_balance),
            ("⬆️  Deposit", self._show_deposit),
            ("⬇️  Withdraw", self._show_withdraw),
            ("⚡ Fast Cash", self._show_fast_cash),
            ("↔️  Transfer", self._show_transfer),
            ("📄 Mini Statement", self._show_mini_statement),
            ("📊 History", self._show_history),
            ("🔍 Search Txn", self._show_search_txn),
            ("💡 Bill Payments", self._show_bill_payments),
            ("📱 Mobile Recharge", self._show_recharge),
            ("🔗 UPI Payment", self._show_upi),
            ("📈 Fixed Deposit", self._show_fd_calc),
            ("🏦 Loan EMI", self._show_emi_calc),
            ("💱 Currency Convert", self._show_currency),
            ("👤 Account Details", self._show_account_details),
            ("✏️  Update Profile", self._show_update_profile),
            ("🔐 Change PIN", self._show_change_pin),
            ("📅 Login History", self._show_login_history),
            ("📑 Monthly Report", self._show_monthly_report),
            ("📤 Download Receipt", self._show_receipt),
        ]

        canvas = tk.Canvas(parent, bg=COLORS["card"], highlightthickness=0)
        scrollbar = tk.Scrollbar(parent, orient="vertical", command=canvas.yview)
        scroll_frame = tk.Frame(canvas, bg=COLORS["card"])

        scroll_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scroll_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        for label, cmd in menus:
            btn = tk.Button(scroll_frame, text=label, command=cmd, anchor="w",
                            bg=COLORS["card"], fg=COLORS["text"], font=FONT_BODY,
                            relief="flat", cursor="hand2", padx=14, pady=7, width=22)
            btn.pack(fill="x")
            btn.bind("<Enter>", lambda e, b=btn: b.config(bg=COLORS["hover"]))
            btn.bind("<Leave>", lambda e, b=btn: b.config(bg=COLORS["card"]))

    def _clear_content(self):
        for w in self.content.winfo_children():
            w.destroy()

    def _show_home(self):
        self._clear_content()
        f = tk.Frame(self.content, bg=COLORS["bg"])
        f.pack(fill="both", expand=True, padx=8)

        bal_result = self.app.account_manager.check_balance(self.acc["account_number"])
        summary = self.app.reports_manager.get_transaction_summary(self.acc["account_number"])

        tk.Label(f, text=f"Good day, {self.acc['name'].split()[0]}! 👋",
                 font=FONT_TITLE, bg=COLORS["bg"], fg=COLORS["text"]).pack(anchor="w", pady=(12, 4))
        tk.Label(f, text=get_current_datetime(), font=FONT_SMALL, bg=COLORS["bg"], fg=COLORS["subtext"]).pack(anchor="w")

        cards_row = tk.Frame(f, bg=COLORS["bg"])
        cards_row.pack(fill="x", pady=18)

        stats = [
            ("Current Balance", bal_result.get("formatted", "₹0.00"), COLORS["accent"]),
            ("Total Credited", format_currency(summary["total_credited"]), COLORS["success"]),
            ("Total Debited", format_currency(summary["total_debited"]), COLORS["danger"]),
            ("Daily Limit Left", format_currency(summary["daily_limit_remaining"]), COLORS["warning"]),
        ]
        for title, value, color in stats:
            card = card_frame(cards_row)
            card.pack(side="left", padx=6, pady=4, ipadx=16, ipady=14, fill="y")
            tk.Label(card, text=title, font=FONT_SMALL, bg=COLORS["card"], fg=COLORS["subtext"]).pack(anchor="w", padx=12, pady=(10, 2))
            tk.Label(card, text=value, font=("Segoe UI", 16, "bold"), bg=COLORS["card"], fg=color).pack(anchor="w", padx=12, pady=(0, 10))

        tk.Label(f, text="Recent Transactions", font=FONT_HEADING, bg=COLORS["bg"], fg=COLORS["text"]).pack(anchor="w", pady=(8, 6))
        txns = self.app.transaction_manager.get_mini_statement(self.acc["account_number"])
        if not txns:
            tk.Label(f, text="No transactions yet", font=FONT_BODY, bg=COLORS["bg"], fg=COLORS["subtext"]).pack(anchor="w")
        else:
            t_frame = card_frame(f)
            t_frame.pack(fill="x", pady=4)
            headers = ["Transaction ID", "Type", "Amount", "Description", "Date/Time"]
            for ci, h in enumerate(headers):
                tk.Label(t_frame, text=h, font=FONT_BODY_BOLD, bg=COLORS["card"],
                         fg=COLORS["subtext"], width=18, anchor="w").grid(row=0, column=ci, padx=10, pady=6)
            for ri, txn in enumerate(txns[:5], 1):
                color = COLORS["success"] if txn["type"] == "CREDIT" else COLORS["danger"]
                vals = [txn["transaction_id"], txn["type"],
                        format_currency(txn["amount"]), txn["description"][:24], txn["timestamp"]]
                for ci, val in enumerate(vals):
                    tk.Label(t_frame, text=val, font=FONT_BODY, bg=COLORS["card"],
                             fg=color if ci == 1 else COLORS["text"], width=18, anchor="w").grid(
                                 row=ri, column=ci, padx=10, pady=4)

    def _show_balance(self):
        self._clear_content()
        f = tk.Frame(self.content, bg=COLORS["bg"])
        f.pack(expand=True)
        result = self.app.account_manager.check_balance(self.acc["account_number"])
        tk.Label(f, text="Account Balance", font=FONT_TITLE, bg=COLORS["bg"], fg=COLORS["text"]).pack(pady=(40, 20))
        card = card_frame(f)
        card.pack(ipadx=48, ipady=28)
        tk.Label(card, text="Available Balance", font=FONT_BODY, bg=COLORS["card"], fg=COLORS["subtext"]).pack(pady=(14, 4))
        tk.Label(card, text=result.get("formatted", "₹0.00"), font=("Segoe UI", 32, "bold"),
                 bg=COLORS["card"], fg=COLORS["accent"]).pack(pady=(0, 6))
        tk.Label(card, text=f"A/C: {self.acc['account_number']}  |  {self.acc['account_type']}",
                 font=FONT_SMALL, bg=COLORS["card"], fg=COLORS["subtext"]).pack(pady=(0, 14))

    def _show_deposit(self):
        self._build_amount_action("Deposit Money", "⬆️  Deposit", self._do_deposit, COLORS["success"])

    def _show_withdraw(self):
        self._build_amount_action("Withdraw Money", "⬇️  Withdraw", self._do_withdraw, COLORS["danger"])

    def _build_amount_action(self, title, btn_label, cmd, color):
        self._clear_content()
        f = tk.Frame(self.content, bg=COLORS["bg"])
        f.pack(expand=True)
        tk.Label(f, text=title, font=FONT_TITLE, bg=COLORS["bg"], fg=COLORS["text"]).pack(pady=(32, 20))
        card = card_frame(f); card.pack(ipadx=32, ipady=20)
        styled_label(card, "Enter Amount (₹)").pack(anchor="w", padx=18, pady=(14, 4))
        self._amount_entry = styled_entry(card, width=28)
        self._amount_entry.pack(padx=18, pady=(0, 16))
        self._amount_entry.bind("<Return>", lambda e: cmd())
        self._action_cmd = cmd
        styled_button(card, btn_label, cmd, color=color, width=28).pack(padx=18, pady=(0, 14))
        self._action_result = tk.Label(card, text="", font=FONT_BODY, bg=COLORS["card"], fg=COLORS["success"])
        self._action_result.pack()

    def _do_deposit(self):
        try:
            amount = float(self._amount_entry.get().strip())
        except ValueError:
            messagebox.showerror("Error", "Enter a valid amount"); return
        result = self.app.transaction_manager.deposit(self.acc["account_number"], amount)
        if result["success"]:
            self._action_result.config(text=f"✅ {result['message']}\nNew Balance: {format_currency(result['balance'])}", fg=COLORS["success"])
            self._amount_entry.delete(0, "end")
        else:
            self._action_result.config(text=f"❌ {result['message']}", fg=COLORS["danger"])

    def _do_withdraw(self):
        try:
            amount = float(self._amount_entry.get().strip())
        except ValueError:
            messagebox.showerror("Error", "Enter a valid amount"); return
        result = self.app.transaction_manager.withdraw(self.acc["account_number"], amount)
        if result["success"]:
            self._action_result.config(text=f"✅ {result['message']}\nNew Balance: {format_currency(result['balance'])}", fg=COLORS["success"])
            self._amount_entry.delete(0, "end")
        else:
            self._action_result.config(text=f"❌ {result['message']}", fg=COLORS["danger"])

    def _show_fast_cash(self):
        self._clear_content()
        f = tk.Frame(self.content, bg=COLORS["bg"])
        f.pack(expand=True)
        tk.Label(f, text="⚡ Fast Cash", font=FONT_TITLE, bg=COLORS["bg"], fg=COLORS["text"]).pack(pady=(32, 20))
        amounts = [500, 1000, 2000, 5000, 10000, 20000]
        card = card_frame(f); card.pack(ipadx=28, ipady=20)
        tk.Label(card, text="Select Amount", font=FONT_HEADING, bg=COLORS["card"], fg=COLORS["text"]).pack(pady=(14, 12))
        row_f = tk.Frame(card, bg=COLORS["card"]); row_f.pack(padx=18)
        self._fc_result = tk.Label(card, text="", font=FONT_BODY, bg=COLORS["card"], fg=COLORS["success"])
        self._fc_result.pack(pady=8)
        for i, amt in enumerate(amounts):
            btn = styled_button(row_f, f"₹{amt:,}", lambda a=amt: self._do_fast_cash(a),
                                color=COLORS["accent2"], width=10)
            btn.grid(row=i//3, column=i%3, padx=8, pady=6)

    def _do_fast_cash(self, amount):
        result = self.app.transaction_manager.fast_cash(self.acc["account_number"], amount)
        if result["success"]:
            self._fc_result.config(text=f"✅ {result['message']}\nBalance: {format_currency(result['balance'])}", fg=COLORS["success"])
        else:
            self._fc_result.config(text=f"❌ {result['message']}", fg=COLORS["danger"])

    def _show_transfer(self):
        self._clear_content()
        f = tk.Frame(self.content, bg=COLORS["bg"])
        f.pack(expand=True)
        tk.Label(f, text="↔️  Transfer Money", font=FONT_TITLE, bg=COLORS["bg"], fg=COLORS["text"]).pack(pady=(28, 18))
        card = card_frame(f); card.pack(ipadx=28, ipady=18)
        styled_label(card, "Recipient Account Number").pack(anchor="w", padx=18, pady=(14, 4))
        self._to_acc = styled_entry(card, width=28); self._to_acc.pack(padx=18, pady=(0, 10))
        styled_label(card, "Amount (₹)").pack(anchor="w", padx=18, pady=(0, 4))
        self._transfer_amt = styled_entry(card, width=28); self._transfer_amt.pack(padx=18, pady=(0, 16))
        styled_button(card, "↔️  Transfer", self._do_transfer, width=28).pack(padx=18, pady=(0, 14))
        self._transfer_result = tk.Label(card, text="", font=FONT_BODY, bg=COLORS["card"])
        self._transfer_result.pack()

    def _do_transfer(self):
        to = self._to_acc.get().strip()
        try:
            amt = float(self._transfer_amt.get().strip())
        except ValueError:
            messagebox.showerror("Error", "Invalid amount"); return
        result = self.app.transaction_manager.transfer(self.acc["account_number"], to, amt)
        if result["success"]:
            self._transfer_result.config(text=f"✅ {result['message']}\nBalance: {format_currency(result['balance'])}", fg=COLORS["success"])
        else:
            self._transfer_result.config(text=f"❌ {result['message']}", fg=COLORS["danger"])

    def _show_txn_table(self, title, txns):
        self._clear_content()
        f = tk.Frame(self.content, bg=COLORS["bg"])
        f.pack(fill="both", expand=True, padx=8)
        tk.Label(f, text=title, font=FONT_TITLE, bg=COLORS["bg"], fg=COLORS["text"]).pack(anchor="w", pady=(14, 12))
        if not txns:
            tk.Label(f, text="No transactions found.", font=FONT_BODY, bg=COLORS["bg"], fg=COLORS["subtext"]).pack()
            return
        cols = ("ID", "Type", "Amount", "Balance After", "Description", "Date/Time")
        tree = ttk.Treeview(f, columns=cols, show="headings", height=18)
        self.style = ttk.Style()
        self.style.configure("Treeview", background=COLORS["card"], foreground=COLORS["text"],
                             fieldbackground=COLORS["card"], font=FONT_SMALL, rowheight=26)
        self.style.configure("Treeview.Heading", background=COLORS["border"], foreground=COLORS["text"],
                             font=FONT_BODY_BOLD)
        widths = [140, 70, 90, 100, 200, 140]
        for col, w in zip(cols, widths):
            tree.heading(col, text=col)
            tree.column(col, width=w, anchor="w")
        for txn in txns:
            tag = "cr" if txn["type"] == "CREDIT" else "dr"
            tree.insert("", "end", values=(
                txn["transaction_id"], txn["type"],
                format_currency(txn["amount"]), format_currency(txn["balance_after"]),
                txn["description"], txn["timestamp"]
            ), tags=(tag,))
        tree.tag_configure("cr", foreground="#2ecc71")
        tree.tag_configure("dr", foreground="#e74c3c")
        sb = ttk.Scrollbar(f, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=sb.set)
        tree.pack(side="left", fill="both", expand=True, pady=4)
        sb.pack(side="right", fill="y", pady=4)

    def _show_mini_statement(self):
        txns = self.app.transaction_manager.get_mini_statement(self.acc["account_number"])
        self._show_txn_table("📄 Mini Statement (Last 10)", txns)

    def _show_history(self):
        txns = self.app.transaction_manager.get_transaction_history(self.acc["account_number"])
        self._show_txn_table("📊 Transaction History", txns)

    def _show_search_txn(self):
        self._clear_content()
        f = tk.Frame(self.content, bg=COLORS["bg"])
        f.pack(fill="both", expand=True, padx=8)
        tk.Label(f, text="🔍 Search Transactions", font=FONT_TITLE, bg=COLORS["bg"], fg=COLORS["text"]).pack(anchor="w", pady=(14, 10))
        row = tk.Frame(f, bg=COLORS["bg"]); row.pack(fill="x", pady=(0, 10))
        self._search_entry = styled_entry(row, width=34); self._search_entry.pack(side="left", padx=(0, 10))
        styled_button(row, "🔍 Search", self._do_search, width=12).pack(side="left")
        self._search_frame = tk.Frame(f, bg=COLORS["bg"]); self._search_frame.pack(fill="both", expand=True)

    def _do_search(self):
        for w in self._search_frame.winfo_children(): w.destroy()
        q = self._search_entry.get().strip()
        if not q: return
        txns = self.app.transaction_manager.search_transaction(self.acc["account_number"], q)
        if not txns:
            tk.Label(self._search_frame, text="No results found.", bg=COLORS["bg"], fg=COLORS["subtext"], font=FONT_BODY).pack()
            return
        cols = ("ID", "Type", "Amount", "Description", "Date/Time")
        tree = ttk.Treeview(self._search_frame, columns=cols, show="headings", height=14)
        for col in cols:
            tree.heading(col, text=col)
            tree.column(col, width=150)
        for t in txns:
            tree.insert("", "end", values=(t["transaction_id"], t["type"], format_currency(t["amount"]), t["description"], t["timestamp"]))
        tree.pack(fill="both", expand=True)

    def _show_bill_payments(self):
        self._clear_content()
        f = tk.Frame(self.content, bg=COLORS["bg"])
        f.pack(expand=True)
        tk.Label(f, text="💡 Bill Payments", font=FONT_TITLE, bg=COLORS["bg"], fg=COLORS["text"]).pack(pady=(28, 18))
        card = card_frame(f); card.pack(ipadx=28, ipady=18)

        bill_types = ["Electricity", "Water", "Gas", "Internet", "DTH"]
        styled_label(card, "Bill Type").pack(anchor="w", padx=18, pady=(14, 4))
        self._bill_type = tk.StringVar(value="Electricity")
        combo = ttk.Combobox(card, textvariable=self._bill_type, values=bill_types, state="readonly",
                             font=FONT_BODY, width=28)
        combo.pack(padx=18, pady=(0, 10))
        styled_label(card, "Consumer/Biller ID").pack(anchor="w", padx=18, pady=(0, 4))
        self._biller_id = styled_entry(card, width=28); self._biller_id.pack(padx=18, pady=(0, 10))
        styled_label(card, "Amount (₹)").pack(anchor="w", padx=18, pady=(0, 4))
        self._bill_amt = styled_entry(card, width=28); self._bill_amt.pack(padx=18, pady=(0, 16))
        styled_button(card, "💡 Pay Bill", self._do_bill, width=28).pack(padx=18, pady=(0, 14))
        self._bill_result = tk.Label(card, text="", font=FONT_BODY, bg=COLORS["card"]); self._bill_result.pack()

    def _do_bill(self):
        btype = self._bill_type.get()
        bid = self._biller_id.get().strip()
        try:
            amt = float(self._bill_amt.get().strip())
        except ValueError:
            messagebox.showerror("Error", "Invalid amount"); return
        result = self.app.transaction_manager.pay_bill(self.acc["account_number"], btype, bid, amt)
        if result["success"]:
            self._bill_result.config(text=f"✅ {result['message']}", fg=COLORS["success"])
        else:
            self._bill_result.config(text=f"❌ {result['message']}", fg=COLORS["danger"])

    def _show_recharge(self):
        self._clear_content()
        f = tk.Frame(self.content, bg=COLORS["bg"])
        f.pack(expand=True)
        tk.Label(f, text="📱 Mobile Recharge", font=FONT_TITLE, bg=COLORS["bg"], fg=COLORS["text"]).pack(pady=(28, 18))
        card = card_frame(f); card.pack(ipadx=28, ipady=18)
        styled_label(card, "Mobile Number").pack(anchor="w", padx=18, pady=(14, 4))
        self._rch_mobile = styled_entry(card, width=28); self._rch_mobile.pack(padx=18, pady=(0, 10))
        operators = ["Jio", "Airtel", "BSNL", "Vi", "MTNL"]
        styled_label(card, "Operator").pack(anchor="w", padx=18, pady=(0, 4))
        self._rch_op = tk.StringVar(value="Jio")
        ttk.Combobox(card, textvariable=self._rch_op, values=operators, state="readonly",
                     font=FONT_BODY, width=28).pack(padx=18, pady=(0, 10))
        styled_label(card, "Amount (₹)").pack(anchor="w", padx=18, pady=(0, 4))
        self._rch_amt = styled_entry(card, width=28); self._rch_amt.pack(padx=18, pady=(0, 16))
        styled_button(card, "📱 Recharge", self._do_recharge, width=28).pack(padx=18, pady=(0, 14))
        self._rch_result = tk.Label(card, text="", font=FONT_BODY, bg=COLORS["card"]); self._rch_result.pack()

    def _do_recharge(self):
        mobile = self._rch_mobile.get().strip()
        op = self._rch_op.get()
        try:
            amt = float(self._rch_amt.get().strip())
        except ValueError:
            messagebox.showerror("Error", "Invalid amount"); return
        result = self.app.transaction_manager.mobile_recharge(self.acc["account_number"], mobile, op, amt)
        if result["success"]:
            self._rch_result.config(text=f"✅ {result['message']}", fg=COLORS["success"])
        else:
            self._rch_result.config(text=f"❌ {result['message']}", fg=COLORS["danger"])

    def _show_upi(self):
        self._clear_content()
        f = tk.Frame(self.content, bg=COLORS["bg"])
        f.pack(expand=True)
        tk.Label(f, text="🔗 UPI Payment", font=FONT_TITLE, bg=COLORS["bg"], fg=COLORS["text"]).pack(pady=(28, 18))
        card = card_frame(f); card.pack(ipadx=28, ipady=18)
        styled_label(card, "UPI ID (e.g. name@upi)").pack(anchor="w", padx=18, pady=(14, 4))
        self._upi_id = styled_entry(card, width=28); self._upi_id.pack(padx=18, pady=(0, 10))
        styled_label(card, "Amount (₹)").pack(anchor="w", padx=18, pady=(0, 4))
        self._upi_amt = styled_entry(card, width=28); self._upi_amt.pack(padx=18, pady=(0, 10))
        styled_label(card, "Note (optional)").pack(anchor="w", padx=18, pady=(0, 4))
        self._upi_note = styled_entry(card, width=28); self._upi_note.pack(padx=18, pady=(0, 16))
        styled_button(card, "🔗 Send Money", self._do_upi, width=28).pack(padx=18, pady=(0, 14))
        self._upi_result = tk.Label(card, text="", font=FONT_BODY, bg=COLORS["card"]); self._upi_result.pack()

    def _do_upi(self):
        upi = self._upi_id.get().strip()
        note = self._upi_note.get().strip()
        try:
            amt = float(self._upi_amt.get().strip())
        except ValueError:
            messagebox.showerror("Error", "Invalid amount"); return
        result = self.app.transaction_manager.upi_payment(self.acc["account_number"], upi, amt, note)
        if result["success"]:
            self._upi_result.config(text=f"✅ {result['message']}", fg=COLORS["success"])
        else:
            self._upi_result.config(text=f"❌ {result['message']}", fg=COLORS["danger"])

    def _show_fd_calc(self):
        self._clear_content()
        f = tk.Frame(self.content, bg=COLORS["bg"])
        f.pack(expand=True)
        tk.Label(f, text="📈 Fixed Deposit Calculator", font=FONT_TITLE, bg=COLORS["bg"], fg=COLORS["text"]).pack(pady=(28, 18))
        card = card_frame(f); card.pack(ipadx=28, ipady=18)
        fields = [("Principal Amount (₹)", "principal"), ("Annual Rate (%)", "rate"), ("Tenure (Years)", "years")]
        self._fd_entries = {}
        for label, key in fields:
            styled_label(card, label).pack(anchor="w", padx=18, pady=(10, 2))
            e = styled_entry(card, width=28); e.pack(padx=18, pady=(0, 6))
            self._fd_entries[key] = e
        self._fd_result = tk.Label(card, text="", font=FONT_BODY_BOLD, bg=COLORS["card"], fg=COLORS["accent"])
        styled_button(card, "📈 Calculate FD", self._do_fd_calc, width=28).pack(padx=18, pady=14)
        self._fd_result.pack(pady=8)

    def _do_fd_calc(self):
        try:
            p = float(self._fd_entries["principal"].get())
            r = float(self._fd_entries["rate"].get())
            y = float(self._fd_entries["years"].get())
        except ValueError:
            messagebox.showerror("Error", "Enter valid numbers"); return
        maturity = calculate_fd_maturity(p, r, y)
        interest = maturity - p
        self._fd_result.config(text=f"Maturity Amount: {format_currency(maturity)}\nInterest Earned: {format_currency(interest)}")

    def _show_emi_calc(self):
        self._clear_content()
        f = tk.Frame(self.content, bg=COLORS["bg"])
        f.pack(expand=True)
        tk.Label(f, text="🏦 Loan EMI Calculator", font=FONT_TITLE, bg=COLORS["bg"], fg=COLORS["text"]).pack(pady=(28, 18))
        card = card_frame(f); card.pack(ipadx=28, ipady=18)
        fields = [("Loan Amount (₹)", "loan"), ("Annual Interest Rate (%)", "rate"), ("Tenure (Months)", "months")]
        self._emi_entries = {}
        for label, key in fields:
            styled_label(card, label).pack(anchor="w", padx=18, pady=(10, 2))
            e = styled_entry(card, width=28); e.pack(padx=18, pady=(0, 6))
            self._emi_entries[key] = e
        self._emi_result = tk.Label(card, text="", font=FONT_BODY_BOLD, bg=COLORS["card"], fg=COLORS["accent"])
        styled_button(card, "🔢 Calculate EMI", self._do_emi_calc, width=28).pack(padx=18, pady=14)
        self._emi_result.pack(pady=8)

    def _do_emi_calc(self):
        try:
            loan = float(self._emi_entries["loan"].get())
            rate = float(self._emi_entries["rate"].get())
            months = int(self._emi_entries["months"].get())
        except ValueError:
            messagebox.showerror("Error", "Enter valid numbers"); return
        emi = calculate_emi(loan, rate, months)
        total = emi * months
        interest = total - loan
        self._emi_result.config(text=f"Monthly EMI: {format_currency(emi)}\nTotal Payment: {format_currency(total)}\nTotal Interest: {format_currency(interest)}")

    def _show_currency(self):
        self._clear_content()
        f = tk.Frame(self.content, bg=COLORS["bg"])
        f.pack(expand=True)
        tk.Label(f, text="💱 Currency Converter", font=FONT_TITLE, bg=COLORS["bg"], fg=COLORS["text"]).pack(pady=(28, 18))
        card = card_frame(f); card.pack(ipadx=28, ipady=18)
        currencies = ["INR", "USD", "EUR", "GBP", "JPY", "AED"]
        styled_label(card, "Amount").pack(anchor="w", padx=18, pady=(14, 4))
        self._cur_amt = styled_entry(card, width=28); self._cur_amt.pack(padx=18, pady=(0, 10))
        row = tk.Frame(card, bg=COLORS["card"]); row.pack(padx=18, pady=(0, 10))
        styled_label(row, "From: ").pack(side="left")
        self._cur_from = tk.StringVar(value="INR")
        ttk.Combobox(row, textvariable=self._cur_from, values=currencies, state="readonly", width=10).pack(side="left", padx=6)
        styled_label(row, "  To: ").pack(side="left")
        self._cur_to = tk.StringVar(value="USD")
        ttk.Combobox(row, textvariable=self._cur_to, values=currencies, state="readonly", width=10).pack(side="left", padx=6)
        self._cur_result = tk.Label(card, text="", font=FONT_BODY_BOLD, bg=COLORS["card"], fg=COLORS["accent"])
        styled_button(card, "💱 Convert", self._do_convert, width=28).pack(padx=18, pady=12)
        self._cur_result.pack(pady=8)

    def _do_convert(self):
        try:
            amt = float(self._cur_amt.get())
        except ValueError:
            messagebox.showerror("Error", "Invalid amount"); return
        converted = convert_currency(amt, self._cur_from.get(), self._cur_to.get())
        self._cur_result.config(text=f"{amt} {self._cur_from.get()} = {converted} {self._cur_to.get()}")

    def _show_account_details(self):
        self._clear_content()
        f = tk.Frame(self.content, bg=COLORS["bg"])
        f.pack(fill="both", expand=True, padx=16)
        tk.Label(f, text="👤 Account Details", font=FONT_TITLE, bg=COLORS["bg"], fg=COLORS["text"]).pack(anchor="w", pady=(14, 18))
        acc = self.app.account_manager.get_account(self.acc["account_number"])
        if not acc:
            return
        card = card_frame(f); card.pack(fill="x", padx=0, pady=4, ipadx=18, ipady=16)
        details = [
            ("Account Number", acc["account_number"]),
            ("Full Name", acc["name"]),
            ("Account Type", acc["account_type"]),
            ("Balance", format_currency(acc["balance"])),
            ("Mobile", acc["mobile"]),
            ("Email", acc["email"]),
            ("Address", acc["address"]),
            ("Account Status", "Active" if acc["is_active"] else "Closed"),
            ("Locked", "Yes" if acc["is_locked"] else "No"),
            ("Created On", acc["created_at"]),
            ("Last Login", acc["last_login"] or "Never"),
        ]
        for i, (label, value) in enumerate(details):
            row = tk.Frame(card, bg=COLORS["card"]); row.pack(fill="x", padx=18, pady=3)
            tk.Label(row, text=f"{label}:", font=FONT_BODY_BOLD, bg=COLORS["card"],
                     fg=COLORS["subtext"], width=18, anchor="w").pack(side="left")
            tk.Label(row, text=value, font=FONT_BODY, bg=COLORS["card"],
                     fg=COLORS["text"], anchor="w").pack(side="left")

    def _show_update_profile(self):
        self._clear_content()
        f = tk.Frame(self.content, bg=COLORS["bg"])
        f.pack(expand=True)
        tk.Label(f, text="✏️  Update Profile", font=FONT_TITLE, bg=COLORS["bg"], fg=COLORS["text"]).pack(pady=(28, 18))
        card = card_frame(f); card.pack(ipadx=28, ipady=18)
        fields = {"mobile": "Mobile Number", "email": "Email Address", "address": "Address"}
        self._upd_entries = {}
        for key, label in fields.items():
            styled_label(card, label).pack(anchor="w", padx=18, pady=(10, 2))
            e = styled_entry(card, width=28); e.pack(padx=18, pady=(0, 6))
            self._upd_entries[key] = e
        styled_button(card, "✏️  Update", self._do_update, width=28).pack(padx=18, pady=14)
        self._upd_result = tk.Label(card, text="", font=FONT_BODY, bg=COLORS["card"]); self._upd_result.pack()

    def _do_update(self):
        results = []
        for field, entry in self._upd_entries.items():
            val = entry.get().strip()
            if val:
                r = self.app.account_manager.update_profile(self.acc["account_number"], field, val)
                results.append(f"{'✅' if r['success'] else '❌'} {r['message']}")
        self._upd_result.config(text="\n".join(results) if results else "No fields updated", fg=COLORS["success"])

    def _show_change_pin(self):
        self._clear_content()
        f = tk.Frame(self.content, bg=COLORS["bg"])
        f.pack(expand=True)
        tk.Label(f, text="🔐 Change PIN", font=FONT_TITLE, bg=COLORS["bg"], fg=COLORS["text"]).pack(pady=(28, 18))
        card = card_frame(f); card.pack(ipadx=28, ipady=18)
        labels = ["Current PIN", "New PIN", "Confirm New PIN"]
        self._pin_entries = {}
        for label in labels:
            styled_label(card, label).pack(anchor="w", padx=18, pady=(10, 2))
            e = styled_entry(card, show="•", width=28); e.pack(padx=18, pady=(0, 6))
            self._pin_entries[label] = e
        styled_button(card, "🔐 Change PIN", self._do_change_pin, width=28).pack(padx=18, pady=14)
        self._pin_result = tk.Label(card, text="", font=FONT_BODY, bg=COLORS["card"]); self._pin_result.pack()

    def _do_change_pin(self):
        old = self._pin_entries["Current PIN"].get().strip()
        new = self._pin_entries["New PIN"].get().strip()
        confirm = self._pin_entries["Confirm New PIN"].get().strip()
        if new != confirm:
            self._pin_result.config(text="❌ PINs do not match", fg=COLORS["danger"]); return
        ok, msg = check_password_strength(new)
        if not ok:
            self._pin_result.config(text=f"❌ {msg}", fg=COLORS["danger"]); return
        result = self.app.auth.change_pin(self.acc["account_number"], old, new)
        if result["success"]:
            self._pin_result.config(text=f"✅ {result['message']}", fg=COLORS["success"])
            for e in self._pin_entries.values(): e.delete(0, "end")
        else:
            self._pin_result.config(text=f"❌ {result['message']}", fg=COLORS["danger"])

    def _show_login_history(self):
        self._clear_content()
        f = tk.Frame(self.content, bg=COLORS["bg"])
        f.pack(fill="both", expand=True, padx=8)
        tk.Label(f, text="📅 Login History", font=FONT_TITLE, bg=COLORS["bg"], fg=COLORS["text"]).pack(anchor="w", pady=(14, 12))
        history = self.app.auth.get_login_history(self.acc["account_number"])
        if not history:
            tk.Label(f, text="No login history found.", bg=COLORS["bg"], fg=COLORS["subtext"], font=FONT_BODY).pack()
            return
        cols = ("Timestamp", "Status", "Note")
        tree = ttk.Treeview(f, columns=cols, show="headings", height=18)
        for col in cols:
            tree.heading(col, text=col)
            tree.column(col, width=200)
        for h in history:
            status = "✅ Success" if h["success"] else "❌ Failed"
            tree.insert("", "end", values=(h["timestamp"], status, h["note"]))
        tree.pack(fill="both", expand=True)

    def _show_monthly_report(self):
        self._clear_content()
        f = tk.Frame(self.content, bg=COLORS["bg"])
        f.pack(fill="both", expand=True, padx=8)
        tk.Label(f, text="📑 Monthly Statement", font=FONT_TITLE, bg=COLORS["bg"], fg=COLORS["text"]).pack(anchor="w", pady=(14, 10))
        row = tk.Frame(f, bg=COLORS["bg"]); row.pack(fill="x", pady=(0, 10))
        styled_label(row, "Month (1-12): ").pack(side="left")
        self._rep_month = styled_entry(row, width=6); self._rep_month.pack(side="left", padx=4)
        self._rep_month.insert(0, str(datetime.now().month))
        styled_label(row, "  Year: ").pack(side="left")
        self._rep_year = styled_entry(row, width=8); self._rep_year.pack(side="left", padx=4)
        self._rep_year.insert(0, str(datetime.now().year))
        styled_button(row, "📑 Generate", self._do_monthly_report, width=14).pack(side="left", padx=8)
        self._report_frame = tk.Frame(f, bg=COLORS["bg"]); self._report_frame.pack(fill="both", expand=True)

    def _do_monthly_report(self):
        for w in self._report_frame.winfo_children(): w.destroy()
        try:
            m = int(self._rep_month.get())
            y = int(self._rep_year.get())
        except ValueError:
            messagebox.showerror("Error", "Invalid month/year"); return
        result = self.app.reports_manager.monthly_statement(self.acc["account_number"], y, m)
        if not result["success"]:
            tk.Label(self._report_frame, text=result["message"], bg=COLORS["bg"], fg=COLORS["danger"]).pack(); return
        info_card = card_frame(self._report_frame); info_card.pack(fill="x", pady=6, ipadx=12, ipady=10)
        items = [("Total Credits", format_currency(result["total_credit"]), COLORS["success"]),
                 ("Total Debits", format_currency(result["total_debit"]), COLORS["danger"]),
                 ("Current Balance", format_currency(result["current_balance"]), COLORS["accent"])]
        row = tk.Frame(info_card, bg=COLORS["card"]); row.pack(fill="x", padx=14, pady=8)
        for label, val, color in items:
            col = tk.Frame(row, bg=COLORS["card"]); col.pack(side="left", padx=18)
            tk.Label(col, text=label, font=FONT_SMALL, bg=COLORS["card"], fg=COLORS["subtext"]).pack()
            tk.Label(col, text=val, font=FONT_BODY_BOLD, bg=COLORS["card"], fg=color).pack()
        txns = result["transactions"]
        if txns:
            cols = ("ID", "Type", "Amount", "Description", "Date/Time")
            tree = ttk.Treeview(self._report_frame, columns=cols, show="headings", height=12)
            for col in cols:
                tree.heading(col, text=col)
                tree.column(col, width=150)
            for t in txns:
                tree.insert("", "end", values=(t["transaction_id"], t["type"], format_currency(t["amount"]), t["description"], t["timestamp"]))
            tree.pack(fill="both", expand=True, pady=6)

    def _show_receipt(self):
        self._clear_content()
        f = tk.Frame(self.content, bg=COLORS["bg"])
        f.pack(expand=True)
        tk.Label(f, text="📤 Download Receipt", font=FONT_TITLE, bg=COLORS["bg"], fg=COLORS["text"]).pack(pady=(28, 18))
        card = card_frame(f); card.pack(ipadx=28, ipady=18)
        styled_label(card, "Transaction ID").pack(anchor="w", padx=18, pady=(14, 4))
        self._rcpt_txn = styled_entry(card, width=28); self._rcpt_txn.pack(padx=18, pady=(0, 16))
        styled_button(card, "📄 Get Receipt", self._do_receipt, width=28).pack(padx=18, pady=(0, 14))
        self._receipt_text = scrolledtext.ScrolledText(card, width=52, height=16, bg=COLORS["entry_bg"],
                                                        fg=COLORS["text"], font=FONT_MONO, state="disabled")
        self._receipt_text.pack(padx=18, pady=(0, 14))

    def _do_receipt(self):
        txn_id = self._rcpt_txn.get().strip()
        result = self.app.transaction_manager.generate_receipt(txn_id)
        self._receipt_text.config(state="normal")
        self._receipt_text.delete(1.0, "end")
        if result["success"]:
            self._receipt_text.insert("end", result["receipt"])
            save_result = self.app.reports_manager.save_receipt(txn_id, result["receipt"])
            self._receipt_text.insert("end", f"\n{save_result['message']}")
        else:
            self._receipt_text.insert("end", f"Error: {result['message']}")
        self._receipt_text.config(state="disabled")


class AdminDashboard(tk.Frame):
    def __init__(self, parent, app: ATMApp):
        super().__init__(parent, bg=COLORS["bg"])
        self.pack(fill="both", expand=True)
        self.app = app
        self._build()

    def _build(self):
        top = tk.Frame(self, bg=COLORS["card"], pady=12)
        top.pack(fill="x")
        tk.Label(top, text="  🔧 Admin Dashboard — Advanced ATM System", font=FONT_HEADING,
                 bg=COLORS["card"], fg=COLORS["accent"]).pack(side="left", padx=12)
        styled_button(top, "🚪 Logout", self.app.logout, color=COLORS["danger"], width=12).pack(side="right", padx=12)

        main = tk.Frame(self, bg=COLORS["bg"])
        main.pack(fill="both", expand=True, padx=16, pady=14)

        sidebar = tk.Frame(main, bg=COLORS["card"], width=200)
        sidebar.pack(side="left", fill="y", padx=(0, 12))
        sidebar.pack_propagate(False)

        self.content = tk.Frame(main, bg=COLORS["bg"])
        self.content.pack(side="left", fill="both", expand=True)

        menus = [
            ("📊 Dashboard", self._show_summary),
            ("👥 All Accounts", self._show_all_accounts),
            ("🔍 Search Customer", self._show_search),
            ("📅 Daily Transactions", self._show_daily_txns),
            ("🔓 Unlock Account", self._show_unlock),
            ("🗑️  Delete Account", self._show_delete),
            ("💾 Backup Database", self._do_backup),
            ("📤 Export CSV", self._do_export_csv),
        ]

        tk.Label(sidebar, text="ADMIN MENU", font=("Segoe UI", 9, "bold"), bg=COLORS["card"],
                 fg=COLORS["subtext"]).pack(fill="x", padx=14, pady=(16, 6), anchor="w")
        for label, cmd in menus:
            btn = tk.Button(sidebar, text=label, command=cmd, anchor="w",
                            bg=COLORS["card"], fg=COLORS["text"], font=FONT_BODY,
                            relief="flat", cursor="hand2", padx=14, pady=7, width=20)
            btn.pack(fill="x")
            btn.bind("<Enter>", lambda e, b=btn: b.config(bg=COLORS["hover"]))
            btn.bind("<Leave>", lambda e, b=btn: b.config(bg=COLORS["card"]))

        self._show_summary()

    def _clear(self):
        for w in self.content.winfo_children(): w.destroy()

    def _show_summary(self):
        self._clear()
        f = tk.Frame(self.content, bg=COLORS["bg"])
        f.pack(fill="both", expand=True, padx=8)
        tk.Label(f, text="Admin Overview", font=FONT_TITLE, bg=COLORS["bg"], fg=COLORS["text"]).pack(anchor="w", pady=(14, 18))
        stats = self.app.admin_manager.get_summary_stats()
        cards = [
            ("Total Customers", stats["total_customers"], COLORS["accent"]),
            ("Total Balance", format_currency(stats["total_balance"]), COLORS["success"]),
            ("Locked Accounts", stats["locked_accounts"], COLORS["danger"]),
            ("New Accounts Today", stats["new_accounts_today"], COLORS["warning"]),
            ("Today's Deposits", f"{stats['today_deposits_count']} / {format_currency(stats['today_deposits_amt'])}", COLORS["success"]),
            ("Today's Withdrawals", f"{stats['today_withdrawals_count']} / {format_currency(stats['today_withdrawals_amt'])}", COLORS["danger"]),
        ]
        row1 = tk.Frame(f, bg=COLORS["bg"]); row1.pack(fill="x", pady=4)
        row2 = tk.Frame(f, bg=COLORS["bg"]); row2.pack(fill="x", pady=4)
        for i, (title, val, color) in enumerate(cards):
            parent = row1 if i < 3 else row2
            card = card_frame(parent)
            card.pack(side="left", padx=6, pady=4, ipadx=18, ipady=14)
            tk.Label(card, text=title, font=FONT_SMALL, bg=COLORS["card"], fg=COLORS["subtext"]).pack(anchor="w", padx=12, pady=(10, 2))
            tk.Label(card, text=str(val), font=("Segoe UI", 15, "bold"), bg=COLORS["card"], fg=color).pack(anchor="w", padx=12, pady=(0, 10))

    def _show_all_accounts(self):
        self._clear()
        f = tk.Frame(self.content, bg=COLORS["bg"])
        f.pack(fill="both", expand=True, padx=8)
        tk.Label(f, text="👥 All Accounts", font=FONT_TITLE, bg=COLORS["bg"], fg=COLORS["text"]).pack(anchor="w", pady=(14, 12))
        accounts = self.app.admin_manager.view_all_accounts()
        cols = ("Account No", "Name", "Mobile", "Type", "Balance", "Active", "Locked")
        tree = ttk.Treeview(f, columns=cols, show="headings", height=22)
        widths = [130, 160, 110, 90, 110, 70, 70]
        for col, w in zip(cols, widths):
            tree.heading(col, text=col)
            tree.column(col, width=w)
        for acc in accounts:
            tree.insert("", "end", values=(
                acc["account_number"], acc["name"], acc["mobile"],
                acc["account_type"], format_currency(acc["balance"]),
                "Yes" if acc["is_active"] else "No", "Yes" if acc["is_locked"] else "No"
            ))
        sb = ttk.Scrollbar(f, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=sb.set)
        tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

    def _show_search(self):
        self._clear()
        f = tk.Frame(self.content, bg=COLORS["bg"])
        f.pack(fill="both", expand=True, padx=8)
        tk.Label(f, text="🔍 Search Customer", font=FONT_TITLE, bg=COLORS["bg"], fg=COLORS["text"]).pack(anchor="w", pady=(14, 10))
        row = tk.Frame(f, bg=COLORS["bg"]); row.pack(fill="x", pady=(0, 10))
        self._search_q = styled_entry(row, width=34); self._search_q.pack(side="left", padx=(0, 10))
        styled_button(row, "🔍 Search", self._do_admin_search, width=12).pack(side="left")
        self._search_result_frame = tk.Frame(f, bg=COLORS["bg"]); self._search_result_frame.pack(fill="both", expand=True)

    def _do_admin_search(self):
        for w in self._search_result_frame.winfo_children(): w.destroy()
        results = self.app.account_manager.search_customer(self._search_q.get().strip())
        if not results:
            tk.Label(self._search_result_frame, text="No results.", bg=COLORS["bg"], fg=COLORS["subtext"]).pack(); return
        cols = ("Account No", "Name", "Mobile", "Email", "Type", "Balance")
        tree = ttk.Treeview(self._search_result_frame, columns=cols, show="headings", height=12)
        for col in cols:
            tree.heading(col, text=col)
            tree.column(col, width=150)
        for acc in results:
            tree.insert("", "end", values=(acc["account_number"], acc["name"], acc["mobile"], acc["email"], acc["account_type"], format_currency(acc["balance"])))
        tree.pack(fill="both", expand=True)

    def _show_daily_txns(self):
        self._clear()
        f = tk.Frame(self.content, bg=COLORS["bg"])
        f.pack(fill="both", expand=True, padx=8)
        tk.Label(f, text="📅 Daily Transactions", font=FONT_TITLE, bg=COLORS["bg"], fg=COLORS["text"]).pack(anchor="w", pady=(14, 12))
        txns = self.app.admin_manager.get_daily_transactions()
        if not txns:
            tk.Label(f, text="No transactions today.", bg=COLORS["bg"], fg=COLORS["subtext"], font=FONT_BODY).pack(); return
        cols = ("Account No", "Name", "Txn ID", "Type", "Amount", "Description", "Time")
        tree = ttk.Treeview(f, columns=cols, show="headings", height=22)
        widths = [120, 130, 140, 70, 100, 180, 140]
        for col, w in zip(cols, widths):
            tree.heading(col, text=col)
            tree.column(col, width=w)
        for t in txns:
            tree.insert("", "end", values=(t["account_number"], t["name"], t["transaction_id"], t["type"], format_currency(t["amount"]), t["description"], t["timestamp"]))
        sb = ttk.Scrollbar(f, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=sb.set)
        tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

    def _show_unlock(self):
        self._clear()
        f = tk.Frame(self.content, bg=COLORS["bg"])
        f.pack(expand=True)
        tk.Label(f, text="🔓 Unlock Account", font=FONT_TITLE, bg=COLORS["bg"], fg=COLORS["text"]).pack(pady=(40, 20))
        card = card_frame(f); card.pack(ipadx=28, ipady=20)
        styled_label(card, "Account Number").pack(anchor="w", padx=18, pady=(14, 4))
        self._unlock_acc = styled_entry(card, width=28); self._unlock_acc.pack(padx=18, pady=(0, 16))
        styled_button(card, "🔓 Unlock", self._do_unlock, color=COLORS["success"], width=28).pack(padx=18, pady=(0, 14))
        self._unlock_result = tk.Label(card, text="", font=FONT_BODY, bg=COLORS["card"]); self._unlock_result.pack()

    def _do_unlock(self):
        acc = self._unlock_acc.get().strip()
        result = self.app.admin_manager.unlock_account(acc)
        if result["success"]:
            self._unlock_result.config(text=f"✅ {result['message']}", fg=COLORS["success"])
        else:
            self._unlock_result.config(text=f"❌ {result['message']}", fg=COLORS["danger"])

    def _show_delete(self):
        self._clear()
        f = tk.Frame(self.content, bg=COLORS["bg"])
        f.pack(expand=True)
        tk.Label(f, text="🗑️  Delete Account", font=FONT_TITLE, bg=COLORS["bg"], fg=COLORS["text"]).pack(pady=(40, 20))
        card = card_frame(f); card.pack(ipadx=28, ipady=20)
        styled_label(card, "Account Number").pack(anchor="w", padx=18, pady=(14, 4))
        self._del_acc = styled_entry(card, width=28); self._del_acc.pack(padx=18, pady=(0, 16))
        styled_button(card, "🗑️  Delete Account", self._do_delete, color=COLORS["danger"], width=28).pack(padx=18, pady=(0, 14))
        self._del_result = tk.Label(card, text="", font=FONT_BODY, bg=COLORS["card"]); self._del_result.pack()

    def _do_delete(self):
        acc = self._del_acc.get().strip()
        if not messagebox.askyesno("Confirm Delete", f"Permanently delete account {acc}?\nThis cannot be undone."):
            return
        result = self.app.admin_manager.delete_account(acc)
        if result["success"]:
            self._del_result.config(text=f"✅ {result['message']}", fg=COLORS["success"])
        else:
            self._del_result.config(text=f"❌ {result['message']}", fg=COLORS["danger"])

    def _do_backup(self):
        result = self.app.admin_manager.backup_database()
        messagebox.showinfo("Backup", result["message"])

    def _do_export_csv(self):
        result = self.app.admin_manager.export_csv("accounts")
        messagebox.showinfo("Export", result["message"])


def main():
    init_db()
    app = ATMApp()
    app.mainloop()


if __name__ == "__main__":
    main()
