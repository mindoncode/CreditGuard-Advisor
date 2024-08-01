from app.utils.aws_utils.amazon_kendra.kendra_indexes import CreditAssistantSourcesIndex
from langchain.agents import tool
from app.config import AIADVISOR, AWS, QDRANTVECTORDBCONFIG, OPENAICONFIG
from app.utils.user_information import VectorDBUserCreditReport
from app.utils.langchain_utils.token_callbacks import TokenCostProcess
from langchain.tools.base import BaseTool
from app.utils.langchain_utils.parsers_agents import CreditReportToolAgent
from app.utils.langchain_utils.vectordb import QDrantVectorDB
from app.utils.langchain_utils.prompts import CreditReportToolPrompt
from app.utils.langchain_utils.llms import OpenAILLM
from langchain.prompts import ChatPromptTemplate, SystemMessagePromptTemplate, HumanMessagePromptTemplate
import sympy as sp
from app.utils.log import ai_advisor_logger
import json


openai_llm = OpenAILLM()
token_cost_process = TokenCostProcess()

credit_report_tool_agent = CreditReportToolAgent(temperature_json_parser_agent=AIADVISOR.TEMPERATURE_CREDIT_REPORT_EXTRACTOR)

vectordb_obj = QDrantVectorDB()
user_credit_report_fetcher = VectorDBUserCreditReport()

user_credit_report_vectordb = user_credit_report_fetcher.store_credit_report_in_vectordb(credit_report_s3_key=AWS.S3.CREDIT_REPORT_S3_KEY)

# vectordb = vectordb_obj.select_vectordb(
#     collection_name="credit-report-tool-documents",
#     vectordb_disk_location="./others/",
#     vectordb_storage=QDRANTVECTORDBCONFIG.ON_DISK_STORAGE
# )


def filter_relevant_info(info_list):
    filtered_info = []
    for item in info_list:
        filtered_item = {
            # "document_title": item.get("document_title"),
            # "s3_Genre": next((attr["Value"]["StringValue"] for attr in item["document_attributes"] if attr["Key"] == "s3_Genre"), None),
            "ScoreConfidence": item.get("score", {}).get("ScoreConfidence"),
            "content": item.get("content")
        }
        filtered_info.append(filtered_item)
    return {
        "relevant_information": filtered_info
    }


class RelevantSourcesTool(BaseTool):
    name = "Relevant_Sources_Tool"
    description = """
    Use this tool to get the most relevant information from numerous web sources on financial matters.
    
    Input:
    - query: Only the query to search from the sources
    """

    def _run(self, query: str) -> dict:
        """Run the tool."""
        credit_assistant_index = CreditAssistantSourcesIndex()
        
        data =  json.loads(credit_assistant_index.query_from_kendra(
            query_text=query, 
            # data_source_id=[AWS.KENDRA.WEB_URLS_DATA_SOURCE_ID, AWS.KENDRA.NERD_WALLET_SOURCE_ID]
            )
        )
        filtered_results = [
            {
                "document_title": info["document_title"],
                "document_url": info["document_uri"],
                "content": info["content"],
                "ScoreConfidence": info["score"]["ScoreConfidence"]
            }
            for info in data["relevant_information"]
        ]

        filtered_results_string = json.dumps(filtered_results, indent=2)
        filtered_results_string = filtered_results_string.replace("{", ",").replace("}", ",")

        ai_advisor_logger.debug(
            f"----- Data returned from relevant sources tool:\n{filtered_results_string} -----"
        )

        messages = [
            SystemMessagePromptTemplate.from_template(
                """You are an expert in all financial matters and matters related to credit reports and finacial situations, etc."""
            ),
            SystemMessagePromptTemplate.from_template(
                f"""You are provided with relevant pieces of information from multiple sources on the user's query: {query} and your task is to extract ALL the relevant information, no matter big or small, including all specifics, statisitcs, numbers, facts, etc from the data you get from
            the sources. Only provide the extracted data and do not mention any source from where the data was provided from. This data will basically be used afterwards in providing the user a comprehensive and personalized advice to their queries.
            """
            ),
            HumanMessagePromptTemplate.from_template(
                f"""Here is the data returned from the sources: 
            {filtered_results_string}
        """
            )
        ]
        prompt = ChatPromptTemplate.from_messages(messages).format_prompt()
        relevant_information, tokens = openai_llm.query_from_openai(
            prompt=prompt,
            temperature_openai_query=0.5,
            gpt_model=OPENAICONFIG.GPT4_O_MODEL,
            max_tokens=1500,
            tokens_dict={}
        )
        return relevant_information

        # return json.dumps(filtered_results, indent=2)

    async def _arun(self, query: str) -> dict:
        """Run the tool asynchronously."""
        return self._run(query=query)


@tool
def math_tool(operation: str, expression: str):
    """Evaluates mathematical expressions using SymPy. Supported operations: arithmetic, algebra, calculus, trigonometry, symbolic."""
    try:
        if operation == 'arithmetic':
            result = sp.sympify(expression)
        elif operation == 'algebra':
            if 'simplify' in expression:
                result = sp.simplify(sp.sympify(expression.split('simplify')[1]))
            elif 'solve' in expression:
                eq = expression.split('solve')[1]
                result = sp.solve(sp.sympify(eq))
            else:
                result = "Unsupported algebra operation"
        elif operation == 'calculus':
            if 'diff' in expression:
                result = sp.diff(sp.sympify(expression.split('diff')[1]))
            elif 'integrate' in expression:
                result = sp.integrate(sp.sympify(expression.split('integrate')[1]))
            else:
                result = "Unsupported calculus operation"
        elif operation == 'trigonometry':
            result = sp.sympify(expression)
        elif operation == 'symbolic':
            result = sp.sympify(expression)
        else:
            result = "Unsupported operation"
        
        return str(result)
    except Exception as e:
        return str(e)


@tool
def dave_ramsey_sources_tool(query: str) -> dict:
        """
        Use this tool to get the most relevant information from Dave Ramsey's books.
        """
        credit_assistant_index = CreditAssistantSourcesIndex()
        return credit_assistant_index.query_from_kendra(query_text=query, author_filter=AIADVISOR.GURUS.DAVE_RAMSEY_AUTHOR)


@tool
def suze_orman_sources_tool(query: str) -> dict:
    """
    Use this tool to get the most relevant information from Suze Ormans's books.
    """
    credit_assistant_index = CreditAssistantSourcesIndex()
    return credit_assistant_index.query_from_kendra(query_text=query, author_filter=AIADVISOR.GURUS.SUZE_ORMAN_AUTHOR)


@tool
def robert_kiyosaki_sources_tool(query: str) -> dict:
    """
    Use this tool to get the most relevant information from Robert T. Kiyosaki's books.
    """ 
    credit_assistant_index = CreditAssistantSourcesIndex()
    return credit_assistant_index.query_from_kendra(query_text=query, author_filter=AIADVISOR.GURUS.ROBERT_KIYOSAKI_ADVISOR)


@tool
def david_m_greene_sources_tool(query: str) -> dict:
    """
    Use this tool to get the most relevant information from David M. Greene books.
    """ 
    credit_assistant_index = CreditAssistantSourcesIndex()
    return credit_assistant_index.query_from_kendra(query_text=query, author_filter=AIADVISOR.GURUS.DAVID_M_GREENE_ADVISOR)


@tool
def robert_greene_sources_tool(query: str) -> dict:
    """
    Use this tool to get the most relevant information from Robert Greene books.
    """ 
    credit_assistant_index = CreditAssistantSourcesIndex()
    return credit_assistant_index.query_from_kendra(query_text=query, author_filter=AIADVISOR.GURUS.ROBERT_GREENE_ADVISOR)


@tool
def philosophical_sources_tool(query: str) -> dict:
    """
    Use this tool to get the most relevant information from philosophical sources (must be used alongside 'Relevant_Sources_Tool')
    """ 
    credit_assistant_index = CreditAssistantSourcesIndex()
    returned_data_string =  credit_assistant_index.query_from_kendra(
        query_text=query, 
        author_filter=AIADVISOR.GURUS.ROBERT_GREENE_ADVISOR,
        results_to_retrieve=AWS.KENDRA.PHILOSOPHICAL_RESULTS_TO_RETURN
    )
    returned_data = json.loads(returned_data_string)
    filtered_data = filter_relevant_info(info_list=returned_data["relevant_information"])
    return json.dumps(filtered_data, indent=2)


@tool
def benjamin_graham_sources_tool(query: str) -> dict:
    """
    Use this tool to get the most relevant information from Benjamin Graham books.
    """ 
    credit_assistant_index = CreditAssistantSourcesIndex()
    return credit_assistant_index.query_from_kendra(query_text=query, author_filter=AIADVISOR.GURUS.BENJAMIN_GRAHAM_ADVISOR)


@tool
def anthony_davenport_sources_tool(query: str) -> dict:
    """
    Use this tool to get the most relevant information from Anthony Davenport & Matthew Rudy books.
    """ 
    credit_assistant_index = CreditAssistantSourcesIndex()
    return credit_assistant_index.query_from_kendra(query_text=query, author_filter=AIADVISOR.GURUS.ANTHONY_MATTHEW_ADVISOR)


@tool
def get_user_credit_report(query: str):
    """
    Use this tool to get the data from the user's credit report.
    Input:
        The input to this tool must be the relevant information which is needed to be exctract from the users' credit report
    """
    credit_report_tool_prompt_creator = CreditReportToolPrompt()
    prompt_template = credit_report_tool_prompt_creator.create_credit_report_tool_prompt(query=query)
    extracted_credit_report_data, updated_tokens_dict= vectordb_obj.query_from_vectordb(
        prompt=prompt_template.to_string(),
        vectordb=user_credit_report_vectordb,
        tokens_dict={},
        chain_type="map_reduce"
    )   

    return extracted_credit_report_data, updated_tokens_dict



if __name__ == "__main__":
    import json
    obj = RelevantSourcesTool()

    result = obj._run(query="mortgage loans for credit scores of 584 to 619")
    # obj = RelevantSourcesTool()
    # obj._run(user_query_with_context="Snow ball effects for credit management")

    # data = philosophical_sources_tool(query="User credit scores and open debts")
    print(result)


