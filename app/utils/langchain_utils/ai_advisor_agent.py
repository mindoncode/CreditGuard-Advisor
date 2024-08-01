import json
from langchain_community.callbacks import get_openai_callback
from app.utils.langchain_utils.tools import (
    RelevantSourcesTool, 
    math_tool,
    dave_ramsey_sources_tool, 
    suze_orman_sources_tool,
    robert_kiyosaki_sources_tool,
    get_user_credit_report,
    robert_greene_sources_tool,
    anthony_davenport_sources_tool,
    benjamin_graham_sources_tool,
    philosophical_sources_tool
)
from app.config import MEMORY_RETRIEVERS, AIADVISOR, OPENAICONFIG, AWS
from app.utils.log import ai_advisor_logger
from app.utils.langchain_utils.prompts import ( 
    AIAdvisorPrompt,
    DaveRamseyPrompt,
    SuzeOrmanPrompt,
    RobertKiyosakiPrompt
)
from app.utils.langchain_utils.parsers_agents import WelcomeMessageAgent
from app.utils.langchain_utils.base_agent import BaseMultiToolAgent
from app.utils.langchain_utils.token_callbacks import MyCustomTokenHandler, TokenCostProcess
from app.utils.user_information import UserCreditReport
from app.utils.langchain_utils.count_tokens import CountLLMTokens
from app.utils.aws_utils.dynamodb import DynamoDBClient, RetrieveDynamoDBMemory
from datetime import datetime
from retry import retry


class AIAdvisorAgent(BaseMultiToolAgent):
    def __init__(self, credit_report_s3_key: str) -> None:
        super().__init__()
        self.welcome_section_creator = WelcomeMessageAgent(temperature_json_parser_agent=AIADVISOR.TEMPERATURE_WELCOME_SECTION)
        self.user_information_parser = UserCreditReport()
        self.user_information = self.user_information_parser.get_user_information(credit_report_s3_key)
        self.token_cost_process = TokenCostProcess()
        self.tokens_counter = CountLLMTokens()
        self.dynamodb_client = DynamoDBClient(table_name=AWS.DYNAMODB.CHAT_HISTORY_TABLE_NAME)
        self.dynamodb_memory_client = RetrieveDynamoDBMemory(table_name=AWS.DYNAMODB.CHAT_HISTORY_TABLE_NAME)

        self.memory_initialization = self.memory_retriever.retrieve_conversation_memory()
        self.window_memory_initialization = self.memory_retriever.retrieve_conversation_window_memory(window_size=MEMORY_RETRIEVERS.MEMORY_WINDOW_SIZE)
        
    def select_advisor(self):
        advisor_selection = {
            "Dave Ramsey": AIADVISOR.GURUS.DAVE_RAMSEY_ADVISOR_SELECTION,
            "Suze Orman": AIADVISOR.GURUS.SUZE_ORMAY_ADVISOR_SELECTION,
            "Robert T. Kiyosaki": AIADVISOR.GURUS.ROBERT_KIYOSAKI_ADVISOR_SELECTION,
            "No Preference": AIADVISOR.AIIDPRO_ADVISOR_SELECTION
        }
        
        print("Please select an advisor from the following options:")
        for advisor, number in advisor_selection.items():
            print(f"{number}. {advisor}")
        
        user_input = input("Enter the number corresponding to your selection: ")

        # Ensure the user input is valid
        try:
            selection_number = int(user_input)
            if selection_number in advisor_selection.values():
                for advisor, number in advisor_selection.items():
                    if number == selection_number:
                        return selection_number
            else:
                print("Invalid selection. Please enter a number corresponding to one of the options.")
                return self.select_advisor()
        except ValueError:
            print("Invalid input. Please enter a number.")
            return self.select_advisor()
        
    def _get_all_tools(self):
        return [
            RelevantSourcesTool(),
            math_tool,
            philosophical_sources_tool,
            get_user_credit_report,
            dave_ramsey_sources_tool, 
            suze_orman_sources_tool,
            robert_kiyosaki_sources_tool,
            robert_greene_sources_tool,
            anthony_davenport_sources_tool,
            benjamin_graham_sources_tool,
        ]

    def _create_agent_prompt(
        self, 
        # agent_selection: int
    ):
        tools = self._get_all_tools()
        user_information = self.user_information
        user_name = self.user_information_parser.get_user_name_from_credit_report(credit_report=json.loads(user_information))
        prompt_kwargs = {
            "tools": tools,
            "user_information": user_information,
            "user_name": user_name
        }
        # _advisor_selection_prompts = {
        #     AIADVISOR.GURUS.DAVE_RAMSEY_ADVISOR_SELECTION: DaveRamseyPrompt(**prompt_kwargs),
        #     AIADVISOR.GURUS.SUZE_ORMAY_ADVISOR_SELECTION: SuzeOrmanPrompt(**prompt_kwargs),
        #     AIADVISOR.GURUS.ROBERT_KIYOSAKI_ADVISOR_SELECTION: RobertKiyosakiPrompt(**prompt_kwargs),
        #     AIADVISOR.AIIDPRO_ADVISOR_SELECTION: AIAdvisorPrompt(**prompt_kwargs)
        # }
        # _ai_advisor_prompt_generator = _advisor_selection_prompts[agent_selection]
        prompt = AIAdvisorPrompt(**prompt_kwargs).create_advisor_prompt()

        return prompt
    
    @retry(
        tries=3,
        delay=2
    )
    def get_response_from_agent(
        self,
        memory,
        user_input: str,
        chat_history_list: list,
        user_id: str,
        chat_id: str,
        updated_tokens_dict: dict = {},
        verbose: bool = True
    ) -> str:
        self.agent_executor = self.create_agent_executor(
            memory=memory,
            prompt=self._create_agent_prompt(),
            tools=self._get_all_tools(),
            temperature_multi_tool_agent=AIADVISOR.TEMPERATURE_ADVISOR_CHATBOT,
            callbacks=[MyCustomTokenHandler(OPENAICONFIG.GPT4_O_MODEL, self.token_cost_process)],
            verbose=verbose
        )
        with get_openai_callback() as cb:
            result = self.agent_executor.invoke({"input": user_input})
            response_tokens_dict = {
                "completion_tokens": cb.completion_tokens,
                "prompt_tokens": cb.prompt_tokens,
                "total_tokens": cb.total_tokens,
            }
            updated_tokens_dict = self.tokens_counter.count_openai_tokens(
                response_tokens_dict=response_tokens_dict,
                complete_tokens_dict=updated_tokens_dict
            )
            ai_advisor_logger.info(updated_tokens_dict)
            
        response = result["output"]
        ai_advisor_logger.debug(
            f"Assistant: {response}"
        )
        ai_advisor_logger.info("="*100)

        chat_history_list.append(
            {
                "input": user_input,
                "response": response
            } 
        )
        chat_history = [
            {
                "input": user_input,
                "response": response
            } 
        ]
        self.dynamodb_client.upload_data(
            user_id=user_id,
            chat_id=chat_id,
            chat_history=chat_history
        )
        return response, chat_history_list

    def run_agent(
        self, 
        user_id = "test-user-id",
        verbose: bool = True, 
        tokens_dict: dict = {}, 
        chat_number: int = 1,
    ):
        chat_id = datetime.now().isoformat()
        agent_selection = self.select_advisor()
        memory = self.memory_retriever.retrieve_conversation_memory()
        agent_executor = self.create_agent_executor(
            memory=memory,
            prompt=self._create_agent_prompt(agent_selection=agent_selection),
            tools=self._get_all_tools(),
            temperature_multi_tool_agent=AIADVISOR.TEMPERATURE_ADVISOR_CHATBOT,
            callbacks=[MyCustomTokenHandler(OPENAICONFIG.GPT4_O_MODEL, self.token_cost_process)],
            verbose=verbose
        )

        window_memory = self.memory_retriever.retrieve_conversation_window_memory(window_size=MEMORY_RETRIEVERS.MEMORY_WINDOW_SIZE)
        agent_executor_window_memory = self.create_agent_executor(
            memory=window_memory,
            prompt=self._create_agent_prompt(agent_selection=agent_selection),
            tools=self._get_all_tools(),
            temperature_multi_tool_agent=AIADVISOR.TEMPERATURE_ADVISOR_CHATBOT,
            callbacks=[MyCustomTokenHandler(OPENAICONFIG.GPT4_O_MODEL, self.token_cost_process)],
            verbose=verbose
        )

        user_information_dict = json.loads(self.user_information)

        welcome_section, updated_tokens_dict = self.welcome_section_creator.create_welcome_section(
            chat_number=chat_number,
            user_information={
                "credit report": {
                    # "summary": user_information_dict["summary"],
                    # "credit_score": user_information_dict["credit_score"],
                    "personal_information": user_information_dict["personal_information"]
                } 
            },
            tokens_dict=tokens_dict
        )
        ai_advisor_logger.debug(
            f"----- Here is the welcome Message:\n{welcome_section} -----"
        )
        print("\nAssistant: " + welcome_section)
        print(updated_tokens_dict)
        print("=" * 100)
        memory.save_context(
                    {"input": ""},
                    {"response": welcome_section}
                )
        window_memory.save_context(
                    {"input": ""},
                    {"response": welcome_section}
                )
        
        chat_iteration = 0
        updated_tokens_dict = tokens_dict
        chat_history_list = []
        while True:
            chat_iteration += 1
            if chat_iteration < MEMORY_RETRIEVERS.ITERATIONS_TILL_MEMORY_CHANGE:
                user_input = input("User: ")
                ai_advisor_logger.debug(
                    f"User: {user_input}"
                )
                ai_advisor_logger.info("-"*100)
                with get_openai_callback() as cb:
                    result = agent_executor.invoke({"input": user_input})
                    response_tokens_dict = {
                        "completion_tokens": cb.completion_tokens,
                        "prompt_tokens": cb.prompt_tokens,
                        "total_tokens": cb.total_tokens,
                    }
                    updated_tokens_dict = self.tokens_counter.count_openai_tokens(
                        response_tokens_dict=response_tokens_dict,
                        complete_tokens_dict=updated_tokens_dict
                    )
                    ai_advisor_logger.info(updated_tokens_dict)
                    
                response = result["output"]
                ai_advisor_logger.debug(
                    f"Assistant: {response}"
                )
                ai_advisor_logger.info("="*100)
        
                window_memory.save_context(
                    {"input": user_input},
                    {"response": response}
                )
                chat_history_list.append(
                    {
                        "input": user_input,
                        "response": response
                    } 
                )
                self.dynamodb_client.upload_data(
                    user_id=user_id,
                    chat_id=chat_id,
                    chat_history=chat_history_list
                )

            else:
                ai_advisor_logger.warning("Now using window memory")
                user_input = input("User: ")
                with get_openai_callback() as cb:
                    
                    result = agent_executor_window_memory.invoke({"input": user_input})
                    response_tokens_dict = {
                        "completion_tokens": cb.completion_tokens,
                        "prompt_tokens": cb.prompt_tokens,
                        "total_tokens": cb.total_tokens,
                    }
                    updated_tokens_dict = self.tokens_counter.count_openai_tokens(
                        response_tokens_dict=response_tokens_dict,
                        complete_tokens_dict=updated_tokens_dict
                    )
                    ai_advisor_logger.info(updated_tokens_dict)
                    chat_history_list.append(
                        {
                            "input": user_input,
                            "response": response
                        } 
                    )
                    self.dynamodb_client.upload_data(
                        user_id=user_id,
                        chat_id=chat_id,
                        chat_history=chat_history_list
                    )
                    
                response = result["output"]
                print("\nAssistant: " + response)
                print("=" * 100)


if __name__ == "__main__":
    obj = AIAdvisorAgent()
    # obj.run_agent()

    user_input = input("User: ")
    ai_advisor_logger.debug(
        f"User: {user_input}"
    )

    # Example data
    user_id = 'test-user-id'
    chat_id = '2024-07-02T14:30:32.760405'

    obj.get_single_chat_response(
        user_id=user_id,
        chat_id=chat_id,
        user_input=user_input
    )

    # print(obj._create_agent_prompt())






