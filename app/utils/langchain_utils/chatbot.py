



from utils.log import ai_advisor_logger
from config import OPENAICONFIG, AIADVISOR
from langchain_openai import ChatOpenAI
from langchain.prompts import PromptTemplate
from utils.aws_utils.parameter_store import OpenAIAPIKey
from langchain.chains import ConversationChain
from langchain_openai import ChatOpenAI
from langchain.callbacks import get_openai_callback
from utils.langchain_utils.memory_retrievers import MemoryRetriever
from utils.langchain_utils.llms import OpenAILLM
from utils.langchain_utils.count_tokens import CountLLMTokens


class CreateChatBot:

    def __init__(self) -> None:
        self.openai_obj = OpenAILLM()
        self.memory_retriever = MemoryRetriever()
        self.tokens_counter = CountLLMTokens()  # Create an instance of CountLLMTokens

    def _get_chatbot_prompt(self):
        _DEFAULT_TEMPLATE = """You are an expert in AWS services and tools, especially the ones dealing with AI, RAG, and chatbots development. You have the complete knowledge about the AWS python SDK of all these services.

        You are to chat with the user and help them in whatever query they have regarding AWS setups.

        Relevant pieces of previous conversation:
        {history}

        Current conversation:
        Human: {input}
        AI:"""

        PROMPT = PromptTemplate(
            input_variables=["history", "input"], template=_DEFAULT_TEMPLATE
        )
        return PROMPT

    def create_chatbot(self, iteration_till_vectordb_memory: int = 10):
        
        llm = self.openai_obj.get_openai_llm(
            temperature_openai_query=AIADVISOR.TEMPERATURE_ADVISOR_CHATBOT,
            gpt_model=OPENAICONFIG.GPT4_O_MODEL
        )
        vectordb_memory = self.memory_retriever.retrieve_vectordb_memory(k_obj=5)
        memory = self.memory_retriever.retrieve_conversation_memory()

        PROMPT = self._get_chatbot_prompt()
        conversation = ConversationChain(
            llm=llm,
            prompt=PROMPT,
            memory=memory,
            verbose=True
        )
        conversation_vectordb_memory = ConversationChain(
            llm=llm,
            prompt=PROMPT,
            memory=vectordb_memory,
            verbose=True
        )

        total_tokens_dict = {}
        chat_iteration = 0
        updated_tokens_dict = total_tokens_dict
        while True:
            chat_iteration += 1
            if chat_iteration < iteration_till_vectordb_memory:
                with get_openai_callback() as cb:
                    user_input = input()
                    response = conversation.predict(input=user_input)
                    print("\n" + response)
                    print("=" * 100)
                    chatbot_tokens_dict = {
                        "completion_tokens": cb.completion_tokens,
                        "prompt_tokens": cb.prompt_tokens,
                        "total_tokens": cb.total_tokens,
                    }
                    updated_tokens_dict = self.tokens_counter.count_openai_tokens(
                        response_tokens_dict=chatbot_tokens_dict,
                        complete_tokens_dict=updated_tokens_dict
                    )
                    print("=" * 100)
                    print(f"total token: {updated_tokens_dict}")
                    print("-" * 100)
                    vectordb_memory.save_context(
                        {"input": user_input},
                        {"response": response}
                    )
            else:
                ai_advisor_logger.warning("now using vectordb for memory")
                with get_openai_callback() as cb:
                    user_input = input()
                    response = conversation_vectordb_memory.predict(input=user_input)
                    print("\n" + response)
                    chatbot_tokens_dict = {
                        "completion_tokens": cb.completion_tokens,
                        "prompt_tokens": cb.prompt_tokens,
                        "total_tokens": cb.total_tokens,
                    }
                    updated_tokens_dict = self.tokens_counter.count_openai_tokens(
                        response_tokens_dict=chatbot_tokens_dict,
                        complete_tokens_dict=updated_tokens_dict
                    )
                    print("=" * 100)
                    print(f"total token: {updated_tokens_dict}")
                    print("-" * 100)



if __name__ == "__main__":
    obj = CreateChatBot()

    obj.create_chatbot(iteration_till_vectordb_memory=3)




