"""Test configuration for integration tests.

Sets DATABASE_URL to a file-based SQLite database *before* any `src` module
is imported, so the module-level engine in src.database is created against
the test database rather than the production PostgreSQL URL. This avoids a
dual-engine mismatch between the lifespan startup (which uses the global
engine directly) and a dependency-override approach.
"""

import os
import tempfile

_tmp_db_fd, _tmp_db_path = tempfile.mkstemp(suffix=".db")
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp_db_path}"
os.environ["APP_ENV"] = "development"
os.environ["ANTHROPIC_API_KEY"] = "test-key-not-used-because-ai-layer-is-mocked"
