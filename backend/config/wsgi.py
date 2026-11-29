"""
WSGI config for College ERP project.
"""

import os
import sys
from pathlib import Path

# Add backend and apps to path
CURRENT_DIR = Path(__file__).resolve().parent.parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))
if str(CURRENT_DIR / 'apps') not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR / 'apps'))

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

application = get_wsgi_application()
