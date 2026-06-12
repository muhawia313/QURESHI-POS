# controllers/employees_controller.py - Connects view and service
from PySide6.QtCore import QObject, Signal
from views.employees_view import EmployeesView
from services.employee_service import EmployeeService
from core.logger import app_logger

class EmployeesController(QObject):
    def __init__(self, view: EmployeesView):
        super().__init__()
        self.view = view
        self.service = EmployeeService()
        self.bind_signals()
        self.refresh_table()
    
    def bind_signals(self):
        self.view.employee_added.connect(self.add_employee)
        self.view.employee_updated.connect(self.update_employee)
        self.view.employee_deleted.connect(self.delete_employee)
        self.view.search_employees.connect(self.search_employees)
        self.view.refresh_requested.connect(self.refresh_table)
        self.view.export_requested.connect(self.export_data)
        self.view.import_requested.connect(self.import_data)
        self.view.edit_requested.connect(self.load_employee)
    
    def add_employee(self, data: dict):
        try:
            emp_id = self.service.add_employee(data)
            app_logger.info(f"Employee added with ID {emp_id}")
            self.refresh_table()
            self.view.clear_form()
        except Exception as e:
            app_logger.error(f"Add employee error: {e}")
    
    def update_employee(self, data: dict):
        try:
            emp_id = data.get('id')
            if emp_id:
                self.service.update_employee(emp_id, data)
                app_logger.info(f"Employee {emp_id} updated")
                self.refresh_table()
                self.view.clear_form()
        except Exception as e:
            app_logger.error(f"Update error: {e}")
    
    def delete_employee(self, emp_id: int):
        try:
            self.service.delete_employee(emp_id)
            app_logger.info(f"Employee {emp_id} deleted")
            self.refresh_table()
        except Exception as e:
            app_logger.error(f"Delete error: {e}")
    
    def search_employees(self, search_type: str, value: str):
        results = self.service.search_employees(search_type, value)
        self.view.set_employees_table(results)
    
    def refresh_table(self):
        employees = self.service.get_all_employees()
        self.view.set_employees_table(employees)
    
    def export_data(self):
        from PySide6.QtWidgets import QFileDialog
        file_path, _ = QFileDialog.getSaveFileName(self.view, "Export Employees", "employees.csv", "CSV Files (*.csv)")
        if file_path:
            self.service.export_to_csv(file_path)
    
    def import_data(self, file_path: str):
        count = self.service.import_from_csv(file_path)
        self.refresh_table()
        app_logger.info(f"Imported {count} employees from {file_path}")
    
    def load_employee(self, emp_id: int):
        emp = self.service.get_employee(emp_id)
        if emp:
            self.view.set_form_data(emp)
        else:
            app_logger.error(f"Employee with ID {emp_id} not found")