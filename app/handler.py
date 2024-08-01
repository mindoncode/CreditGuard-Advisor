
from fastapi import FastAPI
from pydantic import BaseModel
from utils.log import ai_advisor_logger
from app.main import get_single_chat_response


app = FastAPI()


class AIAdvisorChatBody(BaseModel):
    credit_report_s3_key: str
    chat_id: str
    user_input: str



@app.post("/chat")
async def chat_with_advisor(body: AIAdvisorChatBody, header: dict) -> dict:
    """
    The user id will be passed in the header as the user key
        header -> {'x-user-key' : user_id}
    """

    credit_report_s3_key = body.credit_report_s3_key
    chat_id = body.chat_id
    user_input = body.user_input

    user_id = header["x-user-key"]

    response = get_single_chat_response(
        user_id=user_id,
        chat_id=chat_id,
        user_input=user_input,
        credit_report_s3_key=credit_report_s3_key
    )
    return {
        "chat_id": chat_id,
        "response": response
    }








"""
app/handler.py file with FastAPI
following endpoints to be implemented
POST - /chat for doing chat with advisor. (sent x-user-key header for user_id)
body: { credit_report_s3_key, chat_id, user_input } (reportS3Key is to sent first time only when chat_id is null) (chat_id can be null; in that case, create new chat_id and return in response)
return: { chat_id, response }
GET - /list-chats for listing previous conversations (sent x-user-key header for user_id) (this is to be stored in a separate dynamodb table as user-chats)
return: { [ { chat_id, title, created_at } ] }
POST - /load-chat for loading chat history of a conversation into the advisor (sent x-user-key header for user_id)
body: { chat_id, reportS3Key }
return success 200
GET - /chat for retrieving a chat conversation history (sent x-user-key header for user_id)
query param: chat_id
return complete conversation history of chat_id"""
