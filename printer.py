from escpos.printer import Network, Usb
import logging

# Configure basic logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class ThermalPrinterManager:
    """
    Manages communication with physical ESC/POS compatible thermal printers.
    Supports network (TCP/IP Port 9100) and USB printers.
    """
    
    def __init__(self, mode='network', host='192.168.1.100', port=9100, usb_vendor=None, usb_product=None):
        self.mode = mode
        self.printer = None
        
        try:
            if self.mode == 'network':
                # Connect to standard Ethernet/Wi-Fi receipt printer via Port 9100
                logger.info(f"Attempting to connect to Network printer at {host}:{port}")
                self.printer = Network(host, port=port)
                logger.info("Network printer connected successfully.")
                
            elif self.mode == 'usb':
                # Connect via USB (Requires PyUSB and exact Vendor/Product IDs)
                if usb_vendor and usb_product:
                    logger.info(f"Attempting to connect to USB printer (Vendor: {usb_vendor}, Product: {usb_product})")
                    self.printer = Usb(usb_vendor, usb_product)
                    logger.info("USB printer connected successfully.")
                else:
                    raise ValueError("USB Vendor ID and Product ID required for USB mode.")
        except Exception as e:
            logger.error(f"Failed to initialize thermal printer: {e}. Printing will be bypassed.")

    def print_receipt(self, transaction_data):
        """
        Generates and prints an 80mm thermal receipt.
        
        Expected transaction_data schema:
        {
            'transaction_id': 'TX-1001',
            'timestamp': '2026-08-26 20:30',
            'items': [
                {'name': 'Apple', 'quantity': 2, 'price': 1.98},
            ],
            'subtotal': 4.48,
            'tax': 0.36,
            'total': 4.84
        }
        """
        if not self.printer:
            logger.warning("Printer hardware not available. Skipping physical print job.")
            return False

        try:
            # --- HEADER ---
            self.printer.set(align='center', font='a', width=2, height=2)
            self.printer.text("AI POS STORE\n")
            self.printer.set(align='center', font='a', width=1, height=1)
            self.printer.text("123 Computer Vision Blvd\n")
            self.printer.text("San Francisco, CA 94107\n\n")
            
            self.printer.set(align='left')
            self.printer.text(f"Order #: {transaction_data.get('transaction_id', 'UNKNOWN')}\n")
            self.printer.text(f"Date:    {transaction_data.get('timestamp', 'UNKNOWN')}\n")
            self.printer.text("-" * 48 + "\n") # 48 chars fits exactly on standard 80mm paper
            
            # --- LINE ITEMS ---
            self.printer.set(align='left', font='a')
            for item in transaction_data.get('items', []):
                # Layout formulation: [Name (24 chars)] [Qty (4 chars)] [Price (10 chars)]
                name = str(item.get('name', 'Item'))[:24].ljust(24)
                qty = f"{item.get('quantity', 1)}x".rjust(4)
                price = f"${item.get('price', 0.00):.2f}".rjust(10)
                
                # Combine with spacing to hit exactly 48 characters width
                # 24 + 1(space) + 4 + 1(space) + 10 = 40. We have 8 chars padding if needed.
                # Actually let's just do: Name(26) Space(2) Qty(6) Space(2) Price(12) = 48
                line_name = str(item.get('name'))[:26].ljust(26)
                line_qty = f"{item.get('quantity')}x".rjust(6)
                line_price = f"${item.get('price'):.2f}".rjust(12)
                
                line = f"{line_name}  {line_qty}  {line_price}\n"
                self.printer.text(line)
                
            self.printer.text("-" * 48 + "\n")
            
            # --- TOTALS ---
            self.printer.set(align='right', font='a')
            subtotal = transaction_data.get('subtotal', 0)
            tax = transaction_data.get('tax', 0)
            total = transaction_data.get('total', 0)
            
            self.printer.text(f"Subtotal: ${subtotal:.2f}\n")
            self.printer.text(f"Tax (8%): ${tax:.2f}\n")
            
            # Emphasize Total
            self.printer.set(align='right', font='a', width=2, height=2)
            self.printer.text(f"TOTAL: ${total:.2f}\n")
            self.printer.text("\n")
            
            # --- FOOTER ---
            self.printer.set(align='center', font='a', width=1, height=1)
            self.printer.text("Thank you for your purchase!\n")
            self.printer.text("Powered by YOLOv8 Edge Vision\n")
            self.printer.text("www.aipos-example.com\n\n\n\n")
            
            # --- HARDWARE TRIGGERS ---
            # Trigger RJ11 Kick Cash Drawer (Usually pin 2 or 5 depending on the drawer)
            try:
                self.printer.cashdraw(2)
            except Exception as e:
                logger.warning(f"Could not trigger cash drawer: {e}")
                
            # Cut Paper (Partial or Full cut depending on hardware)
            self.printer.cut()
            
            logger.info(f"Receipt printed successfully for {transaction_data.get('transaction_id')}")
            return True
            
        except Exception as e:
            logger.error(f"Error during print job: {e}")
            return False

# --- Example Usage for Testing ---
if __name__ == "__main__":
    # Create manager (will fall back gracefully if IP is unreachable)
    pm = ThermalPrinterManager(mode='network', host='192.168.1.200')
    
    mock_transaction = {
        'transaction_id': 'TXN-99482',
        'timestamp': '2026-08-26 20:45:00',
        'items': [
            {'name': 'Organic Apple', 'quantity': 3, 'price': 3.60},
            {'name': 'Croissant', 'quantity': 1, 'price': 2.75},
            {'name': 'Water Bottle', 'quantity': 2, 'price': 3.00}
        ],
        'subtotal': 9.35,
        'tax': 0.75,
        'total': 10.10
    }
    
    pm.print_receipt(mock_transaction)
