import os
from dotenv import load_dotenv

load_dotenv()


class QDRANTVECTORDBCONFIG:
    HUGGINGFACE_EMBEDDINGS = "sentence-transformers/all-mpnet-base-v2"
    VECTORDB_LOCAL_STORAGE_PATH = "./app/resources/"
    IN_MEMORY_STORAGE = ":memory:"
    ON_DISK_STORAGE = "on-disk"


class AWS:
    REGION = os.getenv("AWS_REGION")

    class KENDRA:
        CREDIT_ASSISTANT_SOURCES_INDEX = os.getenv("KENDRA_CREDIT_ASSISTANT_SOURCES_INDEX")
        WEB_URLS_DATA_SOURCE_ID = os.getenv("KENDRA_WEB_URLS_DATA_SOURCE_ID")
        GURU_BOOKS_DATA_SOURCE_ID = os.getenv("KENDRA_GURU_BOOKS_DATA_SOURCE_ID")
        NERD_WALLET_SOURCE_ID = os.getenv("KENDRA_NERD_WALLET_SOURCE_ID")
        RELEVANT_RESULTS_TO_RETURN = 10
        PHILOSOPHICAL_RESULTS_TO_RETURN = 5
    
    class S3:
        USER_REPORTS_S3_BUCKET = os.getenv("AWS_S3_REPORT_BUCKET")
        CREDIT_REPORTS_FOLDER = "credit-reports"
        CREDIT_REPORT_S3_KEY = None

    class COGNITO:
        USER_POOL_ID = os.getenv("AWS_COGNITO_USER_POOL_ID")
        APP_CLIENT_ID= os.getenv("AWS_COGNITO_APP_CLIENT_ID")

    class DYNAMODB:
        CHAT_HISTORY_TABLE_NAME = "ai-advisor-chat-history"

    class PARAMETERSTORE:
        VECTORDB_API_KEY_PATH = os.getenv("PARAMETERSTORE_VECTORDB_API_KEY_PATH")
        AGENT_API_KEY_PATH = os.getenv("PARAMETERSTORE_AGENT_API_KEY_PATH")


class OPENAICONFIG:
    GPT4_TURBO_MODEL = "gpt-4-turbo"
    GPT4_O_MODEL = "gpt-4o"
    GPT3_5_MODEL = "gpt-3.5-turbo-16k"
    GPT4 = "gpt-4"
    GPT4_O_MINI = "gpt-4o-mini"


class AIADVISOR:
    TEMPERATURE_ADVISOR_CHATBOT = 0.3
    TEMPERATURE_WELCOME_SECTION = 0.45
    TEMPERATURE_CREDIT_REPORT_EXTRACTOR = 0.45
    TEMPERATURE_VECTORDB_CREDIT_REPORT = 0.35
    AIIDPRO_ADVISOR_SELECTION = 4
    
    class GURUS:
        TEMPERATURE_DAVE_RAMSEY_AGENT = 0.45
        DAVE_RAMSEY_ADVISOR_SELECTION = 1
        DAVE_RAMSEY_AUTHOR = "Dave Ramsey"

        TEMPERATURE_SUZE_ORMAN_AGENT = 0.45
        SUZE_ORMAY_ADVISOR_SELECTION = 2
        SUZE_ORMAN_AUTHOR = "Suze Orman"

        TEMPERATURE_ROBERT_KIYOSAKI_AGENT = 0.45
        ROBERT_KIYOSAKI_ADVISOR_SELECTION = 3
        ROBERT_KIYOSAKI_ADVISOR = "Robert T. Kiyosaki"

        DAVID_M_GREENE_ADVISOR = "David M Greene"

        ROBERT_GREENE_ADVISOR = "Robert Greene"

        BENJAMIN_GRAHAM_ADVISOR = "Benjamin Graham"

        ANTHONY_MATTHEW_ADVISOR = "Anthony Davenport & Matthew Rudy"


class FILES:
    TOKENS_COUNT_FILE = "./app/utils/langchain_utils/tokens_counter.txt"    
    TEMPORARY_CHAT_HISTORY = "./app/others/"


class MEMORY_RETRIEVERS:
    CONVERSATION_MEMORY_NAME = "conversation-buffer-memory"
    VECTORDB_MEMORY_NAME = "vectordb-memory"
    ITERATIONS_TILL_MEMORY_CHANGE = 20
    MEMORY_WINDOW_SIZE = 20


class AGENTCONFIG:
    MEMORY_KEY = "chat_history"


class CREDITREPORTS:
    IDENTITYIQ = "IdentityIQ"
    PRIVACY_GUARD = "privacy-guard"
    SMART_CREDIT = "smart-credit"



