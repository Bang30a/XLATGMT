import sys
from PyQt6.QtWidgets import QApplication

from main_window import PaintWindow

if __name__ == '__main__':
    app = QApplication(sys.argv)
    
    app.setStyle('Fusion') 
    
    window = PaintWindow()
    window.show()
    
    sys.exit(app.exec())