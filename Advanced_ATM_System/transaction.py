import sqlite3
from utils import generate_transaction_id, get_current_datetime, format_currency


DAILY_LIMIT = 50000.0


class Transaction:
    def __init__(self, db_path: str = "database.db"):
        self.db_path = db_path

    def get_connection(self):
        return sqlite3.connect(self.db_path)

    def _get_balance(self, cursor, account_number: str) -> float:
        cursor.execute("SELECT balance FROM accounts WHERE account_number = ? AND is_active = 1", (account_number,))
        row = cursor.fetchone()
        return row[0] if row else None

    def _get_today_total(self, cursor, account_number: str) -> float:
        today = get_current_datetime()[:10]
        cursor.execute("""
            SELECT COALESCE(SUM(amount), 0) FROM transactions
            WHERE account_number = ? AND type = 'DEBIT' AND timestamp LIKE ? AND status = 'SUCCESS'
        """, (account_number, f"{today}%"))
        return cursor.fetchone()[0]

    def _record_transaction(self, cursor, account_number: str, txn_type: str,
                             amount: float, balance_after: float, description: str, status: str = "SUCCESS") -> str:
        txn_id = generate_transaction_id()
        cursor.execute("""
            INSERT INTO transactions (account_number, transaction_id, type, amount, balance_after, description, timestamp, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (account_number, txn_id, txn_type, amount, balance_after, description, get_current_datetime(), status))
        return txn_id

    def deposit(self, account_number: str, amount: float) -> dict:
        if amount <= 0:
            return {"success": False, "message": "Invalid amount"}
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            balance = self._get_balance(cursor, account_number)
            if balance is None:
                return {"success": False, "message": "Account not found or inactive"}
            new_balance = balance + amount
            cursor.execute("UPDATE accounts SET balance = ? WHERE account_number = ?", (new_balance, account_number))
            txn_id = self._record_transaction(cursor, account_number, "CREDIT", amount, new_balance, "Cash Deposit")
            conn.commit()
            return {"success": True, "message": f"Deposited {format_currency(amount)}", "balance": new_balance, "txn_id": txn_id}
        except Exception as e:
            conn.rollback()
            return {"success": False, "message": str(e)}
        finally:
            conn.close()

    def withdraw(self, account_number: str, amount: float) -> dict:
        if amount <= 0:
            return {"success": False, "message": "Invalid amount"}
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            balance = self._get_balance(cursor, account_number)
            if balance is None:
                return {"success": False, "message": "Account not found or inactive"}
            if amount > balance:
                return {"success": False, "message": f"Insufficient balance. Available: {format_currency(balance)}"}
            daily_total = self._get_today_total(cursor, account_number)
            if daily_total + amount > DAILY_LIMIT:
                remaining = DAILY_LIMIT - daily_total
                return {"success": False, "message": f"Daily limit exceeded. Remaining: {format_currency(remaining)}"}
            if balance - amount < 500:
                return {"success": False, "message": "Must maintain minimum balance of ₹500"}
            new_balance = balance - amount
            cursor.execute("UPDATE accounts SET balance = ? WHERE account_number = ?", (new_balance, account_number))
            txn_id = self._record_transaction(cursor, account_number, "DEBIT", amount, new_balance, "Cash Withdrawal")
            conn.commit()
            return {"success": True, "message": f"Withdrawn {format_currency(amount)}", "balance": new_balance, "txn_id": txn_id}
        except Exception as e:
            conn.rollback()
            return {"success": False, "message": str(e)}
        finally:
            conn.close()

    def fast_cash(self, account_number: str, amount: float) -> dict:
        return self.withdraw(account_number, amount)

    def transfer(self, from_account: str, to_account: str, amount: float) -> dict:
        if amount <= 0:
            return {"success": False, "message": "Invalid amount"}
        if from_account == to_account:
            return {"success": False, "message": "Cannot transfer to same account"}
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            from_balance = self._get_balance(cursor, from_account)
            if from_balance is None:
                return {"success": False, "message": "Sender account not found"}
            to_balance = self._get_balance(cursor, to_account)
            if to_balance is None:
                return {"success": False, "message": "Recipient account not found"}
            if amount > from_balance:
                return {"success": False, "message": f"Insufficient balance. Available: {format_currency(from_balance)}"}
            daily_total = self._get_today_total(cursor, from_account)
            if daily_total + amount > DAILY_LIMIT:
                remaining = DAILY_LIMIT - daily_total
                return {"success": False, "message": f"Daily limit exceeded. Remaining: {format_currency(remaining)}"}
            if from_balance - amount < 500:
                return {"success": False, "message": "Must maintain minimum balance of ₹500"}

            new_from_balance = from_balance - amount
            new_to_balance = to_balance + amount
            cursor.execute("UPDATE accounts SET balance = ? WHERE account_number = ?", (new_from_balance, from_account))
            cursor.execute("UPDATE accounts SET balance = ? WHERE account_number = ?", (new_to_balance, to_account))
            ref = generate_transaction_id()
            cursor.execute("""
                INSERT INTO transactions (account_number, transaction_id, type, amount, balance_after, description, timestamp, status)
                VALUES (?, ?, 'DEBIT', ?, ?, ?, ?, 'SUCCESS')
            """, (from_account, ref, amount, new_from_balance, f"Transfer to {to_account}", get_current_datetime()))
            cursor.execute("""
                INSERT INTO transactions (account_number, transaction_id, type, amount, balance_after, description, timestamp, status)
                VALUES (?, ?, 'CREDIT', ?, ?, ?, ?, 'SUCCESS')
            """, (to_account, ref + "R", amount, new_to_balance, f"Transfer from {from_account}", get_current_datetime()))
            conn.commit()
            return {"success": True, "message": f"Transferred {format_currency(amount)} to {to_account}", "balance": new_from_balance, "txn_id": ref}
        except Exception as e:
            conn.rollback()
            return {"success": False, "message": str(e)}
        finally:
            conn.close()

    def pay_bill(self, account_number: str, bill_type: str, biller_id: str, amount: float) -> dict:
        if amount <= 0:
            return {"success": False, "message": "Invalid amount"}
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            balance = self._get_balance(cursor, account_number)
            if balance is None:
                return {"success": False, "message": "Account not found"}
            if amount > balance:
                return {"success": False, "message": "Insufficient balance"}
            new_balance = balance - amount
            cursor.execute("UPDATE accounts SET balance = ? WHERE account_number = ?", (new_balance, account_number))
            txn_id = self._record_transaction(cursor, account_number, "DEBIT", amount, new_balance, f"{bill_type} Bill Payment - {biller_id}")
            conn.commit()
            return {"success": True, "message": f"{bill_type} bill paid successfully", "balance": new_balance, "txn_id": txn_id}
        except Exception as e:
            conn.rollback()
            return {"success": False, "message": str(e)}
        finally:
            conn.close()

    def mobile_recharge(self, account_number: str, mobile: str, operator: str, amount: float) -> dict:
        return self.pay_bill(account_number, f"Mobile Recharge ({operator})", mobile, amount)

    def upi_payment(self, account_number: str, upi_id: str, amount: float, note: str = "") -> dict:
        if amount <= 0:
            return {"success": False, "message": "Invalid amount"}
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            balance = self._get_balance(cursor, account_number)
            if balance is None:
                return {"success": False, "message": "Account not found"}
            if amount > balance:
                return {"success": False, "message": "Insufficient balance"}
            new_balance = balance - amount
            cursor.execute("UPDATE accounts SET balance = ? WHERE account_number = ?", (new_balance, account_number))
            desc = f"UPI Payment to {upi_id}" + (f" - {note}" if note else "")
            txn_id = self._record_transaction(cursor, account_number, "DEBIT", amount, new_balance, desc)
            conn.commit()
            return {"success": True, "message": f"UPI payment of {format_currency(amount)} successful", "balance": new_balance, "txn_id": txn_id}
        except Exception as e:
            conn.rollback()
            return {"success": False, "message": str(e)}
        finally:
            conn.close()

    def get_mini_statement(self, account_number: str) -> list:
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                SELECT transaction_id, type, amount, balance_after, description, timestamp
                FROM transactions WHERE account_number = ? ORDER BY id DESC LIMIT 10
            """, (account_number,))
            rows = cursor.fetchall()
            cols = [d[0] for d in cursor.description]
            return [dict(zip(cols, r)) for r in rows]
        finally:
            conn.close()

    def get_transaction_history(self, account_number: str, limit: int = 50) -> list:
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                SELECT transaction_id, type, amount, balance_after, description, timestamp, status
                FROM transactions WHERE account_number = ? ORDER BY id DESC LIMIT ?
            """, (account_number, limit))
            rows = cursor.fetchall()
            cols = [d[0] for d in cursor.description]
            return [dict(zip(cols, r)) for r in rows]
        finally:
            conn.close()

    def search_transaction(self, account_number: str, query: str) -> list:
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            q = f"%{query}%"
            cursor.execute("""
                SELECT transaction_id, type, amount, balance_after, description, timestamp, status
                FROM transactions WHERE account_number = ? AND (transaction_id LIKE ? OR description LIKE ? OR timestamp LIKE ?)
                ORDER BY id DESC LIMIT 50
            """, (account_number, q, q, q))
            rows = cursor.fetchall()
            cols = [d[0] for d in cursor.description]
            return [dict(zip(cols, r)) for r in rows]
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

    def generate_receipt(self, txn_id: str) -> dict:
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("""
                SELECT t.*, a.name FROM transactions t
                JOIN accounts a ON t.account_number = a.account_number
                WHERE t.transaction_id = ?
            """, (txn_id,))
            row = cursor.fetchone()
            if not row:
                return {"success": False, "message": "Transaction not found"}
            cols = [d[0] for d in cursor.description]
            data = dict(zip(cols, row))
            receipt = (
                f"\n{'='*45}\n"
                f"{'ATM TRANSACTION RECEIPT':^45}\n"
                f"{'='*45}\n"
                f"  Transaction ID : {data['transaction_id']}\n"
                f"  Account Number : {data['account_number']}\n"
                f"  Account Holder : {data['name']}\n"
                f"  Type           : {data['type']}\n"
                f"  Amount         : {format_currency(data['amount'])}\n"
                f"  Balance After  : {format_currency(data['balance_after'])}\n"
                f"  Description    : {data['description']}\n"
                f"  Date & Time    : {data['timestamp']}\n"
                f"  Status         : {data['status']}\n"
                f"{'='*45}\n"
                f"{'Thank you for banking with us!':^45}\n"
                f"{'='*45}\n"
            )
            return {"success": True, "receipt": receipt, "data": data}
        finally:
            conn.close()
