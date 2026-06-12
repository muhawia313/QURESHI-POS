# services/stock_service.py - Stock management logic (without pandas, using csv only)
from typing import List, Dict, Optional, Tuple
from models.product import Product
from models.supplier import Supplier
from models.stock_movement import StockMovement
from core.logger import app_logger
import csv
import os


class StockService:
    """Service for handling stock/inventory operations."""
    
    def __init__(self):
        self.product_model = Product()
        self.supplier_model = Supplier()
        self.movement_model = StockMovement()
    
    # View -> DB field alias map. Some fields use different names in the form
    # (legacy short names) than in the actual SQL columns.
    _VIEW_TO_DB = {
        'serial': 'code',
        'sale_price': 'retail_price',  # 'sale_price' form key -> retail_price column
    }

    def _normalize_data(self, data: Dict) -> Dict:
        """Normalize a form-style dict to use DB column names everywhere."""
        out = {}
        for k, v in data.items():
            db_key = self._VIEW_TO_DB.get(k, k)
            out[db_key] = v
        return out

    def add_product(self, data: Dict) -> Tuple[bool, int, str]:
        """Add new product to stock with all fields."""
        try:
            # Validate required fields
            if not data.get('name'):
                return False, -1, "Product name is required"
            bc = (data.get('barcode') or '').strip()
            if bc:
                existing = self.product_model.get_by_barcode(bc)
                if existing:
                    return False, -1, 'Barcode already exists / یہ بارکوڈ پہلے سے موجود ہے'
            serial = (data.get('serial') or '').strip()
            if serial:
                existing = self.product_model.get_by_code(serial)
                if existing:
                    return False, -1, 'Serial number already exists / سیریل نمبر پہلے سے موجود ہے'
            retail_price = float(data.get('retail_price', 0))
            if retail_price <= 0:
                return False, -1, "Valid retail price is required"

            # Start with legacy explicit mapping (preserves previous behavior)
            model_data = {
                'name': data.get('name', ''),
                'code': data.get('serial', ''),          # serial number
                'barcode': data.get('barcode', ''),
                'description': data.get('description', ''),
                'category': data.get('category', ''),
                'purchase_price': float(data.get('purchase_price', 0)),
                'sale_price': retail_price,
                'wholesale_price': float(data.get('wholesale_price', 0)),
                'stock_quantity': int(data.get('stock', 0)),
                'low_stock_alert': int(data.get('low_stock', 5)),
                'image_path': data.get('image', ''),
                'is_service': 0,
                # New fields from enhanced form
                'supplier': data.get('supplier', ''),
                'supplier_phone': data.get('supplier_phone', ''),
                'warranty': int(data.get('warranty', 0)),
                'batch_no': data.get('batch', ''),
                'expiry_date': data.get('expiry', ''),
                'location': data.get('location', '')
            }
            # Pass through any extra dynamic fields (brand, imei_number1,
            # storage_variant, etc.) that the user supplied but that don't
            # appear in the legacy map. The model filters by table_info so
            # unknown fields are dropped safely.
            for k, v in data.items():
                if k not in model_data and k not in self._VIEW_TO_DB:
                    model_data[k] = v
            product_id = self.product_model.add(model_data)
            if product_id > 0:
                stock_qty = int(data.get('stock', 0))
                if stock_qty != 0:
                    self.movement_model.log(product_id, data.get('name', ''), stock_qty, 'IN', 'Initial stock / نیا اسٹاک', stock_qty)
                return True, product_id, "Product added successfully"
            else:
                return False, -1, "Failed to add product"
        except Exception as e:
            app_logger.error(f"Error adding product: {e}")
            return False, -1, str(e)

    def update_product(self, product_id: int, data: Dict) -> Tuple[bool, str]:
        """Update product details including all fields."""
        try:
            bc = (data.get('barcode') or '').strip()
            if bc:
                existing = self.product_model.get_by_barcode(bc)
                if existing and existing.get('id') != product_id:
                    return False, 'Barcode already exists / یہ بارکوڈ پہلے سے موجود ہے'
            serial = (data.get('serial') or '').strip()
            if serial:
                existing = self.product_model.get_by_code(serial)
                if existing and existing.get('id') != product_id:
                    return False, 'Serial number already exists / سیریل نمبر پہلے سے موجود ہے'
            # Read old product before update for stock delta
            old = self.product_model.get_by_id(product_id) or {}
            new_stock = int(data.get('stock', 0))
            old_stock = int(old.get('stock_quantity', 0))
            # Map view fields to model fields
            model_data = {
                'name': data.get('name', ''),
                'code': data.get('serial', ''),
                'barcode': data.get('barcode', ''),
                'category': data.get('category', ''),
                'purchase_price': float(data.get('purchase_price', 0)),
                'sale_price': float(data.get('retail_price', 0)),
                'wholesale_price': float(data.get('wholesale_price', 0)),
                'stock_quantity': new_stock,
                'low_stock_alert': int(data.get('low_stock', 5)),
                'image_path': (data.get('image', '').strip()
                               or old.get('image_path', '')),
                # New fields
                'supplier': data.get('supplier', ''),
                'supplier_phone': data.get('supplier_phone', ''),
                'warranty': int(data.get('warranty', 0)),
                'batch_no': data.get('batch', ''),
                'expiry_date': data.get('expiry', ''),
                'location': data.get('location', '')
            }
            for k, v in data.items():
                if k not in model_data and k not in self._VIEW_TO_DB:
                    model_data[k] = v
            result = self.product_model.update(product_id, model_data)
            if result:
                delta = new_stock - old_stock
                if delta != 0:
                    self.movement_model.log(product_id, data.get('name', old.get('name', '')),
                                            abs(delta), 'IN' if delta > 0 else 'OUT',
                                            'Manual edit / ترمیم', new_stock)
                return True, "Product updated successfully"
            else:
                return False, "Failed to update product"
        except Exception as e:
            app_logger.error(f"Error updating product: {e}")
            return False, str(e)
    
    def delete_product(self, product_id: int) -> Tuple[bool, str]:
        """Delete product from stock."""
        try:
            result = self.product_model.delete(product_id)
            if result:
                return True, "Product deleted successfully"
            else:
                return False, "Failed to delete product"
        except Exception as e:
            app_logger.error(f"Error deleting product: {e}")
            return False, str(e)
    
    def get_all_products(self) -> List[Dict]:
        """Get all products."""
        try:
            return self.product_model.get_all()
        except Exception as e:
            app_logger.error(f"Error getting products: {e}")
            return []
    
    def search_products(self, search_type: str, value: str) -> List[Dict]:
        """Search products by name, barcode, or code."""
        try:
            return self.product_model.search(search_type, value)
        except Exception as e:
            app_logger.error(f"Error searching products: {e}")
            return []
    
    def get_low_stock_products(self) -> List[Dict]:
        """Get products with low stock."""
        try:
            return self.product_model.get_low_stock_products()
        except Exception as e:
            app_logger.error(f"Error getting low stock products: {e}")
            return []
    
    def update_stock_quantity(self, product_id: int, quantity_change: int, reason: str = '') -> Tuple[bool, str]:
        """Update product stock quantity (positive adds, negative subtracts)."""
        try:
            result = self.product_model.update_stock(product_id, quantity_change)
            if result:
                new_qty = self.product_model.get_stock_quantity(product_id)
                prod = self.product_model.get_by_id(product_id) or {}
                self.movement_model.log(product_id, prod.get('name', ''), abs(quantity_change),
                                        'IN' if quantity_change >= 0 else 'OUT',
                                        reason or ('Stock added' if quantity_change >= 0 else 'Stock removed'),
                                        new_qty)
                return True, f"Stock updated. New quantity: {new_qty}"
            else:
                return False, "Failed to update stock"
        except Exception as e:
            app_logger.error(f"Error updating stock: {e}")
            return False, str(e)
    
    def transfer_stock(self, from_location: str, to_location: str, quantity: int) -> Tuple[bool, str]:
        """
        Transfer stock from one location to another.
        NOTE: This feature is not fully implemented. The current system does not support
        location-based stock transfer. Please use product-to-product transfer instead.
        """
        try:
            # Log the attempt and return a friendly message
            app_logger.warning(f"Stock transfer attempted from '{from_location}' to '{to_location}' with qty {quantity} - not implemented.")
            return False, "Stock transfer by location is not implemented. Use product ID based transfer instead."
        except Exception as e:
            app_logger.error(f"Error in transfer_stock: {e}")
            return False, str(e)
    
    def get_stock_value(self) -> float:
        """Calculate total stock value at cost price."""
        try:
            products = self.product_model.get_all()
            total_value = sum(
                float(p.get('purchase_price', 0)) * int(p.get('stock_quantity', 0))
                for p in products
            )
            return total_value
        except Exception as e:
            app_logger.error(f"Error calculating stock value: {e}")
            return 0.0
    
    def get_product_by_barcode(self, barcode: str) -> Optional[Dict]:
        """Get product by barcode."""
        try:
            return self.product_model.get_by_barcode(barcode)
        except Exception as e:
            app_logger.error(f"Error getting product by barcode: {e}")
            return None
    
    def get_product_by_id(self, product_id: int) -> Optional[Dict]:
        """Get product by ID."""
        try:
            return self.product_model.get_by_id(product_id)
        except Exception as e:
            app_logger.error(f"Error getting product by ID: {e}")
            return None
    
    def get_stock_report(self) -> Dict:
        """Generate stock report."""
        try:
            products = self.product_model.get_all()
            low_stock = self.product_model.get_low_stock_products()
            report = {
                'total_products': len(products),
                'total_items': sum(int(p.get('stock_quantity', 0)) for p in products),
                'total_value': self.get_stock_value(),
                'low_stock_items': len(low_stock),
                'low_stock_products': low_stock
            }
            return report
        except Exception as e:
            app_logger.error(f"Error generating stock report: {e}")
            return {}
    
    # ------------------------------------------------------------------
    # Import/Export (CSV only)
    # ------------------------------------------------------------------
    def import_from_file(self, file_path: str) -> int:
        """Import products from CSV file (Excel not supported)."""
        try:
            if not file_path.endswith('.csv'):
                raise ValueError("Only CSV files are supported.")
            count = 0
            with open(file_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    data = {
                        'name': row.get('name', ''),
                        'code': row.get('code', ''),
                        'barcode': row.get('barcode', ''),
                        'category': row.get('category', ''),
                        'purchase_price': float(row.get('purchase_price', 0)),
                        'sale_price': float(row.get('sale_price', 0)),
                        'wholesale_price': float(row.get('wholesale_price', 0)),
                        'stock_quantity': int(row.get('stock_quantity', 0)),
                        'low_stock_alert': int(row.get('low_stock_alert', 5)),
                        'image_path': row.get('image_path', ''),
                        # New fields
                        'supplier': row.get('supplier', ''),
                        'supplier_phone': row.get('supplier_phone', ''),
                        'warranty': int(row.get('warranty', 0)) if row.get('warranty') else 0,
                        'batch_no': row.get('batch_no', ''),
                        'expiry_date': row.get('expiry_date', ''),
                        'location': row.get('location', '')
                    }
                    self.product_model.add(data)
                    count += 1
            app_logger.info(f"Imported {count} products from {file_path}")
            return count
        except Exception as e:
            app_logger.error(f"Import error: {e}")
            raise e
    
    def export_to_file(self, file_path: str):
        """Export all products to CSV file."""
        try:
            products = self.get_all_products()
            if not products:
                app_logger.warning("No products to export")
                return
            if not file_path.endswith('.csv'):
                file_path += '.csv'
            with open(file_path, 'w', newline='', encoding='utf-8') as f:
                # Get fieldnames from first product (includes all new fields)
                fieldnames = list(products[0].keys())
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(products)
            app_logger.info(f"Exported {len(products)} products to {file_path}")
        except Exception as e:
            app_logger.error(f"Export error: {e}")
            raise e
    
    def get_stock_history(self, product_id: int) -> List[Dict]:
        """Get stock movement history for a product."""
        return self.movement_model.get_for_product(product_id)

    def get_all_stock_history(self, direction=None) -> List[Dict]:
        """Get all stock movements, optionally filtered by direction ('IN'/'OUT')."""
        if direction:
            all_movements = self.movement_model.get_all()
            return [m for m in all_movements if m.get('direction') == direction]
        return self.movement_model.get_all()

    def get_low_stock_items(self) -> List[Dict]:
        """Alias for get_low_stock_products to match controller."""
        return self.get_low_stock_products()