class RecommendationAction:
    BUY = "buy"
    HOLD = "hold"
    SELL = "sell"


class SyncStatus:
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class ProviderName:
    MOCK = "mock"
    MOCK_SCHEDULER = "mock-scheduler"
    FAILING = "failing"
    UNKNOWN = "unknown"