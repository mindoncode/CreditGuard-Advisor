from loguru import logger
import os
import sys

DEV_LOGGER_PATH = "./tmp_logs"
PROD_LOGGER_PATH = "/app/data/logs"

LOGGING_PATH = DEV_LOGGER_PATH
# if os.environ.get("ENV") == "prod":
#     LOGGING_PATH = PROD_LOGGER_PATH
# else:
    # LOGGING_PATH = DEV_LOGGER_PATH


logger.configure(
    handlers=[
        {
            "sink": os.path.join(
                LOGGING_PATH, "ai_advisor_logger", "{time:YYYY-MM-DD-HH-mm-ss}.log"
            ),
            "rotation": "00:00",
            "retention": "3 days",
            "backtrace": True,
            "diagnose": True,
            "filter": lambda record: record["extra"]["logger_name"]
            == "ai_advisor_logger",
        },
        {
            "sink": os.path.join(
                LOGGING_PATH, "test_logger", "{time:YYYY-MM-DD-HH-mm-ss}.log"
            ),
            "rotation": "00:00",
            "retention": "3 days",
            "backtrace": True,
            "diagnose": True,
            "filter": lambda record: record["extra"]["logger_name"]
            == "test_logger",
        },
        {"sink": sys.stdout, "backtrace": True, "diagnose": True},
    ]
)

ai_advisor_logger = logger.bind(logger_name="ai_advisor_logger")
test_logger = logger.bind(logger_name="test_logger")

