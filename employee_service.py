# services/employee_service.py - Business logic for employees (using CSV, no dependencies)
import csv
import os
from typing import List, Dict
from models.employee import Employee


class EmployeeService:
    def __init__(self):
        self.model = Employee()
    
    def add_employee(self, data: Dict) -> int:
        return self.model.add(data)
    
    def update_employee(self, id: int, data: Dict) -> bool:
        return self.model.update(id, data)
    
    def delete_employee(self, id: int) -> bool:
        return self.model.delete(id)
    
    def get_all_employees(self) -> List[Dict]:
        return self.model.get_all()
    
    def get_employee(self, id: int) -> Dict:
        return self.model.get_by_id(id)
    
    def search_employees(self, search_type: str, value: str) -> List[Dict]:
        if not value.strip():
            return self.get_all_employees()
        return self.model.search(search_type, value)
    
    def export_to_csv(self, file_path: str):
        """Export all employees to CSV file."""
        employees = self.get_all_employees()
        if not employees:
            return
        
        # Get all possible keys from first employee
        fieldnames = list(employees[0].keys())
        
        with open(file_path, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(employees)
    
    def import_from_csv(self, file_path: str) -> int:
        """Import employees from CSV file."""
        if not os.path.exists(file_path):
            return 0
        
        count = 0
        with open(file_path, 'r', encoding='utf-8') as csvfile:
            reader = csv.DictReader(csvfile)
            for row in reader:
                # Remove id if present to avoid conflict
                row.pop('id', None)
                # Convert date strings if needed (they are already strings)
                self.model.add(row)
                count += 1
        
        return count