import sqlite3
import os
from datetime import datetime
from utils import get_current_datetime, format_currency


class Reports:
    def __init__(self, db_path: str = "database.db"):
        self.db_path = db_path

    def get_connection(self):
        return sqlite3.connect(self.db_path)

    def monthly_statement(self, account_number: str, year: int, month: int) -> dict:
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            prefix = f"{str(year).zfill(4)}-{str(month).zfill(2)}" if "-" in get_current_datetime()[:7] else f"{str(month).zfill(2)}-{str(year)}"
            month_str = f"{str(month).zfill(2)}-{year}"
            cursor.execute("""
                SELECT transaction_id, type, amount, balance_after, description, timestamp, status
                FROM transactions WHERE account_number = ? AND timestamp LIKE ?
                ORDER BY id ASC
            """, (account_number, f"%{str(month).zfill(2)}-{year}%"))
            rows = cursor.fetchall()
            cols = [d[0] for d in cursor.description]
            txns = [dict(zip(cols, r)) for r in rows]
            total_credit = sum(t["amount"] for t in txns if t["type"] == "CREDIT" and t["status"] == "SUCCESS")
            total_debit = sum(t["amount"] for t in txns if t["type"] == "DEBIT" and t["status"] == "SUCCESS")
            cursor.execute("SELECT name, balance FROM accounts WHERE account_number = ?", (account_number,))
            row = cursor.fetchone()
            return {
                "success": True,
                "account_number": account_number,
                "name": row[0] if row else "",
                "month": month_str,
                "transactions": txns,
                "total_credit": total_credit,
                "total_debit": total_debit,
                "current_balance": row[1] if row else 0,
            }
        finally:
            conn.close()

    def deposit_report(self, account_number: str) -> list:
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                SELECT transaction_id, amount, balance_after, description, timestamp
                FROM transactions WHERE account_number = ? AND type='CREDIT' AND status='SUCCESS'
                ORDER BY id DESC LIMIT 50
            """, (account_number,))
            rows = cursor.fetchall()
            cols = [d[0] for d in cursor.description]
            return [dict(zip(cols, r)) for r in rows]
        finally:
            conn.close()

    def withdrawal_report(self, account_number: str) -> list:
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                SELECT transaction_id, amount, balance_after, description, timestamp
                FROM transactions WHERE account_number = ? AND type='DEBIT' AND status='SUCCESS'
                ORDER BY id DESC LIMIT 50
            """, (account_number,))
            rows = cursor.fetchall()
            cols = [d[0] for d in cursor.description]
            return [dict(zip(cols, r)) for r in rows]
        finally:
            conn.close()

    def generate_text_receipt(self, txn_data: dict) -> str:
        return (
            f"\n{'='*50}\n"
            f"{'ADVANCED ATM BANKING SYSTEM':^50}\n"
            f"{'TRANSACTION RECEIPT':^50}\n"
            f"{'='*50}\n"
            f"  Transaction ID : {txn_data.get('transaction_id', '-')}\n"
            f"  Account        : {txn_data.get('account_number', '-')}\n"
            f"  Name           : {txn_data.get('name', '-')}\n"
            f"  Type           : {txn_data.get('type', '-')}\n"
            f"  Amount         : {format_currency(txn_data.get('amount', 0))}\n"
            f"  Balance After  : {format_currency(txn_data.get('balance_after', 0))}\n"
            f"  Description    : {txn_data.get('description', '-')}\n"
            f"  Date & Time    : {txn_data.get('timestamp', '-')}\n"
            f"  Status         : {txn_data.get('status', '-')}\n"
            f"{'='*50}\n"
            f"{'Thank you for banking with us!':^50}\n"
            f"{'='*50}\n"
        )

    def save_receipt(self, txn_id: str, receipt_text: str) -> dict:
        try:
            os.makedirs("receipts", exist_ok=True)
            filename = f"receipts/receipt_{txn_id}.txt"
            with open(filename, "w") as f:
                f.write(receipt_text)
            return {"success": True, "filename": filename, "message": f"Receipt saved: {filename}"}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def get_transaction_summary(self, account_number: str) -> dict:
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT COALESCE(SUM(amount),0) FROM transactions WHERE account_number=? AND type='CREDIT' AND status='SUCCESS'", (account_number,))
            total_credited = cursor.fetchone()[0]
            cursor.execute("SELECT COALESCE(SUM(amount),0) FROM transactions WHERE account_number=? AND type='DEBIT' AND status='SUCCESS'", (account_number,))
            total_debited = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM transactions WHERE account_number=?", (account_number,))
            total_txns = cursor.fetchone()[0]
            today = get_current_datetime()[:10]
            cursor.execute("SELECT COALESCE(SUM(amount),0) FROM transactions WHERE account_number=? AND type='DEBIT' AND timestamp LIKE ? AND status='SUCCESS'", (account_number, f"{today}%"))
            today_spent = cursor.fetchone()[0]
            return {
                "total_credited": total_credited,
                "total_debited": total_debited,
                "total_transactions": total_txns,
                "today_spent": today_spent,
                "daily_limit_remaining": max(0, 50000 - today_spent),
            }
        finally:
            conn.close()
