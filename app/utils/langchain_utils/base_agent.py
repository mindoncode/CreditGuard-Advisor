from langchain.agents import AgentExecutor, create_tool_calling_agent
from app.utils.langchain_utils.llms import OpenAILLM
from app.utils.langchain_utils.memory_retrievers import MemoryRetriever
from app.config import AIADVISOR
from app.utils.langchain_utils.count_tokens import CountLLMTokens


# use get_openai_token_cost_for_model to calculate cost


class BaseMultiToolAgent:
    def __init__(self) -> None:
        self.openai_obj = OpenAILLM()
        self.memory_retriever = MemoryRetriever()
        self.tokens_counter = CountLLMTokens()

    def create_agent_executor(
        self, 
        memory, 
        prompt, 
        tools, 
        temperature_multi_tool_agent: float, 
        callbacks: list, 
        verbose: bool = True,
    ):
        llm = self.openai_obj.get_openai_llm(
            temperature_openai_query=temperature_multi_tool_agent, 
            callbacks=callbacks,
        )

        agent = create_tool_calling_agent(
            llm, 
            tools, 
            prompt=prompt
        )

        agent_executor = AgentExecutor(
            agent=agent, 
            tools=tools, 
            memory=memory, 
            verbose=verbose, 
            callbacks=callbacks,
            stream_runnable=False
        )
        return agent_executor

    

if __name__ == "__main__":

    obj = BaseMultiToolAgent()

    # memory = obj.memory_retriever.retrieve_conversation_memory()
    # agent_executor = obj._create_multi_tool_agent(memory=memory)

    # user_input = input("User: ")
    # with get_openai_callback() as cb:
    #     result = agent_executor.invoke({"input": user_input})
    #     chatbot_tokens_dict = {
    #         "completion_tokens": cb.completion_tokens,
    #         "prompt_tokens": cb.prompt_tokens,
    #         "total_tokens": cb.total_tokens,
    #     }
    #     print(result)
    #     print(chatbot_tokens_dict)



