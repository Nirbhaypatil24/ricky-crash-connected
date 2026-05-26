"""
Ads Display Widget - Handles right-side screen (Ads and Map)
Updated: Removed hardcoded dimensions so SOS button stays visible
"""

import os
from PyQt5.QtWidgets import QWidget, QVBoxLayout, QStackedWidget, QLabel, QSizePolicy
from PyQt5.QtCore import QTimer, Qt
from PyQt5.QtGui import QMovie

from .map_widget import MapWidget 

class AdsDisplayWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.sos_mode = False
        self.showing_map = True
        self.current_ad_index = 0
        self.ad_files = ['ad_1.gif', 'ad_2.gif', 'ad_3.gif', 'ad_4.gif']
        
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.assets_dir = os.path.join(base_dir, 'assets')
        
        self.setup_ui()

    def setup_ui(self):
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.stack = QStackedWidget()
        
        self.ad_label = QLabel("LOADING AD...")
        self.ad_label.setAlignment(Qt.AlignCenter)
        self.ad_label.setStyleSheet("background-color: #000000; color: #888; font-size: 24px;")
        self.ad_label.setScaledContents(True) 
        
        self.map_widget = MapWidget()
        self.stack.addWidget(self.ad_label) 
        self.stack.addWidget(self.map_widget) 
        self.stack.setCurrentWidget(self.map_widget)
        self.layout.addWidget(self.stack)
        
        self.timer = QTimer()
        self.timer.timeout.connect(self.rotate_display)
        self.timer.start(10000) 

    def load_next_ad(self):
        current_file = self.ad_files[self.current_ad_index]
        ad_path = os.path.join(self.assets_dir, current_file)
        
        if os.path.exists(ad_path):
            movie = QMovie(ad_path)
            self.ad_label.setMovie(movie)
            movie.start()
        else:
            self.ad_label.setText(f"⚠️ Missing Ad: {current_file}")
            
        self.current_ad_index = (self.current_ad_index + 1) % len(self.ad_files)

    def rotate_display(self):
        if not self.sos_mode:
            if self.showing_map:
                self.load_next_ad()
                self.stack.setCurrentIndex(0)
                self.showing_map = False
            else:
                self.stack.setCurrentIndex(1)
                if self.ad_label.movie():
                    self.ad_label.movie().stop()
                self.showing_map = True

    def set_sos_mode(self, active):
        self.sos_mode = active
        if active:
            if hasattr(self, 'timer'):
                self.timer.stop()
            if hasattr(self, 'ad_label') and self.ad_label.movie():
                self.ad_label.movie().stop()
            try:
                if hasattr(self, 'stack') and hasattr(self, 'map_widget'):
                    self.stack.setCurrentWidget(self.map_widget)
                    self.showing_map = True
            except Exception:
                pass
                
            self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
            self.setStyleSheet("border: 8px solid #FF3B30;")
        else:
            self.setStyleSheet("")
            if hasattr(self, 'timer'):
                self.timer.start()
