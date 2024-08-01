from app.utils.langchain_utils.llms import OpenAILLM
from app.utils.langchain_utils.prompts import WelcomeMessagePrompt
from app.utils.aws_utils.dynamodb import DynamoDBClient
from app.utils.user_information import UserCreditReport
from app.config import AWS, AIADVISOR
from app.utils.log import ai_advisor_logger
import json


class AdvisorWelcomeMessage:
    def __init__(self) -> None:
        self.welcome_message_prompt_creator  =WelcomeMessagePrompt()
        self.openai_llm = OpenAILLM()
        self.dynamodb_client = DynamoDBClient(table_name=AWS.DYNAMODB.CHAT_HISTORY_TABLE_NAME)
        self.user_information_fetcher = UserCreditReport() 


    def create_welcome_message(
        self,
        user_id: str,
        credit_report_s3_key: str,
        previous_welcome_message: str = None,
    ):
        
        user_information_dict = json.loads(self.user_information_fetcher.get_user_information(credit_report_s3_key=credit_report_s3_key))
        user_details = f"""personal_information": {json.dumps(user_information_dict["personal_information"])},""".replace("{", ",").replace("}", ",")

        chat_history = self.dynamodb_client.get_data(user_id=user_id)
        if chat_history:
            ai_advisor_logger.info(
                "----- chat history present and so, creating a welcome message for the returning user -----"
            )
            current_interaction_count = "Returning User, current interaction count greater than 1."
        else:
            ai_advisor_logger.info(
                "----- chat history not present. creating a new welcome message for the user -----"
            )
            current_interaction_count = 1 #Since no chat history is available, the user hasnt interacted with the advisor yet and so current_interaction_count is 1

        welcome_message_prompt = self.welcome_message_prompt_creator.create_welcome_message_prompt(
            previous_welcome_message=previous_welcome_message,
            user_details=user_details,
            chat_number=current_interaction_count
        )
        welcome_message, updated_tokens_dict = self.openai_llm.query_from_openai(
            prompt=welcome_message_prompt, 
            temperature_openai_query=AIADVISOR.TEMPERATURE_WELCOME_SECTION, 
            tokens_dict={}
        )
        ai_advisor_logger.debug(f"----- Welcome Message:: {welcome_message} -----")
        ai_advisor_logger.debug(updated_tokens_dict)

        return welcome_message


if __name__ == "__main__":
    obj = AdvisorWelcomeMessage()
    user_id = "38571ce6-a527-4c7d-8f18-7f56a42eb9e9"
    # user_id = "test-user-id"
    # previous_welcome_message = """**Great News!**

    # Hello Johnny, your hard work is paying off—your credit score has improved since your last visit. How can we capitalize on this positive trend? With your AIIDPRO membership, you have access to deeper insights into homeownership, auto loans, and more!"""
    previous_welcome_message = None
    credit_report_s3_key = "credit-reports/38571ce6-a527-4c7d-8f18-7f56a42eb9e9/IdentityIQ/1719544155379.0144_report.json"
    obj.create_welcome_message(user_id=user_id, credit_report_s3_key=credit_report_s3_key, previous_welcome_message=previous_welcome_message)



