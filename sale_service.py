# services/sale_service.py - Sale processing logic

from typing import List, Dict, Optional, Tuple
from models.sale import Sale
from models.sale_item import SaleItem
from models.product import Product
from models.customer import Customer
from models.credit_transaction import CreditTransaction
from core.logger import app_logger


class SaleService:
    """Service for handling sale/invoice operations."""
    
    def __init__(self):
        self.sale_model = Sale()
        self.sale_item_model = SaleItem()
        self.product_model = Product()
        self.customer_model = Customer()
        self.credit_model = CreditTransaction()
    
    def create_sale(self, customer_id: Optional[int], items: List[Dict], discount_percent: float = 0,
                   tax_percent: float = 0, payment_method: str = 'cash', 
                   is_credit: bool = False, user_id: Optional[int] = None, notes: str = '') -> Tuple[bool, int, str]:
        """Create a complete sale with items."""
        try:
            # Validate items
            if not items:
                return False, -1, "No items in sale"
            
            # Check stock availability
            for item in items:
                if item.get('product_id'):
                    if not self.product_model.is_in_stock(item.get('product_id'), item.get('quantity', 1)):
                        product = self.product_model.get_by_id(item.get('product_id'))
                        return False, -1, f"Insufficient stock for {product.get('name') if product else 'product'}"
            
            # Calculate totals
            subtotal = sum(float(item.get('line_total', 0)) for item in items)
            discount_amount = (subtotal * discount_percent) / 100
            taxable_amount = subtotal - discount_amount
            tax_amount = (taxable_amount * tax_percent) / 100
            total = taxable_amount + tax_amount
            
            # Check credit eligibility if credit sale
            if is_credit and customer_id:
                if not self.customer_model.can_buy_on_credit(customer_id, total):
                    return False, -1, "Customer credit limit exceeded"
            
            # Create sale record
            sale_data = {
                'customer_id': customer_id,
                'subtotal': subtotal,
                'discount_percent': discount_percent,
                'discount_amount': discount_amount,
                'tax_percent': tax_percent,
                'tax_amount': tax_amount,
                'total': total,
                'payment_method': payment_method,
                'amount_paid': 0 if is_credit else total,
                'balance_due': total if is_credit else 0,
                'is_credit_sale': 1 if is_credit else 0,
                'user_id': user_id,
                'notes': notes
            }
            
            sale_id = self.sale_model.add(sale_data)
            if sale_id <= 0:
                return False, -1, "Failed to create sale"
            
            # Add sale items and update stock
            for item in items:
                item_data = {
                    'sale_id': sale_id,
                    'product_id': item.get('product_id'),
                    'service_id': item.get('service_id'),
                    'item_name': item.get('item_name', ''),
                    'quantity': item.get('quantity', 1),
                    'unit_price': item.get('unit_price', 0),
                    'discount_percent': item.get('discount_percent', 0),
                    'discount_amount': item.get('discount_amount', 0),
                    'line_total': item.get('line_total', 0)
                }
                
                item_id = self.sale_item_model.add(item_data)
                if item_id <= 0:
                    # Rollback: delete sale
                    self.sale_model.delete(sale_id)
                    return False, -1, "Failed to add sale item"
                
                # Update product stock
                if item.get('product_id'):
                    self.product_model.update_stock(item.get('product_id'), -item.get('quantity', 1))
            
            # Handle credit
            if is_credit and customer_id:
                # Update customer balance
                self.customer_model.update_balance(customer_id, total)
                
                # Create credit transaction
                self.credit_model.add({
                    'customer_id': customer_id,
                    'sale_id': sale_id,
                    'transaction_type': 'debit',
                    'amount': total,
                    'description': f'Credit sale - Invoice {self.sale_model.get_by_id(sale_id).get("invoice_number")}'
                })
            
            app_logger.info(f"Sale created successfully: ID {sale_id}, Total: {total:.2f}\"")
            invoice_number = self.sale_model.get_by_id(sale_id).get('invoice_number', '')
            return True, sale_id, invoice_number
            
        except Exception as e:
            app_logger.error(f"Error creating sale: {e}")
            return False, -1, str(e)
    
    def get_sale(self, sale_id: int) -> Optional[Dict]:
        """Get sale with all details."""
        try:
            sale = self.sale_model.get_by_id(sale_id)
            if not sale:
                return None
            
            # Add items
            items = self.sale_item_model.get_by_sale(sale_id)
            sale['items'] = items
            
            # Add customer info if exists
            if sale.get('customer_id'):
                customer = self.customer_model.get_by_id(sale.get('customer_id'))
                sale['customer'] = customer
            
            return sale
        except Exception as e:
            app_logger.error(f"Error getting sale: {e}")
            return None
    
    def get_all_sales(self, limit: Optional[int] = None) -> List[Dict]:
        """Get all sales."""
        try:
            return self.sale_model.get_all(limit)
        except Exception as e:
            app_logger.error(f"Error getting sales: {e}")
            return []
    
    def get_customer_sales(self, customer_id: int) -> List[Dict]:
        """Get all sales for a customer."""
        try:
            return self.sale_model.get_by_customer(customer_id)
        except Exception as e:
            app_logger.error(f"Error getting customer sales: {e}")
            return []
    
    def get_sales_by_date(self, from_date: str, to_date: str) -> List[Dict]:
        """Get sales within date range."""
        try:
            return self.sale_model.search_by_date_range(from_date, to_date)
        except Exception as e:
            app_logger.error(f"Error getting sales by date: {e}")
            return []
    
    def calculate_total_sales(self, from_date: str = None, to_date: str = None) -> float:
        """Calculate total sales amount."""
        try:
            if from_date and to_date:
                sales = self.sale_model.search_by_date_range(from_date, to_date)
            else:
                sales = self.sale_model.get_all()
            
            return sum(float(s.get('total', 0)) for s in sales)
        except Exception as e:
            app_logger.error(f"Error calculating total sales: {e}")
            return 0.0
    
    def void_sale(self, sale_id: int) -> Tuple[bool, str]:
        """Void/cancel a sale and restore stock."""
        try:
            sale = self.sale_model.get_by_id(sale_id)
            if not sale:
                return False, "Sale not found"
            
            # Get items
            items = self.sale_item_model.get_by_sale(sale_id)
            
            # Restore stock
            for item in items:
                if item.get('product_id'):
                    self.product_model.update_stock(item.get('product_id'), item.get('quantity', 1))
            
            # If credit sale, reverse credit transaction
            if sale.get('is_credit_sale') and sale.get('customer_id'):
                self.customer_model.update_balance(sale.get('customer_id'), -sale.get('total', 0))
                self.credit_model.add({
                    'customer_id': sale.get('customer_id'),
                    'sale_id': sale_id,
                    'transaction_type': 'credit',
                    'amount': sale.get('total', 0),
                    'description': f'Void sale - Invoice {sale.get("invoice_number")}'
                })
            
            # Delete sale
            self.sale_model.delete(sale_id)
            self.sale_item_model.delete_by_sale(sale_id)
            
            app_logger.info(f"Sale voided: ID {sale_id}")
            return True, "Sale voided successfully"
            
        except Exception as e:
            app_logger.error(f"Error voiding sale: {e}")
            return False, str(e)