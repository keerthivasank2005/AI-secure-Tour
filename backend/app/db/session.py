import logging
import os
from typing import Dict, List, Any, Optional
from datetime import datetime, timezone
from app.core.config import settings

logger = logging.getLogger("ai_securetour.db")

supabase_client = None

if settings.SUPABASE_URL and settings.SUPABASE_SERVICE_ROLE_KEY:
    try:
        from supabase import create_client, Client
        supabase_client: Client = create_client(settings.SUPABASE_URL, settings.SUPABASE_SERVICE_ROLE_KEY)
        logger.info("Supabase PostgreSQL client initialized successfully.")
    except Exception as e:
        logger.error(f"Failed to initialize Supabase client: {e}")
        supabase_client = None
else:
    logger.critical("CRITICAL: SUPABASE_URL or SUPABASE_SERVICE_ROLE_KEY missing from environment variables.")
    supabase_client = None

# We use the actual supabase_client instead of MockDB.
db = supabase_client
