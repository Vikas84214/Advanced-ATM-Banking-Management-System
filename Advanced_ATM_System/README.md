# Advanced ATM Banking Management System

A full-featured ATM banking application built in Python with Tkinter GUI and SQLite database.

## Features

- **Authentication** — PIN login with 3-attempt lockout, OTP, forgot PIN, change PIN
- **Account Management** — Create/close accounts, balance check, profile updates
- **Transactions** — Deposit, withdraw, fast cash, transfer, UPI, bill payments, mobile recharge
- **Banking Tools** — Fixed deposit calculator, loan EMI, currency converter
- **Reports** — Mini statement, transaction history, monthly report, receipt download
- **Admin Panel** — View all accounts, search customers, daily transactions, backup, export CSV

---

## How to Run in VS Code (Step-by-Step)

### Step 1 — Install Python

1. Open your browser and go to [https://www.python.org/downloads/](https://www.python.org/downloads/)
2. Download **Python 3.10 or higher** (click the big yellow button)
3. Run the installer — **check "Add Python to PATH"** before clicking Install
4. Click **Install Now** and wait for it to finish
5. Verify: open Command Prompt and type `python --version` — you should see `Python 3.x.x`

---

### Step 2 — Install VS Code

1. Go to [https://code.visualstudio.com/](https://code.visualstudio.com/) and download VS Code
2. Run the installer with default settings
3. Open VS Code after installation

---

### Step 3 — Install the Python Extension in VS Code

1. Open VS Code
2. Click the **Extensions** icon on the left sidebar (or press `Ctrl+Shift+X`)
3. Search for **Python** (by Microsoft)
4. Click **Install**

---

### Step 4 — Open the Project Folder

1. In VS Code, click **File → Open Folder**
2. Navigate to and select the `Advanced_ATM_System` folder
3. Click **Select Folder**
4. You will see all project files in the left panel (Explorer)

---

### Step 5 — Open a Terminal in VS Code

1. In VS Code, click **Terminal → New Terminal** (or press `` Ctrl+` ``)
2. A terminal panel will appear at the bottom of VS Code

---

### Step 6 — Install Dependencies

In the VS Code terminal, type the following command and press Enter:

```
pip install -r requirements.txt
```

Wait for it to finish. This installs the optional QR code and image libraries.

> **Note:** The core app works with Python's built-in libraries (tkinter, sqlite3). The requirements.txt only adds optional extras.

---

### Step 7 — Run the Application

In the VS Code terminal, type:

```
python advanced_atm_system.py
```

Press **Enter**. The ATM application window will open!

---

## Default Login Credentials

### Admin Login
| Field    | Value      |
|----------|------------|
| Username | `admin`    |
| Password | `admin123` |

### Creating a New User Account
1. On the login screen, click the **New Account** tab
2. Fill in all required fields
3. Set a PIN (must be 4+ digits, not all same, not sequential)
4. Minimum initial deposit: ₹500
5. Note the **Account Number** shown after creation — you need it to log in

---

## Project Structure

```
Advanced_ATM_System/
│
├── advanced_atm_system.py   ← Main app (GUI + entry point)
├── authentication.py        ← Login, PIN, OTP, session management
├── account.py               ← Account creation and management
├── transaction.py           ← All financial transactions
├── admin.py                 ← Admin panel logic
├── reports.py               ← Statements, receipts, reports
├── utils.py                 ← Helper functions (EMI, interest, validation)
├── database.db              ← SQLite database (auto-created on first run)
├── receipts/                ← Saved transaction receipts (auto-created)
├── requirements.txt         ← Optional Python packages
└── README.md                ← This file
```

---

## Troubleshooting

| Problem | Solution |
|---|---|
| `python` not found | Try `python3` instead of `python` |
| `tkinter` not found | On Linux: run `sudo apt install python3-tk` |
| App doesn't open | Make sure you are inside the `Advanced_ATM_System` folder in terminal |
| `ModuleNotFoundError` | Run `pip install -r requirements.txt` |
| Database errors | Delete `database.db` and restart — it will be recreated |

---

## Quick VS Code Shortcut

After setup, you can also right-click `advanced_atm_system.py` in the VS Code Explorer and choose **"Run Python File in Terminal"** to launch it directly.
