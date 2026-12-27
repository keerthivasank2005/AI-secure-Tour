import os
import sys
from pathlib import Path

# Add backend directory to sys.path
backend_dir = Path(__file__).parent.resolve()
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

# Keep tests isolated from the configured Supabase project.
os.environ["STORAGE_MODE"] = "memory"
os.environ["ENVIRONMENT"] = "development"
os.environ["AUTH_MODE"] = "local_dev"
# Test-only secret so unit tests can mint temporary JWTs (never used in production).
os.environ["JWT_SECRET"] = "test-only-s0-jwt-secret-not-for-production-use"
