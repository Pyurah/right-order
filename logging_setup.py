"""Structured JSON logging for Right Order. Standard library only.

Privacy is the governing constraint: this module and its callers log *operational*
facts only — what happened, which stage, how long it took, which error category —
never case text, answers, proposals, AI prompts/responses, retrieved passage text,
or raw IP addresses. Callers pass only safe, pre-approved fields via `extra`.

Output: one JSON object per line to stderr, plus an optional rotating file when
RIGHT_ORDER_LOG_FILE is set. Level comes from RIGHT_ORDER_LOG_LEVEL (default INFO).

Correlation IDs are stored in a contextvar, which is thread-local for both the
local ThreadingHTTPServer and gunicorn worker threads, so no call signatures change.
"""
import contextvars, json, logging, logging.handlers, os, secrets, sys, time

CORRELATION = contextvars.ContextVar('correlation_id', default='-')

# Keys the JSON formatter emits itself; anything in record.__dict__ beyond the
# standard LogRecord attributes and these is treated as a structured data field.
_STANDARD = set(vars(logging.makeLogRecord({})).keys()) | {'taskName'}


def new_id():
    """Return a short random correlation id and store it for this context."""
    cid = secrets.token_hex(6)
    CORRELATION.set(cid)
    return cid


def set_id(cid):
    CORRELATION.set(cid)
    return cid


def get_id():
    return CORRELATION.get()


class JsonFormatter(logging.Formatter):
    """Render a LogRecord as a single compact JSON line.

    Only the message, level, logger name, timestamp, correlation id, and
    explicitly-attached structured fields are serialized. Values that cannot be
    JSON-encoded are coerced to str so a stray object can never crash logging.
    """

    def format(self, record):
        out = {
            'ts': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(record.created)),
            'level': record.levelname,
            'logger': record.name,
            'msg': record.getMessage(),
            'correlation_id': CORRELATION.get(),
        }
        for key, value in record.__dict__.items():
            if key in _STANDARD or key.startswith('_'):
                continue
            try:
                json.dumps(value)
                out[key] = value
            except (TypeError, ValueError):
                out[key] = str(value)
        if record.exc_info:
            out['exc'] = self.formatException(record.exc_info)
        return json.dumps(out, ensure_ascii=False)


_configured = False


def configure():
    """Install JSON handlers on the 'rightorder' logger. Idempotent."""
    global _configured
    if _configured:
        return
    level = getattr(logging, os.environ.get('RIGHT_ORDER_LOG_LEVEL', 'INFO').upper(), logging.INFO)
    logger = logging.getLogger('rightorder')
    logger.setLevel(level)
    logger.propagate = False
    fmt = JsonFormatter()
    stream = logging.StreamHandler(sys.stderr)
    stream.setFormatter(fmt)
    logger.addHandler(stream)
    path = os.environ.get('RIGHT_ORDER_LOG_FILE', '').strip()
    if path:
        try:
            fileh = logging.handlers.RotatingFileHandler(path, maxBytes=2_000_000, backupCount=3, encoding='utf-8')
            fileh.setFormatter(fmt)
            logger.addHandler(fileh)
        except OSError as e:
            logger.warning('log.file_unavailable', extra={'error': type(e).__name__})
    _configured = True


def get_logger(name='rightorder'):
    return logging.getLogger('rightorder' if name == 'rightorder' else 'rightorder.' + name)


def ai_error(logger, msg, *, actionable, suggestion, severity_reason, **data):
    """Log an ERROR with the AI-parseable triage fields, plus safe structured data."""
    logger.error(msg, extra={'actionable': actionable, 'suggestion': suggestion,
                             'severity_reason': severity_reason, **data})
