import os
import sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from ui.components import carregar_css
from views import base_legal

carregar_css()
base_legal.render()
