"""
Shared slowapi Limiter instance, keyed by client IP.
Imported by main.py (to register the middleware/exception handler)
and by individual routers (to decorate sensitive endpoints).
"""
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
