import logging

from src.common.request_id import get_request_id


class RequestIdFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = get_request_id() or "-"
        return True


def setup_logging() -> None:
    old_factory = logging.getLogRecordFactory()

    def record_factory(*args, **kwargs):
        record = old_factory(*args, **kwargs)
        record.request_id = get_request_id() or "-"
        return record

    logging.setLogRecordFactory(record_factory)

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] [request_id=%(request_id)s] %(name)s: %(message)s",
        force=True,
    )
