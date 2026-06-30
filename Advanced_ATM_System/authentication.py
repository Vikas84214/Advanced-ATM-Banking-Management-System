import sqlite3
import json
from datetime import datetime
from utils import hash_pin, verify_pin, generate_otp, get_current_datetime


class Authentication:
    def __init__(self, db_path: str = "database.db"):
        self.db_path = db_path
        self.current_otp = None
        self.session_start = None
        self.SESSION_TIMEOUT = 300

    def get_connection(self):
        return sqlite3.connect(self.db_path)

    def login(self, account_number: str, pin: str) -> dict:
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT * FROM accounts WHERE account_number = ?", (account_number,))
            account = cursor.fetchone()
            if not account:
                return {"success": False, "message": "Account not found"}

            cols = [d[0] for d in cursor.description]
            acc = dict(zip(cols, account))

            if acc["is_locked"]:
                return {"success": False, "message": "Account is locked. Contact admin."}

            if not verify_pin(pin, acc["pin_hash"]):
                attempts = acc["login_attempts"] + 1
                if attempts >= 3:
                    cursor.execute(
                        "UPDATE accounts SET login_attempts = ?, is_locked = 1 WHERE account_number = ?",
                        (attempts, account_number)
                    )
                    conn.commit()
                    self._log_login(cursor, account_number, False, "Account locked after 3 attempts")
                    conn.commit()
                    return {"success": False, "message": "Account locked after 3 wrong attempts."}
                else:
                    cursor.execute(
                        "UPDATE accounts SET login_attempts = ? WHERE account_number = ?",
                        (attempts, account_number)
                    )
                    conn.commit()
                    return {"success": False, "message": f"Wrong PIN. {3 - attempts} attempt(s) remaining."}

            cursor.execute(
                "UPDATE accounts SET login_attempts = 0, last_login = ? WHERE account_number = ?",
                (get_current_datetime(), account_number)
            )
            self._log_login(cursor, account_number, True, "Login successful")
            conn.commit()
            self.session_start = datetime.now()
            return {"success": True, "message": "Login successful", "account": acc}
        finally:
            conn.close()

    def _log_login(self, cursor, account_number: str, success: bool, note: str):
        cursor.execute(
            "INSERT INTO login_history (account_number, timestamp, success, note) VALUES (?, ?, ?, ?)",
            (account_number, get_current_datetime(), 1 if success else 0, note)
        )

    def logout(self):
        self.session_start = None
        self.current_otp = None

    def is_session_valid(self) -> bool:
        if not self.session_start:
            return False
        elapsed = (datetime.now() - self.session_start).seconds
        return elapsed < self.SESSION_TIMEOUT

    def refresh_session(self):
        self.session_start = datetime.now()

    def generate_otp_for_account(self, account_number: str) -> str:
        otp = generate_otp()
        self.current_otp = {"otp": otp, "account": account_number, "created": datetime.now()}
        return otp

    def verify_otp(self, account_number: str, otp: str) -> bool:
        if not self.current_otp:
            return False
        elapsed = (datetime.now() - self.current_otp["created"]).seconds
        if elapsed > 120:
            self.current_otp = None
            return False
        return self.current_otp["otp"] == otp and self.current_otp["account"] == account_number

    def change_pin(self, account_number: str, old_pin: str, new_pin: str) -> dict:
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT pin_hash FROM accounts WHERE account_number = ?", (account_number,))
            row = cursor.fetchone()
            if not row:
                return {"success": False, "message": "Account not found"}
            if not verify_pin(old_pin, row[0]):
                return {"success": False, "message": "Current PIN is incorrect"}
            cursor.execute(
                "UPDATE accounts SET pin_hash = ? WHERE account_number = ?",
                (hash_pin(new_pin), account_number)
            )
            conn.commit()
            return {"success": True, "message": "PIN changed successfully"}
        finally:
            conn.close()

    def forgot_pin(self, account_number: str, mobile: str, new_pin: str) -> dict:
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "SELECT account_number FROM accounts WHERE account_number = ? AND mobile = ?",
                (account_number, mobile)
            )
            row = cursor.fetchone()
            if not row:
                return {"success": False, "message": "Account/mobile mismatch"}
            cursor.execute(
                "UPDATE accounts SET pin_hash = ?, is_locked = 0, login_attempts = 0 WHERE account_number = ?",
                (hash_pin(new_pin), account_number)
            )
            conn.commit()
            return {"success": True, "message": "PIN reset successfully"}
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
            return {"success": True, "message": "Account unlocked"}
        finally:
            conn.close()

    def get_login_history(self, account_number: str) -> list:
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "SELECT timestamp, success, note FROM login_history WHERE account_number = ? ORDER BY id DESC LIMIT 20",
                (account_number,)
            )
            rows = cursor.fetchall()
            return [{"timestamp": r[0], "success": bool(r[1]), "note": r[2]} for r in rows]
        finally:
            conn.close()
