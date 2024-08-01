from langchain.callbacks.base import BaseCallbackHandler
import tiktoken
from typing import Any
import os
from app.config import FILES, OPENAICONFIG
from langchain.callbacks.base import AsyncCallbackHandler
from langchain.schema import LLMResult
from typing import Any, Dict, List
import tiktoken


# class MyCustomTokenHandler(BaseCallbackHandler):
#     def __init__(self):
#         self.token_count_file = FILES.TOKENS_COUNT_FILE
#         self.num_tokens = 0
#         self.response_string = 0
#         self.load_token_counts()

#     def load_token_counts(self):
#         if os.path.exists(self.token_count_file):
#             with open(self.token_count_file, "r") as f:
#                 try:
#                     self.num_tokens = int(f.readline().strip())
#                     self.response_string = int(f.readline().strip())
#                 except ValueError:
#                     self.num_tokens = 0
#                     self.response_string = 0

#     def save_token_counts(self):
#         with open(self.token_count_file, "w") as f:
#             f.write(str(self.num_tokens) + "\n")
#             f.write(str(self.response_string) + "\n")

#     def on_llm_start(
#         self,
#         serialized: dict[str, Any],
#         prompts: list[str],
#         **kwargs: Any,
#     ) -> None:
#         encoding = tiktoken.get_encoding("cl100k_base")
#         prompts_string = ''.join(prompts)
#         self.num_tokens += len(encoding.encode(prompts_string))
#         print("NUM TOKENS: ", self.num_tokens)

#     def on_llm_end(self, response, **kwargs: Any) -> None:
#         """Run when chain ends running."""
#         text_response = response.generations.text
#         encoding = tiktoken.get_encoding("cl100k_base")
#         self.response_string += len(encoding.encode(text_response))
#         print("NUM TOKENS RESPONSE: ", self.response_string)
#         self.save_token_counts()


MODEL_COST_PER_1K_TOKENS = {
    OPENAICONFIG.GPT4_TURBO_MODEL: 0.01,
    OPENAICONFIG.GPT4_O_MODEL: 0.005,
    "gpt-4": 0.03,
    "gpt-4-0314": 0.03,
    "gpt-4-completion": 0.06,
    "gpt-4-0314-completion": 0.06,
    "gpt-4-32k": 0.06,
    "gpt-4-32k-0314": 0.06,
    "gpt-4-32k-completion": 0.12,
    "gpt-4-32k-0314-completion": 0.12,
    "gpt-3.5-turbo": 0.002,
    "gpt-3.5-turbo-0301": 0.002,
    "text-ada-001": 0.0004,
    "ada": 0.0004,
    "text-babbage-001": 0.0005,
    "babbage": 0.0005,
    "text-curie-001": 0.002,
    "curie": 0.002,
    "text-davinci-003": 0.02,
    "text-davinci-002": 0.02,
    "code-davinci-002": 0.02,
}

class TokenCostProcess:
    total_tokens: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    successful_requests: int = 0

    def sum_prompt_tokens( self, tokens: int ):
      self.prompt_tokens = self.prompt_tokens + tokens
      self.total_tokens = self.total_tokens + tokens

    def sum_completion_tokens( self, tokens: int ):
      self.completion_tokens = self.completion_tokens + tokens
      self.total_tokens = self.total_tokens + tokens

    def sum_successful_requests( self, requests: int ):
      self.successful_requests = self.successful_requests + requests

    def get_openai_total_cost_for_model( self, model: str ) -> float:
       return MODEL_COST_PER_1K_TOKENS[model] * self.total_tokens / 1000
    
    def get_cost_summary(self, model:str) -> str:
        cost = self.get_openai_total_cost_for_model(model)

        return (
            f"Tokens Used: {self.total_tokens}\n"
            f"\tPrompt Tokens: {self.prompt_tokens}\n"
            f"\tCompletion Tokens: {self.completion_tokens}\n"
            f"Successful Requests: {self.successful_requests}\n"
            f"Total Cost (USD): {cost}"
        )

class MyCustomTokenHandler(BaseCallbackHandler):
    model: str = OPENAICONFIG.GPT4_O_MODEL
    socketprint = None
    websocketaction: str = "appendtext"
    token_cost_process: TokenCostProcess

    def __init__( self, model, token_cost_process ):
       self.model = model
       self.token_cost_process = token_cost_process

    def on_llm_start( self, serialized: Dict[str, Any], prompts: List[str], **kwargs: Any) -> None:
       encoding = tiktoken.encoding_for_model( self.model )

       if self.token_cost_process == None: return

       for prompt in prompts:
          self.token_cost_process.sum_prompt_tokens( len(encoding.encode(prompt)) )

    async def on_llm_new_token(self, token: str, **kwargs) -> None:
      print( token )

      self.token_cost_process.sum_completion_tokens( 1 )

    def on_llm_end(self, response: LLMResult, **kwargs: Any) -> None:
      self.token_cost_process.sum_successful_requests( 1 )



