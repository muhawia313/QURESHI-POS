# views/stock_helpers.py - Supporting logic, constants, field manager, branding, and small widgets

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QGroupBox,
    QLabel, QLineEdit, QPushButton, QTableWidget, QTableWidgetItem,
    QHeaderView, QSpinBox, QDoubleSpinBox, QComboBox, QCheckBox,
    QDialog, QFormLayout, QDialogButtonBox, QScrollArea, QSplitter,
    QFrame, QMessageBox, QFileDialog, QTabWidget, QDateEdit,
    QTextEdit, QCompleter, QButtonGroup, QRadioButton,
    QListWidget, QListWidgetItem, QApplication, QInputDialog,
    QSizePolicy, QAbstractScrollArea, QToolButton, QStackedWidget,
    QScrollBar, QAbstractItemView, QProgressDialog, QMenu,
    QProgressBar, QSpacerItem, QFontDialog, QColorDialog
)
from PySide6.QtGui import (
    QFont, QIcon, QPixmap, QColor, QDoubleValidator, QPainter,
    QKeySequence, QShortcut, QPen, QBrush, QPageSize, QImage,
    QFontMetrics, QResizeEvent, QTransform, QPalette, QAction
)
from PySide6.QtCore import (
    Qt, QDate, Signal, QEvent, QStringListModel, QTimer,
    QRect, QRectF, QSize, QSettings, QSizeF, QPropertyAnimation,
    QEasingCurve, QPoint, QSortFilterProxyModel
)
from PySide6.QtPrintSupport import QPrinter, QPrintDialog
from PySide6.QtCharts import QChartView, QChart, QPieSeries, QBarSeries, QBarSet, QBarCategoryAxis, QValueAxis

import os
import csv
import json
import random
import string
import re
from datetime import datetime, timedelta
from io import BytesIO
from collections import defaultdict

# ---------- Optional dependencies ----------
try:
    import qrcode
    QR_AVAILABLE = True
except ImportError:
    QR_AVAILABLE = False

try:
    import barcode
    from barcode.writer import ImageWriter
    BARCODE_AVAILABLE = True
except ImportError:
    BARCODE_AVAILABLE = False

try:
    from PIL import Image, ImageDraw, ImageFont
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

try:
    import openpyxl
    EXCEL_AVAILABLE = True
except Exception:
    EXCEL_AVAILABLE = False


from views.stock_theme import apply_unified_theme, UNIFIED_QSS, _sb_as_needed, _sb_always_on

SHOP_TYPES = {
    'general':    {'en': 'General Store',          'ur': 'جنرل سٹور'},
    'mobile':     {'en': 'Mobile / Electronics',   'ur': 'موبائل / الیکٹرانکس'},
    'shoe':       {'en': 'Shoe / Footwear',        'ur': 'جوتوں کی دکان'},
    'book':       {'en': 'Book Shop',              'ur': 'کتابوں کی دکان'},
    'grocery':    {'en': 'Grocery / Supermarket',  'ur': 'گروسری / سپر مارکیٹ'},
    'clothing':   {'en': 'Clothing / Apparel',     'ur': 'کپڑوں کی دکان'},
    'restaurant': {'en': 'Restaurant',             'ur': 'ریستوران'},
    'pharmacy':   {'en': 'Pharmacy / Medical',     'ur': 'دواخانہ / میڈیکل'},
    'jewelry':    {'en': 'Jewelry Shop',           'ur': 'زیورات کی دکان'},
    'hardware':   {'en': 'Hardware & Building',    'ur': 'ہارڈویئر / تعمیراتی'},
    'cosmetics':  {'en': 'Cosmetics / Beauty',     'ur': 'کاسمیٹکس / بیوٹی'},
    'gift':       {'en': 'Gift & Novelty',         'ur': 'گفٹ / نوویلٹی'},
    'stationery': {'en': 'Stationery / Office',    'ur': 'اسٹیشنری / آفس'},
    'sports':     {'en': 'Sports Goods',           'ur': 'کھیلوں کا سامان'},
    'paint':      {'en': 'Paint & Decor',          'ur': 'پینٹ / ڈیکور'},
    'electrical': {'en': 'Electrical Components',  'ur': 'الیکٹریکل پرزے'},
    'garden':     {'en': 'Gardening / Plant',      'ur': 'گارڈننگ / پلانٹ'},
    'bakery':     {'en': 'Bakery / Confectionery', 'ur': 'بیکری / کنفیکشنری'},
    'pet':        {'en': 'Pet Supply Store',       'ur': 'پالتو جانوروں کا سامان'},
    'auto':       {'en': 'Auto Parts',             'ur': 'آٹو موبائل پرزے'},
    'organic':    {'en': 'Organic / Health Food',  'ur': 'آرگینک / ہیلتھ فوڈ'},
    'toy':        {'en': 'Toy Shop',               'ur': 'کھلونوں کی دکان'},
    'art':        {'en': 'Art & Craft',            'ur': 'آرٹ / کرافٹ'},
    'liquor':     {'en': 'Liquor / Wine',          'ur': 'شراب کی دکان'},
    'furniture':  {'en': 'Furniture Store',        'ur': 'فرنیچر کی دکان'},
    'wrapping':   {'en': 'Gift Wrapping Service',  'ur': 'گفٹ ریپنگ سروس'},
}

COMMON_FIELDS = [
    'product_name','product_code','barcode','serial_number','category',
    'description','purchase_price','retail_price','wholesale_price',
    'stock_quantity','low_stock_alert','unit','supplier_name','supplier_phone',
    'supplier_email','supplier_address','supplier_company','warranty_period',
    'warranty_type','warranty_notes','location','batch_number','expiry_date',
    'expiry_alert_days','manufacturing_date','manufacturer','country_of_origin',
    'tags','notes','product_image',
]

SHOP_FIELDS = {
    'general': COMMON_FIELDS + ['brand','model','sku'],
    'mobile': COMMON_FIELDS + ['brand','model','storage_variant','ram_variant',
        'mobile_color','display_type','screen_size','battery_capacity',
        'network_variant','imei_number1','imei_number2','os_version',
        'processor','camera_specs','part_number','oem_number',
        'compatible_models','alternative_models','original_copy_status',
        'quality_grade','vendor_part_code','voltage','power_rating',
        'frequency','energy_class','electronics_model_number',
        'electronics_serial_number','manufacturer_warranty'],
    'shoe': COMMON_FIELDS + ['shoe_size','shoe_width','gender','shoe_color',
        'material','sole_material','heel_height','season','style','shoe_type',
        'closure_type','waterproof','shoe_brand','shoe_model','shoe_manufacturer',
        'inventory_grid','footwear_category','insole_type','outsole_type'],
    'book': COMMON_FIELDS + ['isbn','book_title','author','publisher','edition',
        'publication_year','language','genre','book_format','number_of_pages',
        'condition','is_donated','donation_date','donation_source',
        'is_first_edition','is_signed','is_bestseller','price','cost_price',
        'book_barcode','location','book_series','volume_number'],
    'grocery': COMMON_FIELDS + ['weight','weight_unit','volume','volume_unit',
        'package_quantity','package_type','dietary_info','is_perishable',
        'storage_temperature','nutritional_info','ingredients','allergens',
        'brand','supplier_batch','price_per_unit','reorder_level',
        'discount_percentage','discount_amount','tax_percentage','is_taxable',
        'offer_text','recipe_code','serving_size','calories','preparation_time',
        'cooking_time','kitchen_section','food_category'],
    'clothing': COMMON_FIELDS + ['clothing_size','clothing_color','clothing_brand',
        'fabric','gender','season','style','pattern','collection',
        'clothing_category','age_group','care_instructions','size_chart',
        'inventory_matrix','sub_category','fit_type'],
    'restaurant': COMMON_FIELDS + ['recipe_code','ingredients','serving_size',
        'calories','preparation_time','cooking_time','food_category','food_type',
        'expiry_time','storage_temperature','kitchen_section','allergen_info',
        'spice_level'],
    'pharmacy': COMMON_FIELDS + ['medicine_name','generic_name','strength',
        'dosage_form','prescription_required','manufacturer','batch_number',
        'expiry_date','mrp','trade_price','gst_percentage','hsn_code',
        'storage_condition','schedule_type','doctor_name','patient_name',
        'prescription_id','usage_instructions','side_effects','contraindications',
        'manufacturer_date'],
    'jewelry': COMMON_FIELDS + ['jewelry_type','material','purity','weight',
        'gemstone_type','gemstone_weight','gemstone_clarity','gemstone_color',
        'jewelry_serial','jewelry_barcode','appraisal_value','certificate_number',
        'certificate_issuer','is_old_gold','exchange_policy','making_charges',
        'wastage_percentage','purity_certificate','design_name','collection'],
    'hardware': COMMON_FIELDS + ['hardware_category','part_number',
        'vendor_part_code','size','length','width','height','diameter',
        'thickness','material','color','brand','unit_of_measure',
        'weight_per_unit','barcode','hazardous','safety_instructions',
        'warranty_period'],
    'cosmetics': COMMON_FIELDS + ['brand','product_line','shade_color','finish',
        'skin_type','ingredients','is_organic','is_vegan','is_cruelty_free',
        'is_halal','volume','weight','spf','expiry_date','batch_number',
        'usage_instructions','benefits','caution','country_of_origin'],
    'gift': COMMON_FIELDS + ['occasion','recipient_type','gift_category','theme',
        'is_personalizable','is_handmade','material','color','packaging_type',
        'is_eco_friendly'],
    'stationery': COMMON_FIELDS + ['stationery_type','brand','color','size',
        'material','page_count','binding_type','ink_color','tip_size',
        'is_refillable','sheet_size','gsm','ruling_type','features'],
    'sports': COMMON_FIELDS + ['sports_category','sport_type','brand','size',
        'color','material','gender','age_group','weight','barcode',
        'skill_level','season','team_name','player_name'],
    'paint': COMMON_FIELDS + ['paint_type','color','finish','base_type',
        'coverage_area','drying_time','is_low_voc','is_eco_friendly',
        'surface_type','application_method','brand','size','batch_number',
        'manufacturer_date','expiry_date'],
    'electrical': COMMON_FIELDS + ['component_type','voltage_rating',
        'current_rating','power_rating','resistance','capacitance','tolerance',
        'pin_count','mounting_type','operating_temperature','brand','part_number',
        'datasheet_url','is_rohs_compliant'],
    'garden': COMMON_FIELDS + ['plant_type','scientific_name',
        'sunlight_requirement','water_requirement','soil_type',
        'fertilizer_requirement','growth_rate','max_height','is_annual',
        'is_perennial','is_indoor','is_outdoor','care_instructions','pot_size',
        'seeds_packet','germination_days'],
    'bakery': COMMON_FIELDS + ['product_type','ingredients','recipe_code',
        'weight','unit','shelf_life','storage_temperature','is_eggless',
        'is_gluten_free','is_vegan','is_halal','calories','preparation_time',
        'cooking_time','decoration_type','custom_message','occasion'],
    'pet': COMMON_FIELDS + ['pet_type','animal_species','brand','flavor','size',
        'weight','unit','ingredients','is_organic','is_grain_free','life_stage',
        'health_benefit','is_chewable','is_collapsible','material',
        'safety_certification'],
    'auto': COMMON_FIELDS + ['vehicle_make','vehicle_model','vehicle_year',
        'part_type','part_number','oem_number','brand','material','weight',
        'dimensions','fitment_notes','warranty_period'],
    'organic': COMMON_FIELDS + ['is_organic','is_non_gmo','is_gluten_free',
        'is_vegan','is_halal','is_kosher','certification','ingredients',
        'nutritional_info','health_claim','expiry_date','batch_number',
        'country_of_origin'],
    'toy': COMMON_FIELDS + ['toy_type','brand','material','age_group','gender',
        'safety_certification','is_battery_operated','battery_type',
        'is_educational','skill_development','dimensions','weight',
        'assembly_required','manual_included'],
    'art': COMMON_FIELDS + ['art_type','brand','color','size','material',
        'acid_free','archival_quality','is_non_toxic','usage_type','skill_level',
        'set_contents','instructions_included'],
    'liquor': COMMON_FIELDS + ['alcohol_type','brand','vintage','region',
        'grape_variety','alcohol_percentage','bottle_size','aging_period',
        'tasting_notes','food_pairing','is_organic','is_vegan','sulfite_free',
        'import_country'],
    'furniture': COMMON_FIELDS + ['furniture_type','brand','material','color',
        'dimensions','weight','assembly_required','warranty_period',
        'delivery_charge','care_instructions','style','room_type',
        'is_customizable'],
    'wrapping': COMMON_FIELDS + ['wrapping_type','paper_type','color','size',
        'is_recyclable','is_biodegradable','occasion','ribbon_type','add_on',
        'delivery_option'],
}

class DynamicFieldManager:
    """Singleton manager with shop-type-aware bilingual field definitions."""
    ORG = 'QureshiSoft'
    APP = 'POS_System'
    SHOP_KEY = 'current_shop_type'
    CUSTOM_FIELDS_KEY = 'custom_product_fields_v3'
    COLUMN_SETTINGS_KEY = 'table_column_settings_v3'
    DASHBOARD_SETTINGS_KEY = 'dashboard_settings_v3'
    LABEL_SETTINGS_KEY = 'label_settings_v3'
    SEARCH_SETTINGS_KEY = 'search_settings_v3'

    TYPE_STRING = 'string'
    TYPE_TEXT = 'text'
    TYPE_INTEGER = 'integer'
    TYPE_FLOAT = 'float'
    TYPE_DATE = 'date'
    TYPE_BOOLEAN = 'boolean'
    TYPE_IMAGE = 'image'
    TYPE_LIST = 'list'
    TYPE_SELECT = 'select'

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self._build_all_field_defs()
        self._shop_type = self._load_shop_type()
        self._load_enabled_for_shop()

    # ── Field Definitions (ALL fields across all shop types) ────
    def _build_all_field_defs(self):
        S, T, I, F, D, B, G, L = (self.TYPE_STRING, self.TYPE_TEXT,
            self.TYPE_INTEGER, self.TYPE_FLOAT, self.TYPE_DATE,
            self.TYPE_BOOLEAN, self.TYPE_IMAGE, self.TYPE_LIST)

        def f(key, en, ur, cat, enabled, typ, db, shops=None):
            return {'key':key,'label_en':en,'label_ur':ur,'category':cat,
                    'default_enabled':enabled,'type':typ,'db_field':db or key,
                    'searchable':True,'custom':False,
                    'shop_types': shops or []}

        self._field_defs = {}
        defs = self._field_defs

        # ── Core Fields ──
        all_shops = list(SHOP_TYPES.keys())
        defs['product_name'] = f('product_name','Product Name','پروڈکٹ کا نام','Core Fields',True,S,'name',all_shops)
        defs['product_code'] = f('product_code','Product Code','پروڈکٹ کوڈ','Core Fields',True,S,'code',all_shops)
        defs['barcode'] = f('barcode','Barcode','بارکوڈ','Core Fields',True,S,'barcode',all_shops)
        defs['sku'] = f('sku','SKU','ایس کے یو','Core Fields',False,S,'sku',['general','mobile','clothing','shoe'])
        defs['serial_number'] = f('serial_number','Serial Number','سیریل نمبر','Core Fields',True,S,'serial',all_shops)
        defs['category'] = f('category','Category','کیٹگری','Core Fields',True,S,'category',all_shops)
        defs['brand'] = f('brand','Brand','برانڈ','Core Fields',False,S,'brand',
            ['mobile','shoe','grocery','clothing','hardware','cosmetics','stationery','sports','paint','electrical','pet','auto','toy','art','liquor','furniture'])
        defs['model'] = f('model','Model','ماڈل','Core Fields',False,S,'model',['mobile','shoe'])
        defs['sub_category'] = f('sub_category','Sub Category','ذیلی کیٹگری','Core Fields',False,S,'sub_category',['clothing'])
        defs['description'] = f('description','Description','وضاحت','Core Fields',True,T,'description',all_shops)
        defs['notes'] = f('notes','Notes','نوٹس','Core Fields',False,T,'notes',all_shops)
        defs['tags'] = f('tags','Tags','ٹیگز','Core Fields',False,L,'tags',all_shops)
        defs['keywords'] = f('keywords','Keywords','کی ورڈز','Core Fields',False,L,'keywords',[])
        defs['qr_code'] = f('qr_code','QR Code','کیو آر کوڈ','Core Fields',False,S,'qr_code',[])

        # ── Inventory Fields ──
        defs['stock_quantity'] = f('stock_quantity','Stock Quantity','اسٹاک کی مقدار','Inventory Fields',True,I,'stock_quantity',all_shops)
        defs['available_stock'] = f('available_stock','Available Stock','دستیاب اسٹاک','Inventory Fields',False,I,'available_stock',[])
        defs['reserved_stock'] = f('reserved_stock','Reserved Stock','محفوظ اسٹاک','Inventory Fields',False,I,'reserved_stock',[])
        defs['damaged_stock'] = f('damaged_stock','Damaged Stock','خراب اسٹاک','Inventory Fields',False,I,'damaged_stock',[])
        defs['returned_stock'] = f('returned_stock','Returned Stock','واپس شدہ اسٹاک','Inventory Fields',False,I,'returned_stock',[])
        defs['reorder_level'] = f('reorder_level','Reorder Level','دوبارہ آرڈر کی سطح','Inventory Fields',False,I,'reorder_level',['grocery'])
        defs['low_stock_alert'] = f('low_stock_alert','Low Stock Alert','کم اسٹاک الرٹ','Inventory Fields',True,I,'low_stock',all_shops)
        defs['minimum_stock'] = f('minimum_stock','Minimum Stock','کم از کم اسٹاک','Inventory Fields',False,I,'minimum_stock',[])
        defs['maximum_stock'] = f('maximum_stock','Maximum Stock','زیادہ سے زیادہ اسٹاک','Inventory Fields',False,I,'maximum_stock',[])
        defs['unit'] = f('unit','Unit','یونٹ','Inventory Fields',False,S,'unit',['general','grocery','pharmacy','hardware','pet','bakery'])
        defs['unit_type'] = f('unit_type','Unit Type','یونٹ کی قسم','Inventory Fields',False,S,'unit_type',[])
        defs['inventory_grid'] = f('inventory_grid','Inventory Grid','انوینٹری گرڈ','Inventory Fields',False,S,'inventory_grid',['shoe'])
        defs['inventory_matrix'] = f('inventory_matrix','Inventory Matrix','انوینٹری میٹرکس','Inventory Fields',False,S,'inventory_matrix',['clothing'])

        # ── Pricing Fields ──
        defs['purchase_price'] = f('purchase_price','Purchase Price','خرید قیمت','Pricing Fields',True,F,'purchase_price',all_shops)
        defs['retail_price'] = f('retail_price','Retail Price','پرچون قیمت','Pricing Fields',True,F,'retail_price',all_shops)
        defs['wholesale_price'] = f('wholesale_price','Wholesale Price','ہول سیل قیمت','Pricing Fields',True,F,'wholesale_price',all_shops)
        defs['tax_percentage'] = f('tax_percentage','Tax %','ٹیکس فیصد','Pricing Fields',False,F,'tax_percentage',['grocery','pharmacy','liquor'])
        defs['tax_amount'] = f('tax_amount','Tax Amount','ٹیکس رقم','Pricing Fields',False,F,'tax_amount',[])
        defs['cost_price'] = f('cost_price','Cost Price','لاگت قیمت','Pricing Fields',False,F,'cost_price',['book'])
        defs['profit'] = f('profit','Profit','نفع','Pricing Fields',False,F,'profit',[])
        defs['profit_percentage'] = f('profit_percentage','Profit %','نفع فیصد','Pricing Fields',False,F,'profit_percentage',[])
        defs['wholesale_profit'] = f('wholesale_profit','Wholesale Profit','ہول سیل نفع','Pricing Fields',False,F,'wholesale_profit',[])
        defs['wholesale_profit_percentage'] = f('wholesale_profit_percentage','Wholesale Profit %','ہول سیل نفع فیصد','Pricing Fields',False,F,'wholesale_profit_percentage',[])
        defs['discount'] = f('discount','Discount','ڈسکاؤنٹ','Pricing Fields',False,F,'discount',[])
        defs['discount_percentage'] = f('discount_percentage','Discount %','ڈسکاؤنٹ فیصد','Pricing Fields',False,F,'discount_percentage',['grocery'])
        defs['discount_amount'] = f('discount_amount','Discount Amount','ڈسکاؤنٹ رقم','Pricing Fields',False,F,'discount_amount',['grocery'])
        defs['final_sale_price'] = f('final_sale_price','Final Sale Price','حتمی فروخت قیمت','Pricing Fields',False,F,'final_sale_price',[])
        defs['price'] = f('price','Price','قیمت','Pricing Fields',False,F,'sale_price',['book'])
        defs['price_per_unit'] = f('price_per_unit','Price Per Unit','فی یونٹ قیمت','Pricing Fields',False,F,'price_per_unit',['grocery'])
        defs['mrp'] = f('mrp','MRP','ایم آر پی','Pricing Fields',False,F,'mrp',['pharmacy'])
        defs['trade_price'] = f('trade_price','Trade Price','ٹریڈ قیمت','Pricing Fields',False,F,'trade_price',['pharmacy'])
        defs['gst_percentage'] = f('gst_percentage','GST %','جی ایس ٹی فیصد','Pricing Fields',False,F,'gst_percentage',['pharmacy'])
        defs['appraisal_value'] = f('appraisal_value','Appraisal Value','تشخیصی قیمت','Pricing Fields',False,F,'appraisal_value',['jewelry'])
        defs['delivery_charge'] = f('delivery_charge','Delivery Charge','ڈیلیوری چارج','Pricing Fields',False,F,'delivery_charge',['furniture'])

        # ── Supplier Fields ──
        defs['supplier_name'] = f('supplier_name','Supplier Name','سپلائر کا نام','Supplier Fields',True,S,'supplier',all_shops)
        defs['supplier_phone'] = f('supplier_phone','Supplier Phone','سپلائر فون','Supplier Fields',True,S,'supplier_phone',all_shops)
        defs['supplier_email'] = f('supplier_email','Supplier Email','سپلائر ای میل','Supplier Fields',False,S,'supplier_email',all_shops)
        defs['supplier_address'] = f('supplier_address','Supplier Address','سپلائر پتہ','Supplier Fields',False,T,'supplier_address',all_shops)
        defs['supplier_company'] = f('supplier_company','Supplier Company','سپلائر کمپنی','Supplier Fields',False,S,'supplier_company',all_shops)
        defs['supplier_batch'] = f('supplier_batch','Supplier Batch','سپلائر بیچ','Supplier Fields',False,S,'supplier_batch',['grocery','restaurant'])

        # ── Warranty Fields ──
        defs['warranty_period'] = f('warranty_period','Warranty Period','وارنٹی مدت','Warranty Fields',True,I,'warranty',['mobile','hardware','auto','furniture'])
        defs['warranty_type'] = f('warranty_type','Warranty Type','وارنٹی کی قسم','Warranty Fields',False,S,'warranty_type',['mobile'])
        defs['warranty_notes'] = f('warranty_notes','Warranty Notes','وارنٹی نوٹس','Warranty Fields',False,T,'warranty_notes',['mobile'])
        defs['manufacturer_warranty'] = f('manufacturer_warranty','Manufacturer Warranty','مینوفیکچرر وارنٹی','Warranty Fields',False,S,'manufacturer_warranty',['mobile','electrical'])

        # ── Location Fields ──
        defs['location'] = f('location','Location','مقام','Location Fields',True,S,'location',['general','mobile','book','pharmacy','jewelry'])
        defs['warehouse'] = f('warehouse','Warehouse','گودام','Location Fields',False,S,'warehouse',[])
        defs['shelf'] = f('shelf','Shelf','شیلف','Location Fields',False,S,'shelf',[])
        defs['rack_number'] = f('rack_number','Rack Number','ریک نمبر','Location Fields',False,S,'rack_number',[])
        defs['bin_number'] = f('bin_number','Bin Number','بن نمبر','Location Fields',False,S,'bin_number',[])

        # ── Batch Fields ──
        defs['batch_number'] = f('batch_number','Batch Number','بیچ نمبر','Batch Fields',False,S,'batch_no',['mobile','pharmacy','paint','cosmetics','organic','liquor'])
        defs['lot_number'] = f('lot_number','Lot Number','لاٹ نمبر','Batch Fields',False,S,'lot_number',[])
        defs['manufacturing_date'] = f('manufacturing_date','Manufacturing Date','تیاری کی تاریخ','Batch Fields',False,D,'manufacturing_date',['mobile','pharmacy','paint'])
        defs['expiry_date'] = f('expiry_date','Expiry Date','ایکسپائری تاریخ','Batch Fields',True,D,'expiry_date',['mobile','pharmacy','grocery','cosmetics','paint','organic','liquor','pet'])
        defs['expiry_alert_days'] = f('expiry_alert_days','Expiry Alert Days','ایکسپائری الرٹ دن','Batch Fields',True,I,'expiry_alert_days',['mobile','pharmacy','grocery'])
        defs['manufacturer_date'] = f('manufacturer_date','Manufacturer Date','تیاری کی تاریخ','Batch Fields',False,D,'manufacturer_date',['pharmacy','paint'])

        # ── Manufacturer Fields ──
        defs['manufacturer'] = f('manufacturer','Manufacturer','مینوفیکچرر','Manufacturer Fields',False,S,'manufacturer',['mobile','pharmacy','shoe','cosmetics'])
        defs['country_of_origin'] = f('country_of_origin','Country Of Origin','ملک اصل','Manufacturer Fields',False,S,'country_of_origin',['mobile','cosmetics','organic','liquor'])

        # ── Media Fields ──
        defs['product_image'] = f('product_image','Product Image','پروڈکٹ تصویر','Media Fields',True,G,'image_path',['general','mobile','shoe','book','grocery','clothing','pharmacy','jewelry','hardware','cosmetics','gift','stationery','sports','paint','garden','bakery','pet','toy','art','furniture'])
        defs['gallery_images'] = f('gallery_images','Gallery Images','گیلری تصاویر','Media Fields',False,T,'gallery_images',[])
        defs['product_video'] = f('product_video','Product Video','پروڈکٹ ویڈیو','Media Fields',False,S,'product_video',[])

        # ── Mobile/Electronics Specific ──
        defs['storage_variant'] = f('storage_variant','Storage Variant','اسٹوریج ویرینٹ','Mobile Electronics',False,S,'storage_variant',['mobile'])
        defs['ram_variant'] = f('ram_variant','RAM Variant','ریم ویرینٹ','Mobile Electronics',False,S,'ram_variant',['mobile'])
        defs['mobile_color'] = f('mobile_color','Color','رنگ','Mobile Electronics',False,S,'mobile_color',['mobile'])
        defs['display_type'] = f('display_type','Display Type','ڈسپلے کی قسم','Mobile Electronics',False,S,'display_type',['mobile'])
        defs['screen_size'] = f('screen_size','Screen Size','اسکرین سائز','Mobile Electronics',False,S,'screen_size',['mobile'])
        defs['battery_capacity'] = f('battery_capacity','Battery Capacity','بیٹری کی گنجائش','Mobile Electronics',False,S,'battery_capacity',['mobile'])
        defs['network_variant'] = f('network_variant','Network Variant','نیٹ ورک ویرینٹ','Mobile Electronics',False,S,'network_variant',['mobile'])
        defs['imei_number1'] = f('imei_number1','IMEI Number 1','آئی ایم ای آئی نمبر 1','Mobile Electronics',False,S,'imei_number1',['mobile'])
        defs['imei_number2'] = f('imei_number2','IMEI Number 2','آئی ایم ای آئی نمبر 2','Mobile Electronics',False,S,'imei_number2',['mobile'])
        defs['os_version'] = f('os_version','OS Version','او ایس ورژن','Mobile Electronics',False,S,'os_version',['mobile'])
        defs['processor'] = f('processor','Processor','پروسیسر','Mobile Electronics',False,S,'processor',['mobile'])
        defs['camera_specs'] = f('camera_specs','Camera Specs','کیمرہ سپیکس','Mobile Electronics',False,T,'camera_specs',['mobile'])
        defs['touch_type'] = f('touch_type','Touch Type','ٹچ کی قسم','Mobile Electronics',False,S,'touch_type',[])
        defs['mobile_version'] = f('mobile_version','Version','ورژن','Mobile Electronics',False,S,'mobile_version',[])
        defs['imei_supported'] = f('imei_supported','IMEI Supported','آئی ایم ای آئی معاون','Mobile Electronics',False,B,'imei_supported',[])
        defs['original_copy_status'] = f('original_copy_status','Original / Copy','اوریجنل / کاپی','Mobile Electronics',False,S,'original_copy_status',['mobile'])
        defs['quality_grade'] = f('quality_grade','Quality Grade','کوالٹی گریڈ','Mobile Electronics',False,S,'quality_grade',['mobile'])
        defs['vendor_part_code'] = f('vendor_part_code','Vendor Part Code','وینڈر پارٹ کوڈ','Mobile Electronics',False,S,'vendor_part_code',['mobile','hardware'])
        defs['voltage'] = f('voltage','Voltage','وولٹیج','Mobile Electronics',False,S,'voltage',['mobile','electrical'])
        defs['power_rating'] = f('power_rating','Power Rating','پاور ریٹنگ','Mobile Electronics',False,S,'power_rating',['mobile','electrical'])
        defs['frequency'] = f('frequency','Frequency','فریکوئنسی','Mobile Electronics',False,S,'frequency',['mobile','electrical'])
        defs['energy_class'] = f('energy_class','Energy Class','انرجی کلاس','Mobile Electronics',False,S,'energy_class',['mobile','electrical'])
        defs['electronics_model_number'] = f('electronics_model_number','Electronics Model','الیکٹرانکس ماڈل','Mobile Electronics',False,S,'electronics_model_number',['mobile','electrical'])
        defs['electronics_serial_number'] = f('electronics_serial_number','Electronics Serial','الیکٹرانکس سیریل','Mobile Electronics',False,S,'electronics_serial_number',['mobile','electrical'])
        defs['part_number'] = f('part_number','Part Number','پارٹ نمبر','Mobile Electronics',False,S,'part_number',['mobile','hardware','auto','electrical'])
        defs['oem_number'] = f('oem_number','OEM Number','او ای ایم نمبر','Mobile Electronics',False,S,'oem_number',['mobile','auto'])
        defs['compatible_models'] = f('compatible_models','Compatible Models','مطابقت رکھنے والے ماڈلز','Mobile Electronics',False,L,'compatible_models',['mobile'])
        defs['alternative_models'] = f('alternative_models','Alternative Models','متبادل ماڈلز','Mobile Electronics',False,L,'alternative_models',['mobile'])
        defs['component_type'] = f('component_type','Component Type','کمپوننٹ کی قسم','Mobile Electronics',False,S,'component_type',['electrical'])
        defs['voltage_rating'] = f('voltage_rating','Voltage Rating','وولٹیج ریٹنگ','Mobile Electronics',False,S,'voltage_rating',['electrical'])
        defs['current_rating'] = f('current_rating','Current Rating','کرنٹ ریٹنگ','Mobile Electronics',False,S,'current_rating',['electrical'])
        defs['resistance'] = f('resistance','Resistance','ریزسٹنس','Mobile Electronics',False,S,'resistance',['electrical'])
        defs['capacitance'] = f('capacitance','Capacitance','کیپیسٹنس','Mobile Electronics',False,S,'capacitance',['electrical'])
        defs['tolerance'] = f('tolerance','Tolerance','ٹولرنس','Mobile Electronics',False,S,'tolerance',['electrical'])
        defs['pin_count'] = f('pin_count','Pin Count','پنوں کی تعداد','Mobile Electronics',False,I,'pin_count',['electrical'])
        defs['mounting_type'] = f('mounting_type','Mounting Type','ماؤنٹنگ کی قسم','Mobile Electronics',False,S,'mounting_type',['electrical'])
        defs['operating_temperature'] = f('operating_temperature','Operating Temp','آپریٹنگ درجہ حرارت','Mobile Electronics',False,S,'operating_temperature',['electrical'])
        defs['datasheet_url'] = f('datasheet_url','Datasheet URL','ڈیٹا شیٹ یو آر ایل','Mobile Electronics',False,S,'datasheet_url',['electrical'])
        defs['is_rohs_compliant'] = f('is_rohs_compliant','RoHS Compliant','آر او ایچ ایس تعمیل','Mobile Electronics',False,B,'is_rohs_compliant',['electrical'])

        # ── Shoe / Footwear ──
        defs['shoe_size'] = f('shoe_size','Shoe Size','جوتے کا سائز','Shoe/Footwear',False,S,'shoe_size',['shoe'])
        defs['shoe_width'] = f('shoe_width','Width','چوڑائی','Shoe/Footwear',False,S,'shoe_width',['shoe'])
        defs['shoe_color'] = f('shoe_color','Shoe Color','جوتوں کا رنگ','Shoe/Footwear',False,S,'shoe_color',['shoe'])
        defs['sole_material'] = f('sole_material','Sole Material','سول کا مواد','Shoe/Footwear',False,S,'sole_material',['shoe'])
        defs['heel_height'] = f('heel_height','Heel Height','ایڑی کی اونچائی','Shoe/Footwear',False,S,'heel_height',['shoe'])
        defs['shoe_type'] = f('shoe_type','Shoe Type','جوتے کی قسم','Shoe/Footwear',False,S,'shoe_type',['shoe'])
        defs['closure_type'] = f('closure_type','Closure Type','بندش کی قسم','Shoe/Footwear',False,S,'closure_type',['shoe'])
        defs['waterproof'] = f('waterproof','Waterproof','واٹر پروف','Shoe/Footwear',False,B,'waterproof',['shoe'])
        defs['shoe_brand'] = f('shoe_brand','Shoe Brand','جوتوں کا برانڈ','Shoe/Footwear',False,S,'shoe_brand',['shoe'])
        defs['shoe_model'] = f('shoe_model','Shoe Model','جوتوں کا ماڈل','Shoe/Footwear',False,S,'shoe_model',['shoe'])
        defs['shoe_manufacturer'] = f('shoe_manufacturer','Shoe Manufacturer','جوتوں کا مینوفیکچرر','Shoe/Footwear',False,S,'shoe_manufacturer',['shoe'])
        defs['footwear_category'] = f('footwear_category','Footwear Category','فٹ ویئر کیٹگری','Shoe/Footwear',False,S,'footwear_category',['shoe'])
        defs['insole_type'] = f('insole_type','Insole Type','انسول کی قسم','Shoe/Footwear',False,S,'insole_type',['shoe'])
        defs['outsole_type'] = f('outsole_type','Outsole Type','آؤٹ سول کی قسم','Shoe/Footwear',False,S,'outsole_type',['shoe'])

        # ── Book Shop ──
        defs['isbn'] = f('isbn','ISBN','آئی ایس بی این','Book Shop',False,S,'isbn',['book'])
        defs['book_title'] = f('book_title','Book Title','کتاب کا عنوان','Book Shop',False,S,'book_title',['book'])
        defs['author'] = f('author','Author','مصنف','Book Shop',False,S,'author',['book'])
        defs['publisher'] = f('publisher','Publisher','پبلشر','Book Shop',False,S,'publisher',['book'])
        defs['edition'] = f('edition','Edition','ایڈیشن','Book Shop',False,S,'edition',['book'])
        defs['publication_year'] = f('publication_year','Publication Year','اشاعت کا سال','Book Shop',False,I,'publication_year',['book'])
        defs['language'] = f('language','Language','زبان','Book Shop',False,S,'language',['book'])
        defs['genre'] = f('genre','Genre','صنف','Book Shop',False,S,'genre',['book'])
        defs['book_format'] = f('book_format','Format','فارمیٹ','Book Shop',False,S,'book_format',['book'])
        defs['number_of_pages'] = f('number_of_pages','Pages','صفحات','Book Shop',False,I,'number_of_pages',['book'])
        defs['condition'] = f('condition','Condition','حالت','Book Shop',False,S,'condition',['book'])
        defs['is_donated'] = f('is_donated','Donated','عطیہ شدہ','Book Shop',False,B,'is_donated',['book'])
        defs['donation_date'] = f('donation_date','Donation Date','عطیہ کی تاریخ','Book Shop',False,D,'donation_date',['book'])
        defs['donation_source'] = f('donation_source','Donation Source','عطیہ کا ذریعہ','Book Shop',False,S,'donation_source',['book'])
        defs['is_first_edition'] = f('is_first_edition','First Edition','پہلا ایڈیشن','Book Shop',False,B,'is_first_edition',['book'])
        defs['is_signed'] = f('is_signed','Signed','دستخط شدہ','Book Shop',False,B,'is_signed',['book'])
        defs['is_bestseller'] = f('is_bestseller','Bestseller','بیسٹ سیلر','Book Shop',False,B,'is_bestseller',['book'])
        defs['book_barcode'] = f('book_barcode','Book Barcode','کتاب بارکوڈ','Book Shop',False,S,'book_barcode',['book'])
        defs['book_series'] = f('book_series','Series','سیریز','Book Shop',False,S,'book_series',['book'])
        defs['volume_number'] = f('volume_number','Volume No.','جلد نمبر','Book Shop',False,I,'volume_number',['book'])

        # ── Grocery ──
        defs['weight'] = f('weight','Weight','وزن','Grocery',False,F,'weight',['grocery','hardware','bakery','pet','cosmetics','sports','furniture','jewelry'])
        defs['weight_unit'] = f('weight_unit','Weight Unit','وزن یونٹ','Grocery',False,S,'weight_unit',['grocery','hardware','bakery','pet'])
        defs['volume'] = f('volume','Volume','حجم','Grocery',False,F,'volume',['grocery','cosmetics'])
        defs['volume_unit'] = f('volume_unit','Volume Unit','حجم یونٹ','Grocery',False,S,'volume_unit',['grocery'])
        defs['package_quantity'] = f('package_quantity','Pack Qty','پیکیج مقدار','Grocery',False,I,'package_quantity',['grocery'])
        defs['package_type'] = f('package_type','Pack Type','پیکیج کی قسم','Grocery',False,S,'package_type',['grocery','gift'])
        defs['dietary_info'] = f('dietary_info','Dietary Info','غذائی معلومات','Grocery',False,T,'dietary_info',['grocery'])
        defs['is_perishable'] = f('is_perishable','Perishable','خراب ہونے والی','Grocery',False,B,'is_perishable',['grocery'])
        defs['nutritional_info'] = f('nutritional_info','Nutrition','غذائیت','Grocery',False,T,'nutritional_info',['grocery','organic'])
        defs['ingredients'] = f('ingredients','Ingredients','اجزاء','Grocery',False,T,'ingredients',['grocery','restaurant','bakery','pet','organic','cosmetics'])
        defs['allergens'] = f('allergens','Allergens','الرجی','Grocery',False,T,'allergens',['grocery'])
        defs['is_taxable'] = f('is_taxable','Taxable','ٹیکس قابل','Grocery',False,B,'is_taxable',['grocery'])
        defs['offer_text'] = f('offer_text','Offer Text','آفر کا متن','Grocery',False,S,'offer_text',['grocery'])

        # ── Restaurant / Food ──
        defs['recipe_code'] = f('recipe_code','Recipe Code','ریسیپی کوڈ','Restaurant/Food',False,S,'recipe_code',['restaurant','grocery','bakery'])
        defs['serving_size'] = f('serving_size','Serving Size','سرونگ سائز','Restaurant/Food',False,S,'serving_size',['restaurant','grocery','bakery'])
        defs['calories'] = f('calories','Calories','کیلوریز','Restaurant/Food',False,I,'calories',['restaurant','grocery','bakery'])
        defs['preparation_time'] = f('preparation_time','Prep Time','تیاری کا وقت','Restaurant/Food',False,S,'preparation_time',['restaurant','grocery','bakery'])
        defs['cooking_time'] = f('cooking_time','Cook Time','پکانے کا وقت','Restaurant/Food',False,S,'cooking_time',['restaurant','grocery','bakery'])
        defs['food_category'] = f('food_category','Food Category','فوڈ کیٹگری','Restaurant/Food',False,S,'food_category',['restaurant','grocery'])
        defs['food_type'] = f('food_type','Food Type','فوڈ کی قسم','Restaurant/Food',False,S,'food_type',['restaurant'])
        defs['expiry_time'] = f('expiry_time','Expiry Time','ایکسپائری ٹائم','Restaurant/Food',False,S,'expiry_time',['restaurant'])
        defs['storage_temperature'] = f('storage_temperature','Storage Temp','ذخیرہ درجہ حرارت','Restaurant/Food',False,S,'storage_temperature',['restaurant','grocery','bakery'])
        defs['kitchen_section'] = f('kitchen_section','Kitchen Section','کچن سیکشن','Restaurant/Food',False,S,'kitchen_section',['restaurant','grocery'])
        defs['allergen_info'] = f('allergen_info','Allergen Info','الرجی معلومات','Restaurant/Food',False,T,'allergen_info',['restaurant'])
        defs['spice_level'] = f('spice_level','Spice Level','مسالے کی سطح','Restaurant/Food',False,S,'spice_level',['restaurant'])

        # ── Clothing ──
        defs['clothing_size'] = f('clothing_size','Size','سائز','Clothing',False,S,'clothing_size',['clothing'])
        defs['clothing_color'] = f('clothing_color','Color','رنگ','Clothing',False,S,'clothing_color',['clothing'])
        defs['clothing_brand'] = f('clothing_brand','Brand','برانڈ','Clothing',False,S,'clothing_brand',['clothing'])
        defs['fabric'] = f('fabric','Fabric','فیبرک','Clothing',False,S,'fabric',['clothing'])
        defs['gender'] = f('gender','Gender','صنف','Clothing',False,S,'gender',['clothing','shoe','sports','toy'])
        defs['season'] = f('season','Season','سیزن','Clothing',False,S,'season',['clothing','shoe','sports'])
        defs['style'] = f('style','Style','اسٹائل','Clothing',False,S,'style',['clothing','shoe','furniture'])
        defs['pattern'] = f('pattern','Pattern','پیٹرن','Clothing',False,S,'pattern',['clothing'])
        defs['collection'] = f('collection','Collection','کلیکشن','Clothing',False,S,'collection',['clothing','jewelry'])
        defs['clothing_category'] = f('clothing_category','Category','کیٹگری','Clothing',False,S,'clothing_category',['clothing'])
        defs['age_group'] = f('age_group','Age Group','عمر گروپ','Clothing',False,S,'age_group',['clothing','sports','toy'])
        defs['care_instructions'] = f('care_instructions','Care Instructions','دیکھ بھال','Clothing',False,T,'care_instructions',['clothing','furniture','garden'])
        defs['size_chart'] = f('size_chart','Size Chart','سائز چارٹ','Clothing',False,T,'size_chart',['clothing'])
        defs['fit_type'] = f('fit_type','Fit Type','فٹ ٹائپ','Clothing',False,S,'fit_type',['clothing'])

        # ── Pharmacy ──
        defs['medicine_name'] = f('medicine_name','Medicine Name','دوا کا نام','Pharmacy',False,S,'medicine_name',['pharmacy'])
        defs['generic_name'] = f('generic_name','Generic Name','جنرک نام','Pharmacy',False,S,'generic_name',['pharmacy'])
        defs['strength'] = f('strength','Strength','طاقت','Pharmacy',False,S,'strength',['pharmacy'])
        defs['dosage_form'] = f('dosage_form','Dosage Form','خوراک کی شکل','Pharmacy',False,S,'dosage_form',['pharmacy'])
        defs['prescription_required'] = f('prescription_required','Prescription Req.','نسخہ درکار','Pharmacy',False,B,'prescription_required',['pharmacy'])
        defs['hsn_code'] = f('hsn_code','HSN Code','ایچ ایس این کوڈ','Pharmacy',False,S,'hsn_code',['pharmacy'])
        defs['storage_condition'] = f('storage_condition','Storage Condition','ذخیرہ کرنے کی شرط','Pharmacy',False,S,'storage_condition',['pharmacy'])
        defs['schedule_type'] = f('schedule_type','Schedule Type','شیڈول کی قسم','Pharmacy',False,S,'schedule_type',['pharmacy'])
        defs['doctor_name'] = f('doctor_name','Doctor Name','ڈاکٹر کا نام','Pharmacy',False,S,'doctor_name',['pharmacy'])
        defs['patient_name'] = f('patient_name','Patient Name','مریض کا نام','Pharmacy',False,S,'patient_name',['pharmacy'])
        defs['prescription_id'] = f('prescription_id','Prescription ID','نسخہ آئی ڈی','Pharmacy',False,S,'prescription_id',['pharmacy'])
        defs['usage_instructions'] = f('usage_instructions','Usage Instructions','استعمال ہدایات','Pharmacy',False,T,'usage_instructions',['pharmacy','cosmetics'])
        defs['side_effects'] = f('side_effects','Side Effects','مضر اثرات','Pharmacy',False,T,'side_effects',['pharmacy'])
        defs['contraindications'] = f('contraindications','Contraindications','متضاد حالات','Pharmacy',False,T,'contraindications',['pharmacy'])

        # ── Jewelry ──
        defs['jewelry_type'] = f('jewelry_type','Jewelry Type','زیورات کی قسم','Jewelry',False,S,'jewelry_type',['jewelry'])
        defs['material'] = f('material','Material','مواد','Jewelry',False,S,'material',['jewelry','shoe','hardware','gift','sports','toy','art','pet','auto','furniture','cosmetics'])
        defs['purity'] = f('purity','Purity','خالصیت','Jewelry',False,S,'purity',['jewelry'])
        defs['gemstone_type'] = f('gemstone_type','Gemstone Type','جواہرات کی قسم','Jewelry',False,S,'gemstone_type',['jewelry'])
        defs['gemstone_weight'] = f('gemstone_weight','Gemstone Weight','جواہرات کا وزن','Jewelry',False,F,'gemstone_weight',['jewelry'])
        defs['gemstone_clarity'] = f('gemstone_clarity','Gemstone Clarity','جواہرات کی صفائی','Jewelry',False,S,'gemstone_clarity',['jewelry'])
        defs['gemstone_color'] = f('gemstone_color','Gemstone Color','جواہرات کا رنگ','Jewelry',False,S,'gemstone_color',['jewelry'])
        defs['jewelry_serial'] = f('jewelry_serial','Jewelry Serial','سیریل نمبر','Jewelry',False,S,'jewelry_serial',['jewelry'])
        defs['jewelry_barcode'] = f('jewelry_barcode','Jewelry Barcode','بارکوڈ','Jewelry',False,S,'jewelry_barcode',['jewelry'])
        defs['certificate_number'] = f('certificate_number','Certificate No.','سرٹیفکیٹ نمبر','Jewelry',False,S,'certificate_number',['jewelry'])
        defs['certificate_issuer'] = f('certificate_issuer','Certificate Issuer','سرٹیفکیٹ جاری کنندہ','Jewelry',False,S,'certificate_issuer',['jewelry'])
        defs['is_old_gold'] = f('is_old_gold','Old Gold','پرانا سونا','Jewelry',False,B,'is_old_gold',['jewelry'])
        defs['exchange_policy'] = f('exchange_policy','Exchange Policy','تبادلے کی پالیسی','Jewelry',False,T,'exchange_policy',['jewelry'])
        defs['making_charges'] = f('making_charges','Making Charges','بنانے کے چارجز','Jewelry',False,F,'making_charges',['jewelry'])
        defs['wastage_percentage'] = f('wastage_percentage','Wastage %','ویسٹیج فیصد','Jewelry',False,F,'wastage_percentage',['jewelry'])
        defs['purity_certificate'] = f('purity_certificate','Purity Certificate','خالصیت سرٹیفکیٹ','Jewelry',False,S,'purity_certificate',['jewelry'])
        defs['design_name'] = f('design_name','Design Name','ڈیزائن کا نام','Jewelry',False,S,'design_name',['jewelry'])

        # ── Hardware ──
        defs['hardware_category'] = f('hardware_category','Hardware Category','ہارڈویئر کیٹگری','Hardware',False,S,'hardware_category',['hardware'])
        defs['size'] = f('size','Size','سائز','Hardware',False,S,'size',['hardware','stationery','sports','paint','gift','art','pet','auto'])
        defs['length'] = f('length','Length','لمبائی','Hardware',False,F,'length',['hardware'])
        defs['width'] = f('width','Width','چوڑائی','Hardware',False,F,'width',['hardware'])
        defs['height'] = f('height','Height','اونچائی','Hardware',False,F,'height',['hardware'])
        defs['diameter'] = f('diameter','Diameter','قطر','Hardware',False,F,'diameter',['hardware'])
        defs['thickness'] = f('thickness','Thickness','موٹائی','Hardware',False,F,'thickness',['hardware'])
        defs['unit_of_measure'] = f('unit_of_measure','Unit of Measure','پیمائش کی اکائی','Hardware',False,S,'unit_of_measure',['hardware'])
        defs['weight_per_unit'] = f('weight_per_unit','Weight/Unit','فی یونٹ وزن','Hardware',False,F,'weight_per_unit',['hardware'])
        defs['hazardous'] = f('hazardous','Hazardous','خطرناک','Hardware',False,B,'hazardous',['hardware'])
        defs['safety_instructions'] = f('safety_instructions','Safety Instructions','حفاظتی ہدایات','Hardware',False,T,'safety_instructions',['hardware'])

        # ── Cosmetics ──
        defs['product_line'] = f('product_line','Product Line','پروڈکٹ لائن','Cosmetics',False,S,'product_line',['cosmetics'])
        defs['shade_color'] = f('shade_color','Shade/Color','شیڈ / رنگ','Cosmetics',False,S,'shade_color',['cosmetics'])
        defs['finish'] = f('finish','Finish','فنش','Cosmetics',False,S,'finish',['cosmetics','paint'])
        defs['skin_type'] = f('skin_type','Skin Type','جلد کی قسم','Cosmetics',False,S,'skin_type',['cosmetics'])
        defs['is_organic'] = f('is_organic','Organic','آرگینک','Cosmetics',False,B,'is_organic',['cosmetics','organic','bakery','pet'])
        defs['is_vegan'] = f('is_vegan','Vegan','ویگن','Cosmetics',False,B,'is_vegan',['cosmetics','organic','bakery','liquor'])
        defs['is_cruelty_free'] = f('is_cruelty_free','Cruelty Free','کرویلٹی فری','Cosmetics',False,B,'is_cruelty_free',['cosmetics'])
        defs['is_halal'] = f('is_halal','Halal','حلال','Cosmetics',False,B,'is_halal',['cosmetics','organic','bakery'])
        defs['spf'] = f('spf','SPF','ایس پی ایف','Cosmetics',False,S,'spf',['cosmetics'])
        defs['benefits'] = f('benefits','Benefits','فوائد','Cosmetics',False,T,'benefits',['cosmetics'])
        defs['caution'] = f('caution','Caution','احتیاط','Cosmetics',False,T,'caution',['cosmetics'])

        # ── Gift ──
        defs['occasion'] = f('occasion','Occasion','موقع','Gift/Novelty',False,S,'occasion',['gift','bakery','wrapping'])
        defs['recipient_type'] = f('recipient_type','Recipient Type','وصول کنندہ','Gift/Novelty',False,S,'recipient_type',['gift'])
        defs['gift_category'] = f('gift_category','Gift Category','گفٹ کیٹگری','Gift/Novelty',False,S,'gift_category',['gift'])
        defs['theme'] = f('theme','Theme','تھیم','Gift/Novelty',False,S,'theme',['gift'])
        defs['is_personalizable'] = f('is_personalizable','Personalizable','ذاتی نوعیت','Gift/Novelty',False,B,'is_personalizable',['gift'])
        defs['is_handmade'] = f('is_handmade','Handmade','ہاتھ سے بنا','Gift/Novelty',False,B,'is_handmade',['gift'])
        defs['packaging_type'] = f('packaging_type','Packaging Type','پیکنگ کی قسم','Gift/Novelty',False,S,'packaging_type',['gift','wrapping'])
        defs['is_eco_friendly'] = f('is_eco_friendly','Eco Friendly','ماحول دوست','Gift/Novelty',False,B,'is_eco_friendly',['gift','paint','wrapping'])

        # ── Stationery ──
        defs['stationery_type'] = f('stationery_type','Stationery Type','اسٹیشنری کی قسم','Stationery',False,S,'stationery_type',['stationery'])
        defs['page_count'] = f('page_count','Page Count','صفحات','Stationery',False,I,'page_count',['stationery'])
        defs['binding_type'] = f('binding_type','Binding Type','بائنڈنگ','Stationery',False,S,'binding_type',['stationery'])
        defs['ink_color'] = f('ink_color','Ink Color','سیاہی کا رنگ','Stationery',False,S,'ink_color',['stationery'])
        defs['tip_size'] = f('tip_size','Tip Size','ٹپ سائز','Stationery',False,S,'tip_size',['stationery'])
        defs['is_refillable'] = f('is_refillable','Refillable','ریفلیبل','Stationery',False,B,'is_refillable',['stationery'])
        defs['sheet_size'] = f('sheet_size','Sheet Size','شیٹ سائز','Stationery',False,S,'sheet_size',['stationery'])
        defs['gsm'] = f('gsm','GSM','جی ایس ایم','Stationery',False,I,'gsm',['stationery'])
        defs['ruling_type'] = f('ruling_type','Ruling Type','لائنوں کی قسم','Stationery',False,S,'ruling_type',['stationery'])
        defs['features'] = f('features','Features','خصوصیات','Stationery',False,T,'features',['stationery'])

        # ── Sports ──
        defs['sports_category'] = f('sports_category','Sports Category','کھیلوں کی کیٹگری','Sports',False,S,'sports_category',['sports'])
        defs['sport_type'] = f('sport_type','Sport Type','کھیل کی قسم','Sports',False,S,'sport_type',['sports'])
        defs['skill_level'] = f('skill_level','Skill Level','مہارت کی سطح','Sports',False,S,'skill_level',['sports','art'])
        defs['team_name'] = f('team_name','Team Name','ٹیم کا نام','Sports',False,S,'team_name',['sports'])
        defs['player_name'] = f('player_name','Player Name','کھلاڑی کا نام','Sports',False,S,'player_name',['sports'])

        # ── Paint ──
        defs['paint_type'] = f('paint_type','Paint Type','پینٹ کی قسم','Paint/Decor',False,S,'paint_type',['paint'])
        defs['base_type'] = f('base_type','Base Type','بیس کی قسم','Paint/Decor',False,S,'base_type',['paint'])
        defs['coverage_area'] = f('coverage_area','Coverage Area','کوریج ایریا','Paint/Decor',False,S,'coverage_area',['paint'])
        defs['drying_time'] = f('drying_time','Drying Time','خشک ہونے کا وقت','Paint/Decor',False,S,'drying_time',['paint'])
        defs['is_low_voc'] = f('is_low_voc','Low VOC','لو وی او سی','Paint/Decor',False,B,'is_low_voc',['paint'])
        defs['surface_type'] = f('surface_type','Surface Type','سطح کی قسم','Paint/Decor',False,S,'surface_type',['paint'])
        defs['application_method'] = f('application_method','Application Method','استعمال کا طریقہ','Paint/Decor',False,S,'application_method',['paint'])

        # ── Garden ──
        defs['plant_type'] = f('plant_type','Plant Type','پلانٹ کی قسم','Garden',False,S,'plant_type',['garden'])
        defs['scientific_name'] = f('scientific_name','Scientific Name','سائنسی نام','Garden',False,S,'scientific_name',['garden'])
        defs['sunlight_requirement'] = f('sunlight_requirement','Sunlight Req.','سورج کی روشنی','Garden',False,S,'sunlight_requirement',['garden'])
        defs['water_requirement'] = f('water_requirement','Water Req.','پانی کی ضرورت','Garden',False,S,'water_requirement',['garden'])
        defs['soil_type'] = f('soil_type','Soil Type','مٹی کی قسم','Garden',False,S,'soil_type',['garden'])
        defs['fertilizer_requirement'] = f('fertilizer_requirement','Fertilizer Req.','کھاد کی ضرورت','Garden',False,S,'fertilizer_requirement',['garden'])
        defs['growth_rate'] = f('growth_rate','Growth Rate','نشوونما','Garden',False,S,'growth_rate',['garden'])
        defs['max_height'] = f('max_height','Max Height','زیادہ سے زیادہ اونچائی','Garden',False,S,'max_height',['garden'])
        defs['is_annual'] = f('is_annual','Annual','سالانہ','Garden',False,B,'is_annual',['garden'])
        defs['is_perennial'] = f('is_perennial','Perennial','بارہماسی','Garden',False,B,'is_perennial',['garden'])
        defs['is_indoor'] = f('is_indoor','Indoor','انڈور','Garden',False,B,'is_indoor',['garden'])
        defs['is_outdoor'] = f('is_outdoor','Outdoor','آؤٹ ڈور','Garden',False,B,'is_outdoor',['garden'])
        defs['pot_size'] = f('pot_size','Pot Size','گملے کا سائز','Garden',False,S,'pot_size',['garden'])
        defs['seeds_packet'] = f('seeds_packet','Seeds Packet','بیجوں کا پیکٹ','Garden',False,S,'seeds_packet',['garden'])
        defs['germination_days'] = f('germination_days','Germination Days','اگنے کے دن','Garden',False,I,'germination_days',['garden'])

        # ── Bakery ──
        defs['product_type'] = f('product_type','Product Type','پروڈکٹ کی قسم','Bakery',False,S,'product_type',['bakery'])
        defs['shelf_life'] = f('shelf_life','Shelf Life','شیلف لائف','Bakery',False,S,'shelf_life',['bakery'])
        defs['is_eggless'] = f('is_eggless','Eggless','انڈے کے بغیر','Bakery',False,B,'is_eggless',['bakery'])
        defs['is_gluten_free'] = f('is_gluten_free','Gluten Free','گلوٹین فری','Bakery',False,B,'is_gluten_free',['bakery','organic'])
        defs['decoration_type'] = f('decoration_type','Decoration Type','سجاوٹ کی قسم','Bakery',False,S,'decoration_type',['bakery'])
        defs['custom_message'] = f('custom_message','Custom Message','اپنی مرضی کا پیغام','Bakery',False,S,'custom_message',['bakery'])

        # ── Pet ──
        defs['pet_type'] = f('pet_type','Pet Type','پالتو جانور کی قسم','Pet Supply',False,S,'pet_type',['pet'])
        defs['animal_species'] = f('animal_species','Animal Species','جانوروں کی نسل','Pet Supply',False,S,'animal_species',['pet'])
        defs['flavor'] = f('flavor','Flavor','ذائقہ','Pet Supply',False,S,'flavor',['pet'])
        defs['is_grain_free'] = f('is_grain_free','Grain Free','اناج سے پاک','Pet Supply',False,B,'is_grain_free',['pet'])
        defs['life_stage'] = f('life_stage','Life Stage','زندگی کا مرحلہ','Pet Supply',False,S,'life_stage',['pet'])
        defs['health_benefit'] = f('health_benefit','Health Benefit','صحت کے فوائد','Pet Supply',False,T,'health_benefit',['pet'])
        defs['is_chewable'] = f('is_chewable','Chewable','چبانے کے قابل','Pet Supply',False,B,'is_chewable',['pet'])
        defs['is_collapsible'] = f('is_collapsible','Collapsible','ٹوٹنے والا','Pet Supply',False,B,'is_collapsible',['pet'])
        defs['safety_certification'] = f('safety_certification','Safety Cert.','حفاظتی سرٹیفیکیشن','Pet Supply',False,S,'safety_certification',['pet','toy'])

        # ── Auto ──
        defs['vehicle_make'] = f('vehicle_make','Vehicle Make','گاڑی بنانے والا','Auto Parts',False,S,'vehicle_make',['auto'])
        defs['vehicle_model'] = f('vehicle_model','Vehicle Model','گاڑی کا ماڈل','Auto Parts',False,S,'vehicle_model',['auto'])
        defs['vehicle_year'] = f('vehicle_year','Vehicle Year','گاڑی کا سال','Auto Parts',False,I,'vehicle_year',['auto'])
        defs['part_type'] = f('part_type','Part Type','پرزے کی قسم','Auto Parts',False,S,'part_type',['auto'])
        defs['dimensions'] = f('dimensions','Dimensions','پیمائش','Auto Parts',False,S,'dimensions',['auto','furniture','toy'])
        defs['fitment_notes'] = f('fitment_notes','Fitment Notes','فٹمنٹ نوٹس','Auto Parts',False,T,'fitment_notes',['auto'])

        # ── Organic ──
        defs['is_non_gmo'] = f('is_non_gmo','Non GMO','نان جی ایم او','Organic/Health',False,B,'is_non_gmo',['organic'])
        defs['is_kosher'] = f('is_kosher','Kosher','کوشر','Organic/Health',False,B,'is_kosher',['organic'])
        defs['certification'] = f('certification','Certification','سرٹیفیکیشن','Organic/Health',False,S,'certification',['organic'])
        defs['health_claim'] = f('health_claim','Health Claim','صحت کا دعوی','Organic/Health',False,T,'health_claim',['organic'])

        # ── Toy ──
        defs['toy_type'] = f('toy_type','Toy Type','کھلونے کی قسم','Toy Shop',False,S,'toy_type',['toy'])
        defs['is_battery_operated'] = f('is_battery_operated','Battery Operated','بیٹری سے چلنے والا','Toy Shop',False,B,'is_battery_operated',['toy'])
        defs['battery_type'] = f('battery_type','Battery Type','بیٹری کی قسم','Toy Shop',False,S,'battery_type',['toy'])
        defs['is_educational'] = f('is_educational','Educational','تعلیمی','Toy Shop',False,B,'is_educational',['toy'])
        defs['skill_development'] = f('skill_development','Skill Development','مہارت کی نشوونما','Toy Shop',False,T,'skill_development',['toy'])
        defs['assembly_required'] = f('assembly_required','Assembly Req.','اسمبلی درکار','Toy Shop',False,B,'assembly_required',['toy','furniture'])
        defs['manual_included'] = f('manual_included','Manual Included','ہدایت نامہ','Toy Shop',False,B,'manual_included',['toy'])

        # ── Art ──
        defs['art_type'] = f('art_type','Art Type','آرٹ کی قسم','Art/Craft',False,S,'art_type',['art'])
        defs['acid_free'] = f('acid_free','Acid Free','ایسڈ فری','Art/Craft',False,B,'acid_free',['art'])
        defs['archival_quality'] = f('archival_quality','Archival Quality','آرکائیول کوالٹی','Art/Craft',False,B,'archival_quality',['art'])
        defs['is_non_toxic'] = f('is_non_toxic','Non Toxic','غیر زہریلا','Art/Craft',False,B,'is_non_toxic',['art'])
        defs['usage_type'] = f('usage_type','Usage Type','استعمال کی قسم','Art/Craft',False,S,'usage_type',['art'])
        defs['set_contents'] = f('set_contents','Set Contents','سیٹ کے مشمولات','Art/Craft',False,T,'set_contents',['art'])
        defs['instructions_included'] = f('instructions_included','Instructions Included','ہدایات شامل','Art/Craft',False,B,'instructions_included',['art'])

        # ── Liquor ──
        defs['alcohol_type'] = f('alcohol_type','Alcohol Type','الکحل کی قسم','Liquor/Wine',False,S,'alcohol_type',['liquor'])
        defs['vintage'] = f('vintage','Vintage','ونٹیج','Liquor/Wine',False,S,'vintage',['liquor'])
        defs['region'] = f('region','Region','علاقہ','Liquor/Wine',False,S,'region',['liquor'])
        defs['grape_variety'] = f('grape_variety','Grape Variety','انگور کی قسم','Liquor/Wine',False,S,'grape_variety',['liquor'])
        defs['alcohol_percentage'] = f('alcohol_percentage','Alcohol %','الکحل فیصد','Liquor/Wine',False,F,'alcohol_percentage',['liquor'])
        defs['bottle_size'] = f('bottle_size','Bottle Size','بوتل کا سائز','Liquor/Wine',False,S,'bottle_size',['liquor'])
        defs['aging_period'] = f('aging_period','Aging Period','عمر رسیدگی','Liquor/Wine',False,S,'aging_period',['liquor'])
        defs['tasting_notes'] = f('tasting_notes','Tasting Notes','چکھنے کے نوٹس','Liquor/Wine',False,T,'tasting_notes',['liquor'])
        defs['food_pairing'] = f('food_pairing','Food Pairing','کھانے کے ساتھ جوڑی','Liquor/Wine',False,T,'food_pairing',['liquor'])
        defs['sulfite_free'] = f('sulfite_free','Sulfite Free','سلفائٹ فری','Liquor/Wine',False,B,'sulfite_free',['liquor'])
        defs['import_country'] = f('import_country','Import Country','درآمدی ملک','Liquor/Wine',False,S,'import_country',['liquor'])

        # ── Furniture ──
        defs['furniture_type'] = f('furniture_type','Furniture Type','فرنیچر کی قسم','Furniture',False,S,'furniture_type',['furniture'])
        defs['room_type'] = f('room_type','Room Type','کمرے کی قسم','Furniture',False,S,'room_type',['furniture'])
        defs['is_customizable'] = f('is_customizable','Customizable','ترمیم کے قابل','Furniture',False,B,'is_customizable',['furniture'])

        # ── Wrapping ──
        defs['wrapping_type'] = f('wrapping_type','Wrapping Type','ریپنگ کی قسم','Gift Wrapping',False,S,'wrapping_type',['wrapping'])
        defs['paper_type'] = f('paper_type','Paper Type','کاغذ کی قسم','Gift Wrapping',False,S,'paper_type',['wrapping'])
        defs['is_recyclable'] = f('is_recyclable','Recyclable','ری سائیکل قابل','Gift Wrapping',False,B,'is_recyclable',['wrapping'])
        defs['is_biodegradable'] = f('is_biodegradable','Biodegradable','بائیوڈیگریڈیبل','Gift Wrapping',False,B,'is_biodegradable',['wrapping'])
        defs['ribbon_type'] = f('ribbon_type','Ribbon Type','ربن کی قسم','Gift Wrapping',False,S,'ribbon_type',['wrapping'])
        defs['add_on'] = f('add_on','Add On','اضافی اشیاء','Gift Wrapping',False,S,'add_on',['wrapping'])
        defs['delivery_option'] = f('delivery_option','Delivery Option','ڈیلیوری آپشن','Gift Wrapping',False,S,'delivery_option',['wrapping'])

        # Other fields
        defs['sheep_custom_notes'] = f('sheep_custom_notes','Custom Notes','اپنی مرضی کے نوٹس','Other',False,T,'sheep_custom_notes',[])

        # Load any saved custom fields
        self._custom_fields = self._load_custom_fields()
        for cf in self._custom_fields:
            defs[cf['key']] = cf

    # ── Shop Type ─────────────────────────────────────────────
    def _load_shop_type(self):
        s = QSettings(self.ORG, self.APP)
        return s.value(self.SHOP_KEY, 'general')

    def save_shop_type(self, shop_type):
        self._shop_type = shop_type
        s = QSettings(self.ORG, self.APP)
        s.setValue(self.SHOP_KEY, shop_type)
        s.sync()
        self._load_enabled_for_shop()

    def get_shop_type(self):
        return self._shop_type

    def get_enabled_fields_for_shop(self, shop_type):
        """Return the set of field keys that belong to this shop type."""
        return set(SHOP_FIELDS.get(shop_type, SHOP_FIELDS['general']))

    # ── Per-Shop-Type Settings ────────────────────────────────
    def _load_enabled_for_shop(self):
        s = QSettings(self.ORG, self.APP)
        key = f'enabled_fields_{self._shop_type}'
        raw = s.value(key)
        self._enabled = {}
        if isinstance(raw, str):
            try:
                self._enabled = json.loads(raw)
            except Exception:
                pass
        elif isinstance(raw, dict):
            self._enabled = raw
        # Apply defaults for fields belonging to this shop
        shop_fields = SHOP_FIELDS.get(self._shop_type, SHOP_FIELDS['general'])
        for fkey in shop_fields:
            defn = self._field_defs.get(fkey)
            if defn and fkey not in self._enabled:
                self._enabled[fkey] = defn['default_enabled']

    def _save_enabled_for_shop(self):
        s = QSettings(self.ORG, self.APP)
        key = f'enabled_fields_{self._shop_type}'
        s.setValue(key, json.dumps(self._enabled))
        s.sync()

    # ── Settings Persistence ─────────────────────────────────
    def _load_custom_fields(self):
        s = QSettings(self.ORG, self.APP)
        raw = s.value(self.CUSTOM_FIELDS_KEY)
        if isinstance(raw, str):
            try:
                return json.loads(raw)
            except Exception:
                pass
        elif isinstance(raw, list):
            return raw
        return []

    def _save_custom_fields(self):
        s = QSettings(self.ORG, self.APP)
        s.setValue(self.CUSTOM_FIELDS_KEY, json.dumps(self._custom_fields))
        s.sync()

    # ── Public API ───────────────────────────────────────────
    def is_enabled(self, key):
        return self._enabled.get(key, False)

    def set_enabled(self, key, enabled):
        self._enabled[key] = enabled
        self._save_enabled_for_shop()

    def get_all_fields(self):
        return dict(self._field_defs)

    def get_enabled_fields(self):
        st = SHOP_FIELDS.get(self._shop_type, SHOP_FIELDS['general'])
        return {k: v for k, v in self._field_defs.items()
                if k in st and self._enabled.get(k, False)}

    def get_fields_for_current_shop(self):
        st = SHOP_FIELDS.get(self._shop_type, SHOP_FIELDS['general'])
        return {k: v for k, v in self._field_defs.items() if k in st}

    def get_fields_by_category(self, shop_filter=True):
        cats = {}
        fields = self.get_fields_for_current_shop() if shop_filter else self._field_defs
        for key, defn in fields.items():
            cat = defn['category']
            if cat not in cats:
                cats[cat] = {}
            cats[cat][key] = defn
        return cats

    def get_field(self, key):
        return self._field_defs.get(key)

    def get_form_fields(self):
        return self.get_enabled_fields()

    def get_table_fields(self):
        return self.get_enabled_fields()

    def get_searchable_fields(self):
        st = SHOP_FIELDS.get(self._shop_type, SHOP_FIELDS['general'])
        return {k: v for k, v in self._field_defs.items()
                if k in st and self._enabled.get(k, False) and v.get('searchable')}

    def get_label_fields(self):
        return self.get_enabled_fields()

    def add_custom_field(self, label, ftype='string'):
        idx = len(self._custom_fields) + 1
        key = f'custom_{idx}_{label.lower().replace(" ", "_")[:20]}'
        field = {'key': key, 'label_en': label, 'label_ur': label,
                 'category': 'Custom Fields', 'default_enabled': True,
                 'type': ftype, 'db_field': key, 'searchable': True,
                 'custom': True, 'shop_types': [self._shop_type]}
        self._custom_fields.append(field)
        self._field_defs[key] = field
        self._enabled[key] = True
        self._save_custom_fields()
        self._save_enabled_for_shop()
        return key

    def remove_custom_field(self, key):
        self._custom_fields = [cf for cf in self._custom_fields if cf['key'] != key]
        if key in self._field_defs:
            del self._field_defs[key]
        if key in self._enabled:
            del self._enabled[key]
        self._save_custom_fields()
        self._save_enabled_for_shop()

    def reset_to_defaults(self):
        self._enabled = {}
        shop_fields = SHOP_FIELDS.get(self._shop_type, SHOP_FIELDS['general'])
        for fkey in shop_fields:
            defn = self._field_defs.get(fkey)
            if defn and not defn.get('custom'):
                self._enabled[fkey] = defn['default_enabled']
        self._save_enabled_for_shop()

    # ── Column Settings ──────────────────────────────────────
    def load_column_settings(self):
        s = QSettings(self.ORG, self.APP)
        raw = s.value(self.COLUMN_SETTINGS_KEY)
        if isinstance(raw, str):
            try:
                return json.loads(raw)
            except Exception:
                pass
        elif isinstance(raw, dict):
            return raw
        return {}

    def save_column_settings(self, settings):
        s = QSettings(self.ORG, self.APP)
        s.setValue(self.COLUMN_SETTINGS_KEY, json.dumps(settings))
        s.sync()

    # ── Label Settings ───────────────────────────────────────
    def load_label_settings(self):
        s = QSettings(self.ORG, self.APP)
        raw = s.value(self.LABEL_SETTINGS_KEY)
        if isinstance(raw, str):
            try:
                return json.loads(raw)
            except Exception:
                pass
        elif isinstance(raw, dict):
            return raw
        return {}

    def save_label_settings(self, settings):
        s = QSettings(self.ORG, self.APP)
        s.setValue(self.LABEL_SETTINGS_KEY, json.dumps(settings))
        s.sync()

    # ── Tax / Profit Calculations ────────────────────────────
    @staticmethod
    def calculate_tax_amount(purchase_price, tax_percentage):
        return round(purchase_price * (tax_percentage / 100.0), 2)

    @staticmethod
    def calculate_cost_price(purchase_price, tax_amount):
        return round(purchase_price + tax_amount, 2)

    @staticmethod
    def calculate_profit(retail_price, cost_price):
        return round(retail_price - cost_price, 2)

    @staticmethod
    def calculate_profit_percentage(profit, cost_price):
        if cost_price <= 0:
            return 0.0
        return round((profit / cost_price) * 100, 2)

    @staticmethod
    def calculate_wholesale_profit(wholesale_price, cost_price):
        return round(wholesale_price - cost_price, 2)

    @staticmethod
    def calculate_discount_amount(price, discount_percentage):
        return round(price * (discount_percentage / 100.0), 2)

    @staticmethod
    def calculate_final_sale_price(retail_price, discount_amount):
        return round(retail_price - discount_amount, 2)

    # ── Expiry Checking ──────────────────────────────────────
    @staticmethod
    def check_expiry_status(expiry_date_str, alert_days=30):
        if not expiry_date_str:
            return 'no_date'
        try:
            for fmt in ('%Y-%m-%d', '%d/%m/%Y', '%Y/%m/%d', '%d-%m-%Y'):
                try:
                    exp = datetime.strptime(str(expiry_date_str).split()[0], fmt)
                    break
                except ValueError:
                    continue
            else:
                return 'no_date'
            now = datetime.now()
            if exp.date() < now.date():
                return 'expired'
            days_until = (exp.date() - now.date()).days
            if days_until <= alert_days:
                return 'expiring_soon'
            return 'ok'
        except Exception:
            return 'no_date'

    # ── Color Indicators ─────────────────────────────────────
    def get_profit_color(self, profit):
        if profit > 0:
            return QColor('#27ae60')
        elif profit < 0:
            return QColor('#e74c3c')
        return QColor('#7f8c8d')

    def get_stock_color(self, stock, low_stock):
        if stock <= 0:
            return QColor('#e74c3c'), QColor('#ffeaea')
        elif stock <= low_stock:
            return QColor('#f39c12'), QColor('#fff8e1')
        return QColor('#27ae60'), None

    def get_expiry_colors(self, status):
        if status == 'expired':
            return QColor('#ffffff'), QColor('#e74c3c')
        elif status == 'expiring_soon':
            return QColor('#000000'), QColor('#f1c40f')
        return None, None


# Global accessor
def get_field_manager():
    return DynamicFieldManager()


# ═══════════════════════════════════════════════════════════════
#  SHOP BRANDING MANAGER  -  persistent storage via QSettings
# ═══════════════════════════════════════════════════════════════
class ShopBrandingManager:
    ORG = 'QureshiSoft'
    APP = 'POS_System'
    KEY = 'shop_branding'

    @classmethod
    def load(cls) -> dict:
        s = QSettings(cls.ORG, cls.APP)
        raw = s.value(cls.KEY)
        if isinstance(raw, str):
            try:
                return json.loads(raw)
            except Exception:
                pass
        if isinstance(raw, dict):
            return raw
        try:
            p = 'config/shop_info.json'
            if os.path.exists(p):
                with open(p) as f:
                    return json.load(f)
        except Exception:
            pass
        return {'name': '', 'logo': '', 'address': '', 'phone': ''}

    @classmethod
    def save(cls, data: dict):
        s = QSettings(cls.ORG, cls.APP)
        s.setValue(cls.KEY, json.dumps(data))
        s.sync()
        try:
            os.makedirs('config', exist_ok=True)
            with open('config/shop_info.json', 'w') as f:
                json.dump(data, f, indent=2)
        except Exception:
            pass


# ═══════════════════════════════════════════════════════════════
#  SHOP BRANDING DIALOG
# ═══════════════════════════════════════════════════════════════
class ProductImageGrid(QScrollArea):
    product_activated = Signal(dict)
    selection_changed = Signal(set)  # set of selected product IDs
    CARD_W = 160
    CARD_H = 200

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(_sb_as_needed())
        self.setVerticalScrollBarPolicy(_sb_always_on())
        self._products = []
        self._selected_ids = set()
        self._container = QWidget()
        self._grid = QGridLayout(self._container)
        self._grid.setSpacing(8)
        self._grid.setContentsMargins(8, 8, 8, 8)
        self.setWidget(self._container)

    def set_products(self, products: list):
        self._products = products
        self._selected_ids.clear()
        self._rebuild()

    def _rebuild(self):
        while self._grid.count():
            item = self._grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        cols = max(1, self.viewport().width() // (self.CARD_W + 10))
        for idx, prod in enumerate(self._products):
            card = self._make_card(prod)
            self._grid.addWidget(card, idx // cols, idx % cols)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._rebuild()

    def _card_style(self, selected=False):
        if selected:
            return ('QFrame{background:#e8f4fd;border:2px solid #2980b9;border-radius:8px;}'
                    'QFrame:hover{background:#d4edfa;}')
        return ('QFrame{background:white;border:1px solid #e0e0e0;border-radius:8px;}'
                'QFrame:hover{border:1px solid #3498db;background:#f0f8ff;}')

    def _toggle_selection(self, prod_id, card):
        if prod_id in self._selected_ids:
            self._selected_ids.discard(prod_id)
            card.setStyleSheet(self._card_style(False))
        else:
            # If not holding Ctrl, clear previous selection
            modifiers = QApplication.keyboardModifiers()
            if not (modifiers & Qt.KeyboardModifier.ControlModifier):
                self._clear_all_selection()
            self._selected_ids.add(prod_id)
            card.setStyleSheet(self._card_style(True))
        self.selection_changed.emit(set(self._selected_ids))

    def _clear_all_selection(self):
        for pid in list(self._selected_ids):
            self._selected_ids.discard(pid)
        for idx, prod in enumerate(self._products):
            cols = max(1, self.viewport().width() // (self.CARD_W + 10))
            item = self._grid.itemAtPosition(idx // cols, idx % cols)
            if item and item.widget():
                item.widget().setStyleSheet(self._card_style(False))

    def _make_card(self, prod: dict) -> QFrame:
        card = QFrame()
        card.setFixedSize(self.CARD_W, self.CARD_H)
        card.setStyleSheet(self._card_style(False))
        card.setCursor(Qt.CursorShape.PointingHandCursor)

        lay = QVBoxLayout(card)
        lay.setContentsMargins(6, 6, 6, 6)
        lay.setSpacing(4)

        img_lbl = QLabel()
        img_lbl.setFixedHeight(100)
        img_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        img_lbl.setStyleSheet('background:#f5f5f5;border-radius:6px;')
        img_path = (prod.get('image_path') or prod.get('image') or '').strip()
        _card_loaded = False
        if img_path:
            _card_candidates = [img_path]
            if not os.path.isabs(img_path):
                _card_candidates.append(os.path.join(os.getcwd(), img_path))
            for _cc in _card_candidates:
                if os.path.isfile(_cc):
                    _cpix = QPixmap(_cc)
                    if not _cpix.isNull():
                        _cpix = _cpix.scaled(self.CARD_W - 16, 96, Qt.AspectRatioMode.KeepAspectRatio,
                                             Qt.TransformationMode.SmoothTransformation)
                        img_lbl.setPixmap(_cpix)
                        _card_loaded = True
                        break
        if not _card_loaded:
            img_lbl.setText('No Image')
            img_lbl.setStyleSheet('font-size:11px;color:#aaa;background:#f5f5f5;border-radius:6px;')
        lay.addWidget(img_lbl)

        fm = get_field_manager()
        name_key = fm.get_field('product_name')['db_field'] if fm.is_enabled('product_name') else 'name'
        name_lbl = QLabel(prod.get(name_key, 'Unknown')[:22])
        name_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        name_lbl.setStyleSheet('font-weight:bold;font-size:10px;')
        name_lbl.setWordWrap(True)
        lay.addWidget(name_lbl)

        price = prod.get('sale_price') or prod.get('retail_price') or 0
        price_lbl = QLabel(f'Rs. {price:,.0f}')
        price_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        price_lbl.setStyleSheet('color:#27ae60;font-weight:bold;font-size:11px;')
        lay.addWidget(price_lbl)

        stock = prod.get('stock_quantity') or prod.get('stock', 0)
        low = prod.get('low_stock_alert') or prod.get('low_stock', 5)
        color = '#e74c3c' if stock <= low else '#7f8c8d'
        stk_lbl = QLabel(f'Stock: {stock}')
        stk_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        stk_lbl.setStyleSheet(f'color:{color};font-size:9px;')
        lay.addWidget(stk_lbl)

        # Expiry indicator on card
        if fm.is_enabled('expiry_date'):
            exp = prod.get('expiry_date', '')
            if exp:
                status = fm.check_expiry_status(str(exp), prod.get('expiry_alert_days', 30))
                if status == 'expired':
                    exp_lbl = QLabel('EXPIRED')
                    exp_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
                    exp_lbl.setStyleSheet('color:#e74c3c;font-size:8px;font-weight:bold;background:#ffeaea;border-radius:3px;')
                    lay.addWidget(exp_lbl)
                elif status == 'expiring_soon':
                    exp_lbl = QLabel('Expiring Soon')
                    exp_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
                    exp_lbl.setStyleSheet('color:#f39c12;font-size:8px;font-weight:bold;background:#fff8e1;border-radius:3px;')
                    lay.addWidget(exp_lbl)

        lay.addStretch()
        pid = prod.get('id', 0)
        card.mouseDoubleClickEvent = lambda e, p=prod: self.product_activated.emit(p)
        card.mousePressEvent = lambda e, p=prod, c=card: self._toggle_selection(p.get('id'), c)
        return card


# ═══════════════════════════════════════════════════════════════
#  COLLAPSIBLE SIDEBAR WRAPPER
# ═══════════════════════════════════════════════════════════════
class CollapsiblePanel(QWidget):
    toggled = Signal(bool)

    def __init__(self, child: QWidget, title='', parent=None):
        super().__init__(parent)
        self._expanded = True
        self._child = child
        self._title = title

        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self._child_wrap = QWidget()
        wl = QHBoxLayout(self._child_wrap)
        wl.setContentsMargins(0, 0, 0, 0)
        wl.addWidget(child)
        root.addWidget(self._child_wrap)

        self._toggle_btn = QToolButton()
        self._toggle_btn.setFixedWidth(20)
        self._toggle_btn.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)
        self._toggle_btn.setStyleSheet(
            'QToolButton{background:#dde3ea;border:none;}'
            'QToolButton:hover{background:#b3c0cc;}')
        self._toggle_btn.clicked.connect(self._toggle)
        root.addWidget(self._toggle_btn)
        self._refresh_label()

    def _toggle(self):
        self._expanded = not self._expanded
        self._child_wrap.setVisible(self._expanded)
        self._refresh_label()
        self.toggled.emit(self._expanded)

    def _refresh_label(self):
        self._toggle_btn.setText('<' if self._expanded else '>')
        tip = 'Collapse form' if self._expanded else 'Expand form'
        self._toggle_btn.setToolTip(tip)


# ═══════════════════════════════════════════════════════════════
#  ALWAYS-SCROLLBAR TABLE
# ═══════════════════════════════════════════════════════════════
class PersistentScrollTable(QTableWidget):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._enforce_scrollbars()

    def _enforce_scrollbars(self):
        always = _sb_always_on()
        self.setHorizontalScrollBarPolicy(always)
        self.setVerticalScrollBarPolicy(always)
        spp = QAbstractItemView.ScrollMode.ScrollPerPixel
        self.setHorizontalScrollMode(spp)
        self.setVerticalScrollMode(spp)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._enforce_scrollbars()

    def showEvent(self, event):
        super().showEvent(event)
        self._enforce_scrollbars()


# ═══════════════════════════════════════════════════════════════
#  SMART SEARCH WORKER  (for performance with large datasets)
# ═══════════════════════════════════════════════════════════════
class SmartSearchWorker:
    """Performs optimized search across all enabled fields."""

    @staticmethod
    def search(products, query, field_manager=None):
        if not query or not products:
            return products
        if field_manager is None:
            field_manager = get_field_manager()

        query_lower = query.lower().strip()
        q_parts = query_lower.split()

        searchable = field_manager.get_searchable_fields()
        results = []

        for prod in products:
            match = False
            # Check all searchable fields
            for key, defn in searchable.items():
                db_field = defn['db_field']
                val = prod.get(db_field, '')
                if not val:
                    continue
                val_str = str(val).lower()
                # Match any part of query
                if query_lower in val_str:
                    match = True
                    break
                # For list-type fields (comma-separated), check individual items
                if defn['type'] in [field_manager.TYPE_LIST, field_manager.TYPE_TEXT]:
                    items = [v.strip().lower() for v in str(val).split(',')]
                    if any(query_lower == item for item in items):
                        match = True
                        break
            # Also search legacy field names for backward compatibility
            if not match:
                legacy_fields = ['name', 'barcode', 'code', 'serial', 'supplier',
                                 'category', 'brand', 'model', 'description', 'notes', 'tags']
                for lf in legacy_fields:
                    val = prod.get(lf, '')
                    if val and query_lower in str(val).lower():
                        match = True
                        break
            if match:
                results.append(prod)

        return results


# ═══════════════════════════════════════════════════════════════
#  EXPIRY NOTIFICATION DIALOG
# ═══════════════════════════════════════════════════════════════
