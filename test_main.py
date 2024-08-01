from app.utils.langchain_utils.ai_advisor_agent import AIAdvisorAgent
from app.config import MEMORY_RETRIEVERS, AWS, FILES
from app.utils.log import ai_advisor_logger
import json
import os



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

    chat_history_filepath = os.path.join(FILES.TEMPORARY_CHAT_HISTORY, f"{user_id}_{chat_id}.json")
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
                {"input": chat["input"]},
                {"response": chat["response"]}
            )
        for chat in chat_history_list[-MEMORY_RETRIEVERS.ITERATIONS_TILL_MEMORY_CHANGE:]:
            window_memory.save_context(
                {"input": chat["input"]},
                {"response": chat["response"]}
            )
    else:
        ai_advisor_logger.info(
            "----- Reading chat history from DynamoDB -----"
        )
        memory, chat_history_list = ai_advisor_agent.dynamodb_memory_client.retrieve_and_save_dynamodb_memory(
            user_id=user_id,
            chat_id=chat_id,
            memory=ai_advisor_agent.memory_initialization
        )
        window_memory, chat_history_list = ai_advisor_agent.dynamodb_memory_client.retrieve_and_save_dynamodb_memory(
            user_id=user_id,
            chat_id=chat_id,
            memory=ai_advisor_agent.window_memory_initialization
        )

    if len(chat_history_list) < MEMORY_RETRIEVERS.ITERATIONS_TILL_MEMORY_CHANGE:
        ai_advisor_logger.info(
            "----- Using complete buffer memory -----"
        )
        memory_to_use = memory
    else:
        ai_advisor_logger.info(
            "----- Use window buffer memory -----"
        )
        memory_to_use = window_memory
    
    response, updated_chat_history_list = ai_advisor_agent.get_response_from_agent(
        memory=memory_to_use,
        user_id=user_id,
        user_input=user_input,
        chat_history_list=chat_history_list,
        chat_id=chat_id,
        verbose=verbose,
        updated_tokens_dict=tokens_dict
    )
    with open(chat_history_filepath, "w+", encoding="utf-8") as f:
        json.dump(updated_chat_history_list, f, indent=2)
    return response



if __name__ == "__main__":
    # obj.run_agent()

    while True:
        user_input = input("User: ")
        ai_advisor_logger.debug(
            f"User: {user_input}"
        )

        # Example data
        user_id = 'test-user-id-2'
        chat_id = "2024-07-27T14-30-32.760405"
        # chat_id = '2024-07-27T14:30:32.760405'
        chat_id = chat_id.replace(':', '-')
        credit_report_s3_key = "credit-reports/38571ce6-a527-4c7d-8f18-7f56a42eb9e9/IdentityIQ/1719544155379.0144_report.json"

        get_single_chat_response(
            user_id=user_id,
            chat_id=chat_id,
            user_input=user_input,
            credit_report_s3_key=credit_report_s3_key
        )


