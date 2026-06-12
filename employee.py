# models/employee.py - Employee Model
import sqlite3
from datetime import date
from typing import List, Dict, Optional

class Employee:
    """Employee model with database operations."""
    
    def __init__(self, db_path="data/pos_database.db"):
        self.db_path = db_path
        self._create_table()
    
    def _create_table(self):
        """Create employees table if not exists."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS employees (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    father_name TEXT,
                    dob DATE,
                    gender TEXT,
                    phone TEXT,
                    email TEXT,
                    address TEXT,
                    city TEXT,
                    cnic TEXT UNIQUE,
                    cnic_front_image TEXT,
                    cnic_back_image TEXT,
                    profile_image TEXT,
                    qualification TEXT,
                    degree TEXT,
                    institute TEXT,
                    passing_year TEXT,
                    certificate_image TEXT,
                    designation TEXT,
                    department TEXT,
                    joining_date DATE,
                    monthly_salary REAL,
                    bank_account TEXT,
                    remarks TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP
                )
            ''')
    
    def add(self, data: Dict) -> int:
        """Add new employee."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute('''
                INSERT INTO employees (
                    name, father_name, dob, gender, phone, email, address, city,
                    cnic, cnic_front_image, cnic_back_image, profile_image,
                    qualification, degree, institute, passing_year, certificate_image,
                    designation, department, joining_date, monthly_salary, bank_account, remarks
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                data.get('name'), data.get('father_name'), data.get('dob'), data.get('gender'),
                data.get('phone'), data.get('email'), data.get('address'), data.get('city'),
                data.get('cnic'), data.get('cnic_front_image'), data.get('cnic_back_image'),
                data.get('profile_image'), data.get('qualification'), data.get('degree'),
                data.get('institute'), data.get('passing_year'), data.get('certificate_image'),
                data.get('designation'), data.get('department'), data.get('joining_date'),
                data.get('monthly_salary'), data.get('bank_account'), data.get('remarks')
            ))
            return cursor.lastrowid
    
    def update(self, id: int, data: Dict) -> bool:
        """Update existing employee."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                UPDATE employees SET
                    name=?, father_name=?, dob=?, gender=?, phone=?, email=?, address=?, city=?,
                    cnic=?, cnic_front_image=?, cnic_back_image=?, profile_image=?,
                    qualification=?, degree=?, institute=?, passing_year=?, certificate_image=?,
                    designation=?, department=?, joining_date=?, monthly_salary=?, bank_account=?, remarks=?,
                    updated_at=CURRENT_TIMESTAMP
                WHERE id=?
            ''', (
                data.get('name'), data.get('father_name'), data.get('dob'), data.get('gender'),
                data.get('phone'), data.get('email'), data.get('address'), data.get('city'),
                data.get('cnic'), data.get('cnic_front_image'), data.get('cnic_back_image'),
                data.get('profile_image'), data.get('qualification'), data.get('degree'),
                data.get('institute'), data.get('passing_year'), data.get('certificate_image'),
                data.get('designation'), data.get('department'), data.get('joining_date'),
                data.get('monthly_salary'), data.get('bank_account'), data.get('remarks'),
                id
            ))
            return True
    
    def delete(self, id: int) -> bool:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("DELETE FROM employees WHERE id=?", (id,))
            return True
    
    def get_all(self) -> List[Dict]:
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("SELECT * FROM employees ORDER BY name")
            return [dict(row) for row in cursor.fetchall()]
    
    def get_by_id(self, id: int) -> Optional[Dict]:
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("SELECT * FROM employees WHERE id=?", (id,))
            row = cursor.fetchone()
            return dict(row) if row else None
    
    def search(self, search_type: str, value: str) -> List[Dict]:
        """Search employees by name, cnic, phone, or designation."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            if search_type == "Name / نام":
                query = "SELECT * FROM employees WHERE name LIKE ?"
            elif search_type == "CNIC":
                query = "SELECT * FROM employees WHERE cnic LIKE ?"
            elif search_type == "Phone / فون":
                query = "SELECT * FROM employees WHERE phone LIKE ?"
            else:  # Designation
                query = "SELECT * FROM employees WHERE designation LIKE ?"
            cursor = conn.execute(query, (f"%{value}%",))
            return [dict(row) for row in cursor.fetchall()]