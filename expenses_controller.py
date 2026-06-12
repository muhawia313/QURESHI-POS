# controllers/expenses_controller.py - Stable version (with auto purchase expense from stock)
from PySide6.QtCore import QObject
from PySide6.QtWidgets import QFileDialog, QMessageBox
import tempfile
import csv
import os
from datetime import datetime
from core.logger import app_logger

# Optional PDF support
try:
    from fpdf import FPDF
    FPDF_AVAILABLE = True
except ImportError:
    FPDF_AVAILABLE = False
    app_logger.warning("fpdf not installed. PDF generation disabled. Install with: pip install fpdf")

from views.expenses_view import ExpensesView
from services.expense_service import ExpenseService


class ExpensesController(QObject):
    def __init__(self, view: ExpensesView):
        super().__init__()
        self.view = view
        self.service = ExpenseService()
        self.bind_signals()
        self.refresh_expenses()
        self.refresh_salaries()
        self.provide_employee_names()

    def bind_signals(self):
        self.view.expense_added.connect(self.add_expense)
        self.view.expense_updated.connect(self.update_expense)
        self.view.expense_deleted.connect(self.delete_expense)
        self.view.search_expenses.connect(self.search_expenses)
        self.view.export_requested.connect(self.export_data)
        self.view.print_requested.connect(self.print_report)
        self.view.refresh_requested.connect(self.refresh_all)
        
        self.view.salary_added.connect(self.add_salary)
        self.view.salary_updated.connect(self.update_salary)
        self.view.salary_deleted.connect(self.delete_salary)
        self.view.search_salaries.connect(self.search_salaries)
        self.view.request_employee_salary.connect(self.fetch_employee_salary)

    def provide_employee_names(self):
        try:
            from models.employee import Employee
            emp_model = Employee()
            employees = emp_model.get_all()
            names = [emp.get('name', '') for emp in employees if emp.get('name')]
            self.view.set_employee_names(names)
            app_logger.info(f"Loaded {len(names)} employee names for autocomplete")
        except Exception as e:
            app_logger.error(f"Error fetching employee names: {e}")

    # ---------- Expenses ----------
    def add_expense(self, data: dict):
        try:
            self.service.add_expense(data)
            self.refresh_expenses()
            self.view.clear_expense_form()
            app_logger.info(f"Expense added: {data.get('category')}")
            QMessageBox.information(self.view, "Success", "Expense added successfully")
        except Exception as e:
            app_logger.error(f"Add expense error: {e}")
            QMessageBox.critical(self.view, "Error", f"Could not add expense: {str(e)}")

    def update_expense(self, data: dict):
        try:
            exp_id = data.get('id')
            if exp_id:
                self.service.update_expense(exp_id, data)
                self.refresh_expenses()
                app_logger.info(f"Expense {exp_id} updated")
                QMessageBox.information(self.view, "Success", "Expense updated")
        except Exception as e:
            app_logger.error(f"Update expense error: {e}")
            QMessageBox.critical(self.view, "Error", f"Could not update expense: {str(e)}")

    def delete_expense(self, exp_id: int):
        try:
            self.service.delete_expense(exp_id)
            self.refresh_expenses()
            app_logger.info(f"Expense {exp_id} deleted")
        except Exception as e:
            app_logger.error(f"Delete expense error: {e}")

    def search_expenses(self, from_date: str, to_date: str, category: str):
        results = self.service.search_expenses(from_date, to_date, category)
        self.view.set_expenses_table(results)

    def filter_expenses(self, from_date: str, to_date: str, category: str):
        self.search_expenses(from_date, to_date, category)

    # ---------- Salaries ----------
    def add_salary(self, data: dict):
        try:
            self.service.add_salary_payment(data)
            self.refresh_salaries()
            self.view.clear_salary_form()
            app_logger.info(f"Salary payment recorded for {data.get('employee')}")
            QMessageBox.information(self.view, "Success", "Salary payment recorded")
        except Exception as e:
            app_logger.error(f"Add salary error: {e}")
            QMessageBox.critical(self.view, "Error", f"Could not add salary: {str(e)}")

    def update_salary(self, data: dict):
        try:
            sal_id = data.get('id')
            if sal_id:
                self.service.update_salary_payment(sal_id, data)
                self.refresh_salaries()
                app_logger.info(f"Salary payment {sal_id} updated")
                QMessageBox.information(self.view, "Success", "Salary updated")
        except Exception as e:
            app_logger.error(f"Update salary error: {e}")
            QMessageBox.critical(self.view, "Error", f"Could not update salary: {str(e)}")

    def delete_salary(self, sal_id: int):
        try:
            self.service.delete_salary_payment(sal_id)
            self.refresh_salaries()
            app_logger.info(f"Salary payment {sal_id} deleted")
        except Exception as e:
            app_logger.error(f"Delete salary error: {e}")

    def search_salaries(self, from_date: str, to_date: str, employee_name: str):
        results = self.service.search_salaries(from_date, to_date, employee_name)
        self.view.set_salary_table(results)

    def filter_salaries(self, from_date: str, to_date: str, employee_name: str):
        self.search_salaries(from_date, to_date, employee_name)

    # ---------- Auto-fetch employee salary ----------
    def fetch_employee_salary(self, employee_name: str):
        try:
            from models.employee import Employee
            emp_model = Employee()
            employees = emp_model.search("Name / نام", employee_name)
            if employees:
                emp = employees[0]
                designation = emp.get("designation", "")
                monthly_salary = emp.get("monthly_salary", 0)
                self.view.set_employee_salary(employee_name, designation, monthly_salary)
            else:
                self.view.set_employee_salary("", "", 0)
        except Exception as e:
            app_logger.error(f"Fetch employee salary error: {e}")

    # ---------- NEW: Auto-add purchase expense when product is added to stock ----------
    def add_purchase_expense_from_stock(self, product_data: dict):
        """
        Called by StockController when a new product is added.
        Automatically records a "Purchase / سامان خریداری" expense.
        """
        try:
            product_name = product_data.get('product_name', 'Unknown Product')
            purchase_price = product_data.get('purchase_price', 0)
            quantity = product_data.get('quantity', 1)
            total_amount = purchase_price * max(quantity, 1)
            barcode = product_data.get('barcode', '')
            supplier = product_data.get('supplier', '')
            date_str = product_data.get('date', datetime.now().strftime("%Y-%m-%d"))

            # Prepare expense data
            expense_data = {
                'category': 'Purchase / سامان خریداری',
                'amount': total_amount,
                'date': date_str,
                'payment_method': 'Cash / نقد',  # Default payment method
                'description': f"Product: {product_name} | Barcode: {barcode} | Supplier: {supplier} | Qty: {quantity} @ Rs.{purchase_price:.2f}"
            }
            # Call the service to add expense
            self.service.add_expense(expense_data)
            self.refresh_expenses()
            app_logger.info(f"Auto-generated purchase expense for product: {product_name} (Rs.{total_amount:.2f})")
        except Exception as e:
            app_logger.error(f"Auto purchase expense error: {e}")

    # ---------- Refresh ----------
    def refresh_expenses(self):
        expenses = self.service.get_all_expenses()
        self.view.set_expenses_table(expenses)

    def refresh_salaries(self):
        salaries = self.service.get_all_salary_payments()
        self.view.set_salary_table(salaries)

    def refresh_all(self):
        self.refresh_expenses()
        self.refresh_salaries()

    # ---------- Export to CSV ----------
    def export_data(self, data_type: str):
        file_path, _ = QFileDialog.getSaveFileName(self.view, f"Export {data_type.capitalize()}", f"{data_type}.csv", "CSV Files (*.csv)")
        if file_path:
            if data_type == "expenses":
                self.service.export_expenses_to_csv(file_path)
            else:
                self.service.export_salaries_to_csv(file_path)
            QMessageBox.information(self.view, "Export", f"Data exported to {file_path}")

    # ---------- Print Report (PDF) ----------
    def print_report(self, report_type: str):
        if not FPDF_AVAILABLE:
            QMessageBox.warning(self.view, "PDF Library Missing",
                                "Please install fpdf: pip install fpdf\n\nPDF generation disabled.")
            return

        try:
            if report_type == "expenses" or report_type == "all":
                data = self.service.get_all_expenses()
                title = "Expenses Report"
                headers = ["ID", "Date", "Category", "Amount (Rs.)", "Method"]
                def row_data(r):
                    return (str(r.get("id", "")), r.get("date", ""), r.get("category", ""),
                            f"{r.get('amount', 0):.2f}", r.get("method", ""))
            else:  # salaries
                data = self.service.get_all_salary_payments()
                title = "Salary Payments Report"
                headers = ["ID", "Date", "Employee", "Designation", "Monthly", "Paid", "Method"]
                def row_data(r):
                    return (str(r.get("id", "")), r.get("date", ""), r.get("employee", ""),
                            r.get("designation", ""), f"{r.get('monthly', 0):.2f}",
                            f"{r.get('paid', 0):.2f}", r.get("method", ""))

            if not data:
                QMessageBox.warning(self.view, "No Data", "No data to print")
                return

            pdf = FPDF()
            pdf.add_page()
            pdf.set_font("Arial", "B", 16)
            pdf.cell(200, 10, title, ln=True, align="C")
            pdf.ln(10)
            pdf.set_font("Arial", "B", 10)
            col_width = 200 / len(headers)
            for h in headers:
                pdf.cell(col_width, 8, h, border=1, align="C")
            pdf.ln()
            pdf.set_font("Arial", "", 9)
            for row in data:
                for cell in row_data(row):
                    pdf.cell(col_width, 8, str(cell), border=1)
                pdf.ln()

            with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
                pdf.output(tmp.name)
                tmp_path = tmp.name

            reply = QMessageBox.question(self.view, "PDF Generated",
                                         "PDF report created. Do you want to open it?",
                                         QMessageBox.Yes | QMessageBox.No)
            if reply == QMessageBox.Yes:
                import subprocess
                subprocess.Popen([tmp_path], shell=True)

        except Exception as e:
            app_logger.error(f"Print report error: {e}")
            QMessageBox.critical(self.view, "Error", f"Could not generate PDF: {str(e)}")