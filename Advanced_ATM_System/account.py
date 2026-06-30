import sqlite3
from utils import (
    hash_pin, generate_account_number, get_current_datetime,
    validate_mobile, validate_email, format_currency
)


class Account:
    def __init__(self, db_path: str = "database.db"):
        self.db_path = db_path

    def get_connection(self):
        return sqlite3.connect(self.db_path)

    def create_account(self, name: str, pin: str, mobile: str, email: str,
                       address: str, account_type: str = "Savings", initial_deposit: float = 1000.0) -> dict:
        if not validate_mobile(mobile):
            return {"success": False, "message": "Invalid mobile number"}
        if not validate_email(email):
            return {"success": False, "message": "Invalid email address"}
        if initial_deposit < 500:
            return {"success": False, "message": "Minimum initial deposit is ₹500"}

        account_number = generate_account_number()
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT account_number FROM accounts WHERE account_number = ?", (account_number,))
            while cursor.fetchone():
                account_number = generate_account_number()
                cursor.execute("SELECT account_number FROM accounts WHERE account_number = ?", (account_number,))

            cursor.execute("""
                INSERT INTO accounts (account_number, name, pin_hash, mobile, email, address,
                account_type, balance, created_at, is_locked, login_attempts, last_login, is_active)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 0, NULL, 1)
            """, (account_number, name, hash_pin(pin), mobile, email, address,
                  account_type, initial_deposit, get_current_datetime()))
            cursor.execute("""
                INSERT INTO transactions (account_number, transaction_id, type, amount, balance_after,
                description, timestamp, status)
                VALUES (?, ?, 'CREDIT', ?, ?, 'Initial Deposit', ?, 'SUCCESS')
            """, (account_number, f"TXN{account_number}", initial_deposit, initial_deposit, get_current_datetime()))
            conn.commit()
            return {"success": True, "message": "Account created successfully", "account_number": account_number}
        except Exception as e:
            conn.rollback()
            return {"success": False, "message": str(e)}
        finally:
            conn.close()

    def get_account(self, account_number: str) -> dict | None:
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT * FROM accounts WHERE account_number = ?", (account_number,))
            row = cursor.fetchone()
            if not row:
                return None
            cols = [d[0] for d in cursor.description]
            return dict(zip(cols, row))
        finally:
            conn.close()

    def check_balance(self, account_number: str) -> dict:
        acc = self.get_account(account_number)
        if not acc:
            return {"success": False, "message": "Account not found"}
        return {"success": True, "balance": acc["balance"], "formatted": format_currency(acc["balance"])}

    def update_profile(self, account_number: str, field: str, value: str) -> dict:
        allowed = {"mobile": validate_mobile, "email": validate_email, "address": lambda x: True}
        if field not in allowed:
            return {"success": False, "message": "Invalid field"}
        if not allowed[field](value):
            return {"success": False, "message": f"Invalid {field}"}
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(f"UPDATE accounts SET {field} = ? WHERE account_number = ?", (value, account_number))
            conn.commit()
            return {"success": True, "message": f"{field.capitalize()} updated successfully"}
        finally:
            conn.close()

    def close_account(self, account_number: str) -> dict:
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT balance FROM accounts WHERE account_number = ?", (account_number,))
            row = cursor.fetchone()
            if not row:
                return {"success": False, "message": "Account not found"}
            if row[0] > 0:
                return {"success": False, "message": f"Withdraw all funds first. Balance: {format_currency(row[0])}"}
            cursor.execute("UPDATE accounts SET is_active = 0 WHERE account_number = ?", (account_number,))
            conn.commit()
            return {"success": True, "message": "Account closed successfully"}
        finally:
            conn.close()

    def get_all_accounts(self) -> list:
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT account_number, name, mobile, email, account_type, balance, is_active, is_locked FROM accounts ORDER BY created_at DESC")
            rows = cursor.fetchall()
            cols = [d[0] for d in cursor.description]
            return [dict(zip(cols, r)) for r in rows]
        finally:
            conn.close()

    def search_customer(self, query: str) -> list:
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            q = f"%{query}%"
            cursor.execute("""
                SELECT account_number, name, mobile, email, account_type, balance
                FROM accounts WHERE account_number LIKE ? OR name LIKE ? OR mobile LIKE ? OR email LIKE ?
            """, (q, q, q, q))
            rows = cursor.fetchall()
            cols = [d[0] for d in cursor.description]
            return [dict(zip(cols, r)) for r in rows]
        finally:
            conn.close()

    def get_total_balance(self) -> float:
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT COALESCE(SUM(balance), 0) FROM accounts WHERE is_active = 1")
            return cursor.fetchone()[0]
        finally:
            conn.close()

    def get_total_customers(self) -> int:
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT COUNT(*) FROM accounts WHERE is_active = 1")
            return cursor.fetchone()[0]
        finally:
            conn.close()
