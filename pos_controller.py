# controllers/pos_controller.py - POS/Billing main controller

from PySide6.QtCore import QObject
from PySide6.QtWidgets import QMessageBox
from views.pos_view import POSView
from services.sale_service import SaleService
from services.stock_service import StockService
from services.customer_service import CustomerService
from core.logger import app_logger
from typing import Optional


class POSController(QObject):
    """Main POS billing controller."""
    
    def __init__(self, view: POSView):
        super().__init__()
        self.view = view
        self.sale_service = SaleService()
        self.stock_service = StockService()
        self.customer_service = CustomerService()
        
        self.current_cart = []
        self.current_customer_id = None
        self.current_discount_percent = 0
        self.current_tax_percent = 0
        
        self.bind_signals()
    
    def bind_signals(self):
        """Connect view signals to controller methods."""
        try:
            if hasattr(self.view, 'product_searched'):
                self.view.product_searched.connect(self.search_product)
            if hasattr(self.view, 'add_to_cart'):
                self.view.add_to_cart.connect(self.add_item_to_cart)
            if hasattr(self.view, 'remove_from_cart'):
                self.view.remove_from_cart.connect(self.remove_item_from_cart)
            if hasattr(self.view, 'update_quantity'):
                self.view.update_quantity.connect(self.update_item_quantity)
            if hasattr(self.view, 'apply_discount'):
                self.view.apply_discount.connect(self.apply_discount)
            if hasattr(self.view, 'print_bill'):
                self.view.print_bill.connect(self.print_receipt)
            if hasattr(self.view, 'save_bill'):
                self.view.save_bill.connect(self.save_sale)
            if hasattr(self.view, 'clear_cart'):
                self.view.clear_cart.connect(self.clear_cart)
        except Exception as e:
            app_logger.error(f"Error binding signals: {e}")
    
    def search_product(self, search_term: str):
        """Search for products."""
        try:
            if not search_term.strip():
                return
            
            # Try to get by barcode first
            product = self.stock_service.product_model.get_by_barcode(search_term)
            if product:
                self.add_product_to_cart(product)
                return
            
            # Try by code
            product = self.stock_service.product_model.get_by_code(search_term)
            if product:
                self.add_product_to_cart(product)
                return
            
            # Search by name
            results = self.stock_service.search_products('name', search_term)
            if results:
                if len(results) == 1:
                    self.add_product_to_cart(results[0])
        except Exception as e:
            app_logger.error(f"Error searching product: {e}")
    
    def add_product_to_cart(self, product: dict):
        """Add product to cart."""
        try:
            if product.get('stock_quantity', 0) <= 0:
                QMessageBox.warning(self.view, "Out of Stock", f"{product.get('name')} is out of stock")
                return
            
            for item in self.current_cart:
                if item.get('product_id') == product.get('id'):
                    item['quantity'] += 1
                    item['line_total'] = item['quantity'] * item['unit_price']
                    self.refresh_cart_display()
                    return
            
            item = {
                'product_id': product.get('id'),
                'item_name': product.get('name'),
                'quantity': 1,
                'unit_price': float(product.get('sale_price', 0)),
                'discount_percent': 0,
                'discount_amount': 0,
                'line_total': float(product.get('sale_price', 0))
            }
            
            self.current_cart.append(item)
            self.refresh_cart_display()
        except Exception as e:
            app_logger.error(f"Error adding to cart: {e}")
    
    def add_item_to_cart(self, item_data: dict):
        """Add item to cart (from signal)."""
        self.add_product_to_cart(item_data)
    
    def remove_item_from_cart(self, index: int):
        """Remove item from cart."""
        try:
            if 0 <= index < len(self.current_cart):
                self.current_cart.pop(index)
                self.refresh_cart_display()
        except Exception as e:
            app_logger.error(f"Error removing from cart: {e}")
    
    def update_item_quantity(self, index: int, quantity: int):
        """Update cart item quantity."""
        try:
            if 0 <= index < len(self.current_cart) and quantity > 0:
                self.current_cart[index]['quantity'] = quantity
                self.current_cart[index]['line_total'] = quantity * self.current_cart[index]['unit_price']
                self.refresh_cart_display()
        except Exception as e:
            app_logger.error(f"Error updating quantity: {e}")
    
    def apply_discount(self, discount_percent: float):
        """Apply discount to sale."""
        try:
            self.current_discount_percent = max(0, min(100, discount_percent))
            self.refresh_cart_display()
        except Exception as e:
            app_logger.error(f"Error applying discount: {e}")
    
    def refresh_cart_display(self):
        """Refresh cart display with current totals."""
        try:
            subtotal = sum(item.get('line_total', 0) for item in self.current_cart)
            discount_amount = (subtotal * self.current_discount_percent) / 100
            taxable = subtotal - discount_amount
            tax_amount = (taxable * self.current_tax_percent) / 100
            total = taxable + tax_amount
            
            if hasattr(self.view, 'update_cart_totals'):
                self.view.update_cart_totals({
                    'items': self.current_cart,
                    'subtotal': subtotal,
                    'discount_percent': self.current_discount_percent,
                    'discount_amount': discount_amount,
                    'tax_percent': self.current_tax_percent,
                    'tax_amount': tax_amount,
                    'total': total
                })
        except Exception as e:
            app_logger.error(f"Error refreshing cart: {e}")
    
    def clear_cart(self):
        """Clear cart."""
        self.current_cart = []
        self.current_customer_id = None
        self.current_discount_percent = 0
        self.refresh_cart_display()
    
    def save_sale(self, payment_method: str = 'cash', amount_paid: float = 0, is_credit: bool = False):
        """Save and complete sale."""
        try:
            if not self.current_cart:
                QMessageBox.warning(self.view, "Empty Cart", "Please add items to cart")
                return
            
            success, sale_id, invoice = self.sale_service.create_sale(
                customer_id=self.current_customer_id,
                items=self.current_cart,
                discount_percent=self.current_discount_percent,
                tax_percent=self.current_tax_percent,
                payment_method=payment_method,
                is_credit=is_credit,
                user_id=None
            )
            
            if success:
                QMessageBox.information(self.view, "Sale Saved", f"Invoice {invoice} saved successfully")
                self.clear_cart()
            else:
                QMessageBox.critical(self.view, "Error", f"Failed to save sale: {invoice}")
        except Exception as e:
            app_logger.error(f"Error saving sale: {e}")
            QMessageBox.critical(self.view, "Error", str(e))
    
    def print_receipt(self):
        """Print receipt."""
        try:
            QMessageBox.information(self.view, "Print", "Print functionality ready for integration")
        except Exception as e:
            app_logger.error(f"Error printing: {e}")