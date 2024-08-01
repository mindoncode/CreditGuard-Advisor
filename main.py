from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from fastapi.security import OAuth2PasswordBearer
from jose import jwt
from dotenv import load_dotenv

from app.utils.langchain_utils.ai_advisor_agent import AIAdvisorAgent
from app.utils.langchain_utils.welcome_message_creator import AdvisorWelcomeMessage
from app.config import MEMORY_RETRIEVERS, AWS, FILES
from app.utils.log import ai_advisor_logger
from app.utils.aws_utils.dynamodb import DynamoDBClient
import json
import os
import requests

load_dotenv()
# Create a FastAPI instance
app = FastAPI()

region = AWS.REGION
user_poop_id = AWS.COGNITO.USER_POOL_ID
app_client_id = AWS.COGNITO.APP_CLIENT_ID

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    user_input: str
    chat_id: str
    credit_report_s3_key: str


class WelcomeMessageRequest(BaseModel):
    credit_report_s3_key: str
    previous_welcome_message: str


async def verify_jwt(token: str):
    keys_url = f"https://cognito-idp.{region}.amazonaws.com/{user_poop_id}/.well-known/jwks.json"
    response = requests.get(keys_url)
    keys = response.json()["keys"]

    unverified_header = jwt.get_unverified_header(token)
    rsa_key = {}

    for key in keys:
        if key["kid"] == unverified_header["kid"]:
            rsa_key = {
                "kty": key["kty"],
                "kid": key["kid"],
                "use": key["use"],
                "n": key["n"],
                "e": key["e"],
            }

    if rsa_key:
        try:
            payload = jwt.decode(
                token, rsa_key, algorithms=["RS256"], audience=app_client_id
            )
            return payload  # Return the payload containing user data
        except jwt.ExpiredSignatureError:
            raise HTTPException(status_code=401, detail="Token has expired")
        except jwt.JWTClaimsError:
            raise HTTPException(status_code=401, detail="Invalid token claims")
        except Exception:
            raise HTTPException(
                status_code=401, detail="Unable to parse authentication token"
            )
    else:
        raise HTTPException(status_code=401, detail="Unable to find appropriate key")


async def get_current_user(token: str = Depends(oauth2_scheme)):
    return await verify_jwt(token)


@app.post("/chat", dependencies=[Depends(get_current_user)])
async def chat(request: ChatRequest, user: dict = Depends(get_current_user)):
    user_id = user.get("sub")
    response = get_single_chat_response(
        user_id=user_id,
        chat_id=request.chat_id,
        user_input=request.user_input,
        credit_report_s3_key=request.credit_report_s3_key,
    )
    return {"data": response}


@app.get("/getChats", dependencies=[Depends(get_current_user)])
async def get_chats(user: dict = Depends(get_current_user)):
    chat_db = DynamoDBClient(table_name=AWS.DYNAMODB.CHAT_HISTORY_TABLE_NAME)
    chat_history = chat_db.get_chat_history(user["sub"])
    return {"data": chat_history}


@app.post("/getWelcomeMessage", dependencies=[Depends(get_current_user)])
async def get_welcome_message(request: WelcomeMessageRequest, user: dict = Depends(get_current_user)):
    user_id = user["sub"]
    welcome_message_creator = AdvisorWelcomeMessage()
    welcome_message = welcome_message_creator.create_welcome_message(
        user_id=user_id,
        credit_report_s3_key=request.credit_report_s3_key,
        previous_welcome_message=request.previous_welcome_message
    )   
    return {"data": welcome_message}


def get_single_chat_response(
    user_id: str,
    user_input: str,
    chat_id: str,
    credit_report_s3_key: str,
    tokens_dict: dict = {},
    verbose: bool = True,
):
    AWS.S3.CREDIT_REPORT_S3_KEY = credit_report_s3_key
    ai_advisor_agent = AIAdvisorAgent(credit_report_s3_key=credit_report_s3_key)

    chat_history_filepath = os.path.join(
        FILES.TEMPORARY_CHAT_HISTORY, f"{user_id}_{chat_id}.json"
    )
    if os.path.exists(chat_history_filepath):
        ai_advisor_logger.info(
            "----- Chat history present locally, utilizing that -----"
        )
        memory = ai_advisor_agent.memory_initialization
        window_memory = ai_advisor_agent.window_memory_initialization
        with open(chat_history_filepath, "r", encoding="utf-8") as f:
            chat_history_list = json.load(f)
        for chat in chat_history_list:
            memory.save_context(
                {"input": chat["input"]}, {"response": chat["response"]}
            )
            window_memory.save_context(
                {"input": chat["input"]}, {"response": chat["response"]}
            )
    else:
        ai_advisor_logger.info("----- Reading chat history from DynamoDB -----")
        memory, chat_history_list = (
            ai_advisor_agent.dynamodb_memory_client.retrieve_and_save_dynamodb_memory(
                user_id=user_id,
                chat_id=chat_id,
                memory=ai_advisor_agent.memory_initialization,
            )
        )
        window_memory, chat_history_list = (
            ai_advisor_agent.dynamodb_memory_client.retrieve_and_save_dynamodb_memory(
                user_id=user_id,
                chat_id=chat_id,
                memory=ai_advisor_agent.window_memory_initialization,
            )
        )

    if len(chat_history_list) < MEMORY_RETRIEVERS.ITERATIONS_TILL_MEMORY_CHANGE:
        ai_advisor_logger.info("----- Using complete buffer memory -----")
        memory_to_use = memory
    else:
        ai_advisor_logger.info("----- Use window buffer memory -----")
        memory_to_use = window_memory

    response, updated_chat_history_list = ai_advisor_agent.get_response_from_agent(
        memory=memory_to_use,
        user_id=user_id,
        user_input=user_input,
        chat_history_list=chat_history_list,
        chat_id=chat_id,
        verbose=verbose,
        updated_tokens_dict=tokens_dict,
    )
    with open(chat_history_filepath, "w+", encoding="utf-8") as f:
        json.dump(updated_chat_history_list, f, indent=2)
    return response


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="info")
