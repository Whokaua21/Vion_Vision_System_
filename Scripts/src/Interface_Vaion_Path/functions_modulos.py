from PySide6.QtWidgets import (
    QApplication,
    QWidget,
    QFrame,
    QLabel,
    QLineEdit,
    QPushButton,
    QCheckBox,
    QVBoxLayout,
    QHBoxLayout,
)
from PySide6.QtGui import (
    QPainter,
    QLinearGradient,
    QColor,
    QPixmap,
    QPainterPath,
    QPen,
    QFont,
    QIcon
)
from PySide6.QtCore import (
    Qt,
    QEvent,
    QPointF,
    QRectF,
    QPoint,
    QPropertyAnimation,
    QEasingCurve,
)
from PySide6.QtGui import QPainter, QLinearGradient, QColor, QPixmap, QPainterPath, QPen, QFont,QIcon
from PySide6.QtCore import Qt, QRectF, QTimer

def put_incon(path_icon):
    incon = QIcon(path_icon)
    return incon
