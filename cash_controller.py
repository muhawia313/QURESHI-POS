# controllers/cash_controller.py - Cash Register Controller (Complete)

import csv
import os
from datetime import datetime
from PySide6.QtCore import QObject
from PySide6.QtWidgets import QMessageBox, QFileDialog
from core.logger import app_logger


class CashController(QObject):
    """Fully functional cash register controller."""

    def __init__(self, view):
        super().__init__()
        self.view = view
        from models.cash_register import CashRegister
        self.model = CashRegister()
        self._current_shift = None
        self._setup()

    def _setup(self):
        self.view.bind_controller(self)
        self.refresh()

    # ------------------------------------------------------------------
    # Shift
    # ------------------------------------------------------------------
    def start_shift(self, opening_balance: float, cashier: str):
        if self._current_shift:
            QMessageBox.warning(
                self.view, "شفٹ پہلے سے جاری / Shift Already Active",
                "پہلے شفٹ بند کریں / Please close the current shift first."
            )
            return
        if not cashier.strip():
            QMessageBox.warning(
                self.view, "توثیق / Validation",
                "کیشیر کا نام درج کریں / Enter cashier name."
            )
            return
        shift_id = self.model.open_shift(opening_balance, cashier)
        if shift_id > 0:
            self._current_shift = self.model.get_by_id(shift_id)
            QMessageBox.information(
                self.view, "شفٹ شروع / Shift Started",
                f"شفٹ شروع ہو گئی! ابتدائی نقدی: Rs. {opening_balance:,.2f}\n"
                f"Shift started! Opening: Rs. {opening_balance:,.2f}"
            )
            self.refresh()
        else:
            QMessageBox.critical(self.view, "Error", "شفٹ شروع نہیں ہوئی / Could not start shift.")

    def close_shift(self, closing_balance: float):
        if not self._current_shift:
            QMessageBox.warning(
                self.view, "کوئی شفٹ نہیں / No Active Shift",
                "پہلے شفٹ شروع کریں / Start a shift first."
            )
            return
        shift_id = self._current_shift['id']
        summary = self.model.get_shift_summary(shift_id)
        expected = summary.get('expected_closing', 0)
        variance = closing_balance - expected
        msg = (
            f"ابتدائی نقدی / Opening:  Rs. {summary.get('opening_balance', 0):,.2f}\n"
            f"کل آمدنی / Total In:  Rs. {summary.get('total_in', 0):,.2f}\n"
            f"کل خرچ / Total Out: Rs. {summary.get('total_out', 0):,.2f}\n"
            f"متوقع / Expected:  Rs. {expected:,.2f}\n"
            f"اصل / Actual:    Rs. {closing_balance:,.2f}\n"
            f"فرق / Variance:  Rs. {variance:,.2f}\n\n"
            f"کیا آپ شفٹ بند کرنا چاہتے ہیں؟ / Close shift?"
        )
        reply = QMessageBox.question(
            self.view, "شفٹ بند کریں / Close Shift", msg,
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            cashier = self._current_shift.get('cashier', '')
            if self.model.close_shift(shift_id, closing_balance, cashier):
                self._current_shift = None
                QMessageBox.information(
                    self.view, "شفٹ بند / Shift Closed",
                    "شفٹ کامیابی سے بند ہو گئی! / Shift closed successfully!"
                )
                self.refresh()
            else:
                QMessageBox.critical(self.view, "Error", "شفٹ بند نہیں ہوئی / Could not close shift.")

    # ------------------------------------------------------------------
    # Transactions
    # ------------------------------------------------------------------
    def cash_in(self, amount: float, reason: str, notes: str):
        if not self._current_shift:
            QMessageBox.warning(self.view, "Error", "پہلے شفٹ شروع کریں / Start a shift first.")
            return
        if amount <= 0:
            QMessageBox.warning(self.view, "توثیق / Validation", "رقم صفر سے زیادہ ہونی چاہیے / Amount must be > 0.")
            return
        shift_id = self._current_shift['id']
        cashier  = self._current_shift.get('cashier', '')
        balance  = self.model.get_current_balance(shift_id) + amount
        tx_id = self.model.add_transaction(shift_id, 'cash_in', amount, reason, notes, cashier, balance)
        if tx_id > 0:
            self.view.show_success(f"نقدی شامل ہو گئی! Rs. {amount:,.2f} / Cash In: Rs. {amount:,.2f}")
            self.view.clear_cashin_form()
            self.refresh()
        else:
            QMessageBox.critical(self.view, "Error", "نقدی شامل نہیں ہوئی / Cash in failed.")

    def cash_out(self, amount: float, reason: str, notes: str):
        if not self._current_shift:
            QMessageBox.warning(self.view, "Error", "پہلے شفٹ شروع کریں / Start a shift first.")
            return
        if amount <= 0:
            QMessageBox.warning(self.view, "توثیق / Validation", "رقم صفر سے زیادہ ہونی چاہیے / Amount must be > 0.")
            return
        shift_id = self._current_shift['id']
        current  = self.model.get_current_balance(shift_id)
        if amount > current:
            QMessageBox.warning(
                self.view, "ناکافی نقدی / Insufficient Cash",
                f"موجودہ نقدی Rs. {current:,.2f} ہے\nAvailable: Rs. {current:,.2f}"
            )
            return
        cashier = self._current_shift.get('cashier', '')
        balance = current - amount
        tx_id = self.model.add_transaction(shift_id, 'cash_out', amount, reason, notes, cashier, balance)
        if tx_id > 0:
            self.view.show_success(f"نقدی نکالی گئی! Rs. {amount:,.2f} / Cash Out: Rs. {amount:,.2f}")
            self.view.clear_cashout_form()
            self.refresh()
        else:
            QMessageBox.critical(self.view, "Error", "نقدی نہیں نکلی / Cash out failed.")

    def no_sale(self):
        if not self._current_shift:
            QMessageBox.warning(self.view, "Error", "پہلے شفٹ شروع کریں / Start a shift first.")
            return
        shift_id = self._current_shift['id']
        cashier  = self._current_shift.get('cashier', '')
        balance  = self.model.get_current_balance(shift_id)
        self.model.add_transaction(shift_id, 'no_sale', 0, 'No Sale', '', cashier, balance)
        self.view.show_success("کیش ڈراور کھل گیا / Cash drawer opened.")
        self.refresh()

    def delete_transaction(self, tx_id: int):
        reply = QMessageBox.question(
            self.view, "حذف کی تصدیق / Confirm Delete",
            "کیا آپ یہ لین دین حذف کرنا چاہتے ہیں؟ / Delete this transaction?",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            if self.model.delete_transaction(tx_id):
                self.refresh()
            else:
                QMessageBox.critical(self.view, "Error", "حذف نہیں ہوا / Delete failed.")

    def print_receipt(self, tx_id: int):
        QMessageBox.information(
            self.view, "رسید / Receipt",
            f"لین دین #{tx_id} کی رسید پرنٹ ہو رہی ہے\nPrinting receipt for transaction #{tx_id}"
        )

    # ------------------------------------------------------------------
    # Filter / Search
    # ------------------------------------------------------------------
    def filter_transactions(self, from_date: str, to_date: str, tx_type: str):
        txs = self.model.get_transactions(
            shift_id=None, from_date=from_date, to_date=to_date, tx_type=tx_type
        )
        self.view.set_history_table(txs)

    def search_transactions(self, query: str):
        if not query.strip():
            self.refresh()
            return
        txs = self.model.search_transactions(query)
        self.view.set_history_table(txs)

    # ------------------------------------------------------------------
    # Export / Print
    # ------------------------------------------------------------------
    def export_csv(self):
        path, _ = QFileDialog.getSaveFileName(
            self.view, "ایکسپورٹ / Export",
            f"cash_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            "CSV Files (*.csv)"
        )
        if not path:
            return
        try:
            txs = self.model.get_transactions()
            with open(path, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.writer(f)
                writer.writerow(['ID', 'Date/Time', 'Type', 'Amount', 'Reason', 'Notes', 'Cashier', 'Balance After'])
                for t in txs:
                    writer.writerow([
                        t.get('id'), t.get('created_at'), t.get('type'),
                        t.get('amount'), t.get('reason'), t.get('notes'),
                        t.get('cashier'), t.get('balance_after')
                    ])
            QMessageBox.information(self.view, "ایکسپورٹ / Export", f"کامیاب! / Exported to:\n{path}")
        except Exception as e:
            QMessageBox.critical(self.view, "Error", str(e))

    def print_z_report(self):
        if not self._current_shift:
            QMessageBox.warning(self.view, "Error", "کوئی شفٹ نہیں / No active shift.")
            return
        summary = self.model.get_shift_summary(self._current_shift['id'])
        report = (
            f"{'='*40}\n"
            f"       Z-REPORT / زیڈ رپورٹ\n"
            f"{'='*40}\n"
            f"تاریخ / Date: {datetime.now().strftime('%d/%m/%Y %H:%M')}\n"
            f"کیشیر / Cashier: {self._current_shift.get('cashier', '')}\n"
            f"{'='*40}\n"
            f"ابتدائی نقدی / Opening:  Rs. {summary.get('opening_balance', 0):>12,.2f}\n"
            f"کل آمدنی / Total In:  Rs. {summary.get('total_in', 0):>12,.2f}\n"
            f"کل خرچ / Total Out: Rs. {summary.get('total_out', 0):>12,.2f}\n"
            f"متوقع / Expected:  Rs. {summary.get('expected_closing', 0):>12,.2f}\n"
            f"{'='*40}\n"
        )
        QMessageBox.information(self.view, "Z-Report", report)

    # ------------------------------------------------------------------
    # Refresh
    # ------------------------------------------------------------------
    def refresh(self):
        self._current_shift = self.model.get_current_shift()
        self._update_status_bar()
        txs = self.model.get_transactions(
            shift_id=self._current_shift['id'] if self._current_shift else None
        )
        self.view.set_history_table(txs)

    def _update_status_bar(self):
        if self._current_shift:
            shift_id = self._current_shift['id']
            summary  = self.model.get_shift_summary(shift_id)
            self.view.update_status_bar(
                is_active=True,
                opening=summary.get('opening_balance', 0),
                total_in=summary.get('total_in', 0),
                total_out=summary.get('total_out', 0),
                expected=summary.get('expected_closing', 0),
                cashier=self._current_shift.get('cashier', ''),
            )
        else:
            self.view.update_status_bar(
                is_active=False, opening=0, total_in=0,
                total_out=0, expected=0, cashier=''
            )
