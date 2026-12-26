import logging
from typing import Any, Dict, List, Tuple
from uuid import uuid4

from fastapi.encoders import jsonable_encoder

from app.core.config import settings

logger = logging.getLogger("ai_securetour.db")

supabase_client = None

if settings.STORAGE_MODE == "supabase":
    if not settings.SUPABASE_URL or not settings.SUPABASE_SECRET_KEY:
        raise RuntimeError(
            "STORAGE_MODE is 'supabase' but SUPABASE_URL or "
            "SUPABASE_SECRET_KEY is not configured."
        )

    try:
        from supabase import Client, create_client

        supabase_client: Client = create_client(
            settings.SUPABASE_URL,
            settings.SUPABASE_SECRET_KEY,
        )
        logger.info("Supabase backend storage client initialized.")
    except Exception:
        logger.exception("Failed to initialize Supabase backend storage client.")
        raise
else:
    logger.warning(
        "Using process-local in-memory backend storage. Records are not persistent."
    )


class DataStore:
    def __init__(self, client: Any = None):
        self._client = client
        self._memory: Dict[str, Dict[str, Any]] = {}
        self._sequences: Dict[str, int] = {}

    def _collection(self, name: str) -> Dict[str, Any]:
        return self._memory.setdefault(name, {})

    def _select(self, collection: str) -> List[Dict[str, Any]]:
        if self._client is None:
            return [
                {"record_key": key, "payload": value}
                for key, value in self._collection(collection).items()
            ]

        response = (
            self._client.table("backend_records")
            .select("record_key,payload")
            .eq("collection", collection)
            .order("record_id")
            .execute()
        )
        return [
            {"record_key": row["record_key"], "payload": row["payload"]}
            for row in response.data
        ]

    def map_get(self, collection: str, key: str, default: Any = None) -> Any:
        if self._client is None:
            return self._collection(collection).get(f"map:{key}", default)

        response = (
            self._client.table("backend_records")
            .select("payload")
            .eq("collection", collection)
            .eq("record_key", f"map:{key}")
            .maybe_single()
            .execute()
        )
        return response.data["payload"] if response.data else default

    def map_set(self, collection: str, key: str, value: Dict[str, Any]) -> None:
        if self._client is None:
            self._collection(collection)[f"map:{key}"] = value
            return

        self._client.table("backend_records").upsert(
            {
                "collection": collection,
                "record_key": f"map:{key}",
                "payload": jsonable_encoder(value),
            },
            on_conflict="collection,record_key",
        ).execute()

    def map_values(self, collection: str) -> List[Dict[str, Any]]:
        if self._client is None:
            return list(self._collection(collection).values())

        return [
            row["payload"]
            for row in self._select(collection)
            if row["record_key"].startswith("map:")
        ]

    def records(self, collection: str) -> List[Dict[str, Any]]:
        return [row["payload"] for row in self._select(collection)]

    def records_with_keys(self, collection: str) -> List[Tuple[str, Dict[str, Any]]]:
        return [
            (row["record_key"], row["payload"])
            for row in self._select(collection)
        ]

    def append(self, collection: str, value: Dict[str, Any]) -> None:
        if self._client is None:
            self._collection(collection)[f"item:{uuid4()}"] = value
            return

        self._client.table("backend_records").insert(
            {
                "collection": collection,
                "record_key": f"item:{uuid4()}",
                "payload": jsonable_encoder(value),
            }
        ).execute()

    def update_record(
        self,
        collection: str,
        record_key: str,
        value: Dict[str, Any],
    ) -> None:
        if self._client is None:
            self._collection(collection)[record_key] = value
            return

        self._client.table("backend_records").upsert(
            {
                "collection": collection,
                "record_key": record_key,
                "payload": jsonable_encoder(value),
            },
            on_conflict="collection,record_key",
        ).execute()

    def next_id(self, sequence_name: str) -> int:
        if self._client is None:
            next_value = self._sequences.get(sequence_name, 0) + 1
            self._sequences[sequence_name] = next_value
            return next_value

        response = self._client.rpc(
            "next_backend_sequence",
            {"p_sequence_name": sequence_name},
        ).execute()
        return int(response.data)

    def check_connection(self) -> str:
        if self._client is None:
            return "memory"

        self._client.table("backend_records").select("record_id").limit(1).execute()
        return "supabase"


db = DataStore(supabase_client)
