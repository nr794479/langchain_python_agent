from loguru import logger
import sys
import os

def setup_logging():

    os.makedirs("logs", exist_ok=True)

    logger.remove()

    # Console logs
    logger.add(
        sys.stdout,
        format="{time:YYYY-MM-DD HH:mm:ss} | {level} | trace={extra[trace_id]} span={extra[span_id]} | {message}",
        level="DEBUG"
    )

    # Rotating file logs
    logger.add(
        "logs/app.log",
        rotation="1 day",
        retention="14 days",
        compression="zip",
        level="DEBUG",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level} | trace={extra[trace_id]} span={extra[span_id]} | {message}",
    )
