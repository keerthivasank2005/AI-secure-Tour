from typing import Any, Dict, List, Optional

from app.db.session import DataStore


class FakeResponse:
    def __init__(self, data: Any):
        self.data = data


class FakeSupabaseQuery:
    def __init__(self, client: "FakeSupabaseClient", table: str):
        self.client = client
        self.table = table
        self.operation = "select"
        self.values: Dict[str, Any] = {}
        self.filters: Dict[str, Any] = {}
        self.columns = ""
        self.limit_count: Optional[int] = None
        self.ordered_by: Optional[str] = None

    def select(self, columns: str):
        self.columns = columns
        self.operation = "select"
        return self

    def eq(self, key: str, value: Any):
        self.filters[key] = value
        return self

    def order(self, column: str):
        self.ordered_by = column
        return self

    def limit(self, count: int):
        self.limit_count = count
        return self

    def maybe_single(self):
        return self

    def upsert(self, values: Dict[str, Any], on_conflict: str):
        self.operation = "upsert"
        self.values = values
        return self

    def insert(self, values: Dict[str, Any]):
        self.operation = "insert"
        self.values = values
        return self

    def execute(self):
        rows = self.client.tables.setdefault(self.table, [])

        if self.operation in ("insert", "upsert"):
            key = (self.values["collection"], self.values["record_key"])
            existing = next(
                (
                    row for row in rows
                    if (row["collection"], row["record_key"]) == key
                ),
                None,
            )
            if existing is not None and self.operation == "upsert":
                existing["payload"] = self.values["payload"]
            else:
                self.client.next_record_id += 1
                rows.append({
                    **self.values,
                    "record_id": self.client.next_record_id,
                })
            return FakeResponse(None)

        selected = [
            row for row in rows
            if all(row.get(key) == value for key, value in self.filters.items())
        ]
        if self.ordered_by:
            selected.sort(key=lambda row: row[self.ordered_by])
        if self.limit_count is not None:
            selected = selected[:self.limit_count]
        if self.columns == "payload" and self.filters.get("record_key"):
            return FakeResponse(selected[0] if selected else None)
        return FakeResponse(selected)


class FakeSupabaseRpc:
    def __init__(self, client: "FakeSupabaseClient", sequence_name: str):
        self.client = client
        self.sequence_name = sequence_name

    def execute(self):
        self.client.sequences[self.sequence_name] = (
            self.client.sequences.get(self.sequence_name, 0) + 1
        )
        return FakeResponse(self.client.sequences[self.sequence_name])


class FakeSupabaseClient:
    def __init__(self):
        self.tables: Dict[str, List[Dict[str, Any]]] = {}
        self.next_record_id = 0
        self.sequences: Dict[str, int] = {}

    def table(self, name: str):
        return FakeSupabaseQuery(self, name)

    def rpc(self, name: str, params: Dict[str, str]):
        assert name == "next_backend_sequence"
        return FakeSupabaseRpc(self, params["p_sequence_name"])


def test_supabase_store_persists_map_and_list_records():
    store = DataStore(FakeSupabaseClient())
    assert store.check_connection() == "supabase"

    store.map_set("risk_scores", "tourist-1", {"level": "SAFE"})
    store.append("security_events", {"event_type": "HONEYTOKEN_TRIGGERED"})

    assert store.map_get("risk_scores", "tourist-1") == {"level": "SAFE"}
    assert store.records("security_events") == [
        {"event_type": "HONEYTOKEN_TRIGGERED"}
    ]

    store.map_set("risk_scores", "tourist-1", {"level": "HIGH"})
    assert store.map_values("risk_scores") == [{"level": "HIGH"}]


def test_supabase_store_updates_existing_record_and_allocates_sequence():
    store = DataStore(FakeSupabaseClient())
    store.append("debriefs", {"id": 1, "approved_for_training": False})
    key, record = store.records_with_keys("debriefs")[0]
    record["approved_for_training"] = True

    store.update_record("debriefs", key, record)

    assert store.records("debriefs") == [
        {"id": 1, "approved_for_training": True}
    ]
    assert store.next_id("debrief") == 1
    assert store.next_id("debrief") == 2
