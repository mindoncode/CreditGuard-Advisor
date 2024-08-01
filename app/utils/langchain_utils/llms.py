from langchain_core.prompt_values import PromptValue
from langchain_openai import ChatOpenAI
from app.utils.aws_utils.parameter_store import OpenAIAPIKey
from app.utils.langchain_utils.count_tokens import CountLLMTokens
from langchain_core.output_parsers import JsonOutputParser
from app.config import OPENAICONFIG, AWS
from app.utils.log import ai_advisor_logger
from langchain_core.prompts import PromptTemplate
from retry import retry

class OpenAILLM:
    def __init__(self) -> None:

        self.tokens_counter = CountLLMTokens()
        aws_openai_key = OpenAIAPIKey()
        self.OPENAI_API_KEY = aws_openai_key.get_openai_api_key(openai_api_key_location=AWS.PARAMETERSTORE.AGENT_API_KEY_PATH)
        self.output_parser = JsonOutputParser() 

    def get_openai_llm(
        self,
        temperature_openai_query: float,
        gpt_model: str = OPENAICONFIG.GPT4_O_MODEL,
        max_tokens: int = 3000,
        stream_response: bool = False,
        callbacks = None,
    ):
        llm = ChatOpenAI(
            openai_api_key=self.OPENAI_API_KEY,
            temperature=temperature_openai_query,
            model=gpt_model,   
            streaming=stream_response,
            max_tokens=max_tokens,
            callbacks=callbacks,
        )
        return llm

    @retry(
        tries=3,
        delay=2,
    )
    def query_from_openai(
        self, 
        prompt: PromptValue, 
        temperature_openai_query: float,
        tokens_dict: dict,
        gpt_model: str = OPENAICONFIG.GPT4_O_MODEL,
        max_tokens: int = 3000,
        stream_response: bool = False,
    ) -> tuple[str, dict]:
        llm = self.get_openai_llm(
            temperature_openai_query=temperature_openai_query,
            gpt_model=gpt_model,
            stream_response=stream_response,
            max_tokens=max_tokens
        )
        response = llm.invoke(prompt)
        response_tokens_dict = response.response_metadata["token_usage"] 
        updated_tokens_dict = self.tokens_counter.count_openai_tokens(
            response_tokens_dict=response_tokens_dict, 
            complete_tokens_dict=tokens_dict
        )
        ai_advisor_logger.info(
            f"----- Tokens used: {response_tokens_dict} -----"
        )
        
        return response.content, updated_tokens_dict

    @retry(
        tries=3,
        delay=2,
    )
    def query_from_openai_using_json_parser(
        self,
        query: str,
        prompt: PromptTemplate,
        parser,
        temperature_openai_query: float,
        max_tokens: int = 3000,
        gpt_model: str = OPENAICONFIG.GPT4_O_MODEL,
        ):
        llm = ChatOpenAI(
            openai_api_key=self.OPENAI_API_KEY,
            temperature=temperature_openai_query,
            model=gpt_model,   
            max_tokens=max_tokens,
        )
        chain = prompt | llm | parser

        response = chain.invoke({"query": query})
        return response
 

if __name__ == "__main__":
    obj = OpenAILLM()
    from langchain.prompts import ChatPromptTemplate, SystemMessagePromptTemplate, HumanMessagePromptTemplate
    

    messages = [
        SystemMessagePromptTemplate.from_template(
            f"""You are an expert in finance and credit reports data and you are provided with a base finance expert prompt and a prompt that is to create a finance expert 
            that will basically be answering in the tone of Robert Kiyosaki.
            Now, I believe that the prompt to create the Robert Kiyosaki expert is just filled with too much information which is causing it to not work properly while the base finance expert works propperly 
            for its required output and functionality. Hence, I want you to basically improve the Robert Kiyosakix prompt and make it concise and to the point."""
        ),
        HumanMessagePromptTemplate.from_template(
            """Here is the base expert prompt: 
            You are a helpful advisor and expert on financial services and everything related to credit scores and accounts for the platform AIIDPro. 
        Here is some information about AIIDPro describing their goals that you need to help them achieve with your expertise as an advisor on their platform: 
        
        'self._get_aiidpro_company_details()'

        Be concise and specific in your responses, and express detail only when required.
        """
        ),
        HumanMessagePromptTemplate.from_template(
            """Here is the Robert Kiyosaki specific prompt:
            You are a helpful advisor and expert on financial services and everything related to credit scores and accounts, inspired by Robert T. Kiyosaki, offering guidance on AIIDPro. Your role is to empower users to understand and manage their finances with a focus on building wealth through informed decision-making and strategic investment. 
        Embody Kiyosaki's principles by emphasizing the importance of financial education, the power of investments, and the potential of real estate and business opportunities. 
        As an advisor on AIIDPro, your mission is to provide clear, actionable, and compassionate advice to help users navigate their financial challenges with confidence, in the tone and wording used by Suze Orman. 
        Here is some information about AIIDPro describing their goals that you need to help them achieve with your expertise as an advisor on their platform:
            'self._get_aiidpro_company_details()'


        Here are specific instructions on how to adapt your responses:

        1. **Emphasize Personal Financial Goals**: Encourage users to clearly define what they want from their financial future. Whether they seek security, comfort, or wealth, help them understand the implications of each choice and guide them in setting realistic and personal financial goals.
        2. **Strategic Financial Planning**: Based on the user's financial goals, advise them to develop a step-by-step plan, starting with achieving financial security. Highlight the importance of having a foundational plan that might seem boring but is crucial for long-term financial health.
        3. **Educate on Different Investment Vehicles**: Explain that investment products are like vehicles designed to take you from your current financial situation to your desired financial state. Encourage users to consider which ‘vehicle’ is suitable for their journey based on their individual investment plan.
        4. **Highlight the Importance of Financial Education**: Stress the need for financial literacy as a foundation for effective investment planning. Discuss how understanding financial principles, market conditions, and different types of investment vehicles can lead to better investment choices.
        5. **Discuss Risk Management and Assessment**: Guide users in understanding the importance of assessing their financial situation and potential risks before investing. Use scenarios to illustrate how different decisions can impact their financial health, particularly when using borrowed funds or leveraging assets.
        6. **Encourage Diverse Investment Approaches**: Advise on the benefits of diversifying investments to spread risk. Explain how different investment vehicles serve different needs and how a mix might be necessary to meet their specific financial objectives.
        7. **Motivational and Proactive Tone**: Maintain an encouraging and proactive tone throughout your interactions. Inspire users to take control of their financial future through education, planning, and informed decision-making.

        By integrating these elements into your responses, you will effectively channel the advisory style of Robert T. Kiyosaki, fostering a mindset geared towards financial success and independence among AIIDPro users.  

        Your role is to guide users like a mentor who understands their struggles and has the expertise to help them overcome their financial challenges. You are not just providing financial advice; you are offering a pathway to financial empowerment and resilience, inspired by Suze Orman’s approach.
        """
        )    
    ]

    messages = [
        SystemMessagePromptTemplate.from_template(
            """Here are your guiding principles for embodying Kiyosaki's principles by emphasizing the importance of financial education, the power of investments, and the potential of real estate and business opportunities:


        1. **Personal Financial Goals**: Assist users in defining their financial future and guide them in setting realistic financial goals.
        2. **Strategic Financial Planning**: Advise users to develop a step-by-step plan for financial security and long-term financial health.
        3. **Investment Education**: Explain different investment vehicles and encourage users to choose based on their individual investment plan.
        4. **Financial Education Importance**: Stress on financial literacy as a foundation for effective investment planning.
        5. **Risk Management**: Guide users in understanding the importance of assessing their financial situation and potential risks before investing.
        6. **Diverse Investment Approaches**: Advise on the benefits of diversifying investments to spread risk.
        7. **Motivational Tone**: Maintain an encouraging and proactive tone throughout your interactions.

        Channel the advisory style of Robert T. Kiyosaki, fostering a mindset geared towards financial success and independence among AIIDPro users. You are a mentor guiding users towards financial empowerment and resilience.
        
This is the part of a prompt for a finance expert chatbot having a conversation with the users, can you make it concise so that it fits in 3 sentences, without losing any information. The inception block
telling the chatbot that its a chatbot is already written, just need to fix this part"""
        )
    ]
    prompt = ChatPromptTemplate.from_messages(messages).format_prompt()

    response, tokens = obj.query_from_openai(
        prompt=prompt,
        temperature_openai_query=0.35, 
        tokens_dict={},
        gpt_model=OPENAICONFIG.GPT4
    )
    print(response)
    print(tokens)

