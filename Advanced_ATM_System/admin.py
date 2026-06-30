import sqlite3
import json
import csv
import os
from datetime import datetime
from utils import hash_pin, verify_pin, get_current_datetime, format_currency


class Admin:
    def __init__(self, db_path: str = "database.db"):
        self.db_path = db_path
        self.admin_credentials = {"admin": hash_pin("admin123")}

    def get_connection(self):
        return sqlite3.connect(self.db_path)

    def login(self, username: str, password: str) -> dict:
        if username in self.admin_credentials and verify_pin(password, self.admin_credentials[username]):
            return {"success": True, "message": "Admin login successful"}
        return {"success": False, "message": "Invalid admin credentials"}

    def view_all_accounts(self) -> list:
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                SELECT account_number, name, mobile, email, account_type,
                       balance, is_active, is_locked, created_at, last_login
                FROM accounts ORDER BY created_at DESC
            """)
            rows = cursor.fetchall()
            cols = [d[0] for d in cursor.description]
            return [dict(zip(cols, r)) for r in rows]
        finally:
            conn.close()

    def delete_account(self, account_number: str) -> dict:
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT name FROM accounts WHERE account_number = ?", (account_number,))
            row = cursor.fetchone()
            if not row:
                return {"success": False, "message": "Account not found"}
            cursor.execute("DELETE FROM transactions WHERE account_number = ?", (account_number,))
            cursor.execute("DELETE FROM login_history WHERE account_number = ?", (account_number,))
            cursor.execute("DELETE FROM accounts WHERE account_number = ?", (account_number,))
            conn.commit()
            return {"success": True, "message": f"Account {account_number} deleted"}
        except Exception as e:
            conn.rollback()
            return {"success": False, "message": str(e)}
        finally:
            conn.close()

    def unlock_account(self, account_number: str) -> dict:
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "UPDATE accounts SET is_locked = 0, login_attempts = 0 WHERE account_number = ?",
                (account_number,)
            )
            conn.commit()
            return {"success": True, "message": f"Account {account_number} unlocked"}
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

    def get_daily_transactions(self) -> list:
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            today = get_current_datetime()[:10]
            cursor.execute("""
                SELECT t.account_number, a.name, t.transaction_id, t.type, t.amount, t.description, t.timestamp
                FROM transactions t JOIN accounts a ON t.account_number = a.account_number
                WHERE t.timestamp LIKE ? ORDER BY t.id DESC
            """, (f"{today}%",))
            rows = cursor.fetchall()
            cols = [d[0] for d in cursor.description]
            return [dict(zip(cols, r)) for r in rows]
        finally:
            conn.close()

    def backup_database(self) -> dict:
        conn = self.get_connection()
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_path = f"backup_{timestamp}.db"
            backup_conn = sqlite3.connect(backup_path)
            conn.backup(backup_conn)
            backup_conn.close()

            accounts = self.view_all_accounts()
            json_path = f"backup_{timestamp}.json"
            with open(json_path, "w") as f:
                json.dump({"accounts": accounts, "backup_time": get_current_datetime()}, f, indent=2)

            return {"success": True, "message": f"Backup saved: {backup_path} and {json_path}"}
        except Exception as e:
            return {"success": False, "message": str(e)}
        finally:
            conn.close()

    def export_csv(self, export_type: str = "accounts") -> dict:
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{export_type}_{timestamp}.csv"
            conn = self.get_connection()
            cursor = conn.cursor()
            if export_type == "accounts":
                cursor.execute("SELECT account_number, name, mobile, email, account_type, balance, is_active, created_at FROM accounts")
            else:
                cursor.execute("SELECT account_number, transaction_id, type, amount, balance_after, description, timestamp, status FROM transactions ORDER BY id DESC LIMIT 1000")
            rows = cursor.fetchall()
            cols = [d[0] for d in cursor.description]
            conn.close()
            with open(filename, "w", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=cols)
                writer.writeheader()
                writer.writerows([dict(zip(cols, r)) for r in rows])
            return {"success": True, "message": f"Exported to {filename}", "filename": filename}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def get_summary_stats(self) -> dict:
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT COUNT(*) FROM accounts WHERE is_active = 1")
            total_customers = cursor.fetchone()[0]
            cursor.execute("SELECT COALESCE(SUM(balance), 0) FROM accounts WHERE is_active = 1")
            total_balance = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM accounts WHERE is_locked = 1")
            locked_accounts = cursor.fetchone()[0]
            today = get_current_datetime()[:10]
            cursor.execute("SELECT COUNT(*), COALESCE(SUM(amount), 0) FROM transactions WHERE timestamp LIKE ? AND type='CREDIT' AND status='SUCCESS'", (f"{today}%",))
            r = cursor.fetchone()
            today_deposits_count, today_deposits_amt = r
            cursor.execute("SELECT COUNT(*), COALESCE(SUM(amount), 0) FROM transactions WHERE timestamp LIKE ? AND type='DEBIT' AND status='SUCCESS'", (f"{today}%",))
            r = cursor.fetchone()
            today_withdrawals_count, today_withdrawals_amt = r
            cursor.execute("SELECT COUNT(*) FROM accounts WHERE created_at LIKE ?", (f"{today}%",))
            new_accounts_today = cursor.fetchone()[0]
            return {
                "total_customers": total_customers,
                "total_balance": total_balance,
                "locked_accounts": locked_accounts,
                "today_deposits_count": today_deposits_count,
                "today_deposits_amt": today_deposits_amt,
                "today_withdrawals_count": today_withdrawals_count,
                "today_withdrawals_amt": today_withdrawals_amt,
                "new_accounts_today": new_accounts_today,
            }
        finally:
            conn.close()
