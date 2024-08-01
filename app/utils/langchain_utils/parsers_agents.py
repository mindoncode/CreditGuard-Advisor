from langchain.agents import create_json_agent
from langchain_community.agent_toolkits import JsonToolkit
from langchain_community.tools.json.tool import JsonSpec
from app.utils.langchain_utils.llms import OpenAILLM
from app.config import OPENAICONFIG
from langchain_community.callbacks.manager import get_openai_callback
from app.utils.log import ai_advisor_logger
from app.utils.langchain_utils.count_tokens import CountLLMTokens
from app.utils.langchain_utils.prompts import WelcomeMessagePrompt, CreditReportToolPrompt
from retry import retry


class JsonParserAgent:

    def __init__(
        self, 
        temperature_json_parser_agent: float,
        gpt_model: str = OPENAICONFIG.GPT4_O_MODEL
    ) -> None:

        self.openai_llm_obj = OpenAILLM()
        self.tokens_counter = CountLLMTokens()
        self.temperature_json_parser_agent = temperature_json_parser_agent
        self.gpt_model = gpt_model

    @retry(
        tries=3
    )
    def execute_json_parser_agent(
        self, 
        prompt: str, 
        data_dict: dict,
        verbose: bool = True,
        max_tokens: int = 3000,
    ):
        """This function is used when we provide a JSON object to an LLM to analyze as an input in order to avoid any parsing errors due to {} brackets in the JSON object"""
        # Create JsonSpec and JsonToolkit
        json_spec = JsonSpec(dict_=data_dict, max_value_length=50000)
        json_toolkit = JsonToolkit(spec=json_spec)

        # Create JSON agent with OpenAI LLM
        json_agent_executor = create_json_agent(
            llm=self.openai_llm_obj.get_openai_llm(
                temperature_openai_query=self.temperature_json_parser_agent,
                gpt_model=self.gpt_model,
                max_tokens=max_tokens
            ),
            toolkit=json_toolkit,
            verbose=verbose,
            handle_parsing_errors=True,
        )
        with get_openai_callback() as cb:
            # Ask a question about the JSON data
            response = json_agent_executor.run(prompt)
            tokens_dict = {
                "completion_tokens": cb.completion_tokens,
                "prompt_tokens": cb.prompt_tokens,
                "total_tokens": cb.total_tokens,
            }
            ai_advisor_logger.info(
                f"----- Tokens used by json parser agent: {tokens_dict} -----"
            )
        return response, tokens_dict


class WelcomeMessageAgent(JsonParserAgent):
    def __init__(self, temperature_json_parser_agent: float, gpt_model: str = OPENAICONFIG.GPT4_O_MODEL) -> None:
        super().__init__(temperature_json_parser_agent, gpt_model)

        self.welcome_prompt_generator = WelcomeMessagePrompt()

    def create_welcome_section(
        self, 
        chat_number: int,
        user_information: dict,
        tokens_dict: dict
    ):
        prompt_template = self.welcome_prompt_generator.create_welcome_message_prompt(chat_number=chat_number)
        
        welcome_section, welcome_section_tokens = self.execute_json_parser_agent(
            prompt=prompt_template.to_string(),
            data_dict=user_information,
        )
        updated_tokens_dict = self.tokens_counter.count_openai_tokens(
            response_tokens_dict=welcome_section_tokens, 
            complete_tokens_dict=tokens_dict
        )
        return welcome_section, updated_tokens_dict


class CreditReportToolAgent(JsonParserAgent):
    def __init__(self, temperature_json_parser_agent: float, gpt_model: str = OPENAICONFIG.GPT4_O_MODEL) -> None:
        super().__init__(temperature_json_parser_agent, gpt_model)

        self.credit_report_tool_prompt_generator = CreditReportToolPrompt()

    def extract_credit_report_data(
        self, 
        query: str,
        user_information: dict,
        tokens_dict: dict
    ):
        prompt_template = self.credit_report_tool_prompt_generator.create_credit_report_tool_prompt(query=query)
        
        extracted_credit_report_data, credit_report_tokens = self.execute_json_parser_agent(
            prompt=prompt_template.to_string(),
            data_dict=user_information,
        )
        updated_tokens_dict = self.tokens_counter.count_openai_tokens(
            response_tokens_dict=credit_report_tokens, 
            complete_tokens_dict=tokens_dict
        )
        return extracted_credit_report_data, updated_tokens_dict



if __name__ == "__main__":
    import json
    obj = JsonParserAgent(temperature_json_parser_agent=0.5)
    with open("./others/filtered_credit_report.json", "r", encoding="utf-8") as f:
        data = json.load(f)

    prompt = """You are provided with the credit report data of a user. Your task is to create me a python code to extract these data from the user credit report (if available): 
<Data to Extract>
Credit Score Trends:

Current credit score
Previous credit score(s) for trend analysis
Account Status:

New accounts (opened since the last report)
Accounts in collections
Recently closed accounts
Credit Inquiries:

Recent hard inquiries (e.g., from loan or credit card applications)
Credit Utilization:

Current utilization rate
Changes in utilization rate since the last report
Payment History:

Late payments
On-time payments
Public Records:

Bankruptcies
Liens
Judgments
Disputes:

Recent successful disputes
Pending disputes
Credit Mix:

Types of credit accounts (e.g., mortgage, auto loan, credit cards)
Changes in the mix of credit accounts
</Data to Extract>

Kindly provide me a python code that will help me extract the above relevant data from the user credit report json object.
"""
    welcome_section, updated_tokens_dict = obj.execute_json_parser_agent(
        prompt=prompt,
        data_dict=data,
        verbose=True,
        max_tokens=4000
        
    )
    print(welcome_section)
    print(updated_tokens_dict)

"""The credit report data includes the following sections and details:
1. Public Information: (Unable to retrieve detailed structure, possibly contains public records or legal notices)
2. Inquiries: Detailed records of credit inquiries by various creditors, including the creditor's name, type of business, date of inquiry, and reporting credit bureau.
3. Summary: Credit summaries for three bureaus (TransUnion, Experian, Equifax) with details on total accounts, open accounts, closed accounts, delinquencies, derogatory marks, collections, balances, payments, public records, and recent inquiries.
4. Account History: Details about various accounts under different financial institutions, suggesting comprehensive account status or transaction history.
{'completion_tokens': 807, 'prompt_token"""




