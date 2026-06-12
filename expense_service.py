# services/expense_service.py - Business logic for expenses and salary payments
import csv
from typing import List, Dict
from models.expense import ExpenseModel
from models.salary import SalaryModel   # <--- FIXED: use SalaryModel


class ExpenseService:
    def __init__(self):
        self.expense_model = ExpenseModel()
        self.salary_model = SalaryModel()   # <--- FIXED

    # Expense methods
    def add_expense(self, data: Dict) -> int:
        return self.expense_model.add(data)

    def update_expense(self, expense_id: int, data: Dict) -> bool:
        return self.expense_model.update(expense_id, data)

    def delete_expense(self, expense_id: int) -> bool:
        return self.expense_model.delete(expense_id)

    def get_all_expenses(self) -> List[Dict]:
        return self.expense_model.get_all()

    def get_expense_by_id(self, expense_id: int) -> Dict:
        return self.expense_model.get_by_id(expense_id)

    def search_expenses(self, from_date: str, to_date: str, category: str) -> List[Dict]:
        return self.expense_model.search(from_date, to_date, category)

    def export_expenses_to_csv(self, file_path: str):
        expenses = self.get_all_expenses()
        if not expenses:
            return
        fieldnames = list(expenses[0].keys())
        with open(file_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(expenses)

    # Salary methods
    def add_salary_payment(self, data: Dict) -> int:
        return self.salary_model.add(data)

    def update_salary_payment(self, payment_id: int, data: Dict) -> bool:
        return self.salary_model.update(payment_id, data)

    def delete_salary_payment(self, payment_id: int) -> bool:
        return self.salary_model.delete(payment_id)

    def get_all_salary_payments(self) -> List[Dict]:
        return self.salary_model.get_all()

    def get_salary_payment_by_id(self, payment_id: int) -> Dict:
        return self.salary_model.get_by_id(payment_id)

    def search_salaries(self, from_date: str, to_date: str, employee_name: str) -> List[Dict]:
        return self.salary_model.search(from_date, to_date, employee_name)

    def export_salaries_to_csv(self, file_path: str):
        salaries = self.get_all_salary_payments()
        if not salaries:
            return
        fieldnames = list(salaries[0].keys())
        with open(file_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(salaries)