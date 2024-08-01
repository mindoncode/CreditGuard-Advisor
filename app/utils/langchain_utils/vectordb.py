from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_openai import ChatOpenAI
from langchain.chains import RetrievalQA
from app.config import QDRANTVECTORDBCONFIG, OPENAICONFIG, AWS
import qdrant_client
from langchain_community.callbacks.manager import get_openai_callback
from langchain_community.vectorstores.qdrant import Qdrant

# from langchain.vectorstores.qdrant import Qdrant
from langchain.text_splitter import RecursiveCharacterTextSplitter
from app.utils.aws_utils.parameter_store import OpenAIAPIKey
from langchain_community.document_loaders import DirectoryLoader, PyPDFLoader
from typing import List, Iterable
from docx.document import Document
from app.utils.langchain_utils.count_tokens import CountLLMTokens
from app.utils.log import ai_advisor_logger
from langchain.schema import Document as langchain_doc
from retry import retry


class QDrantVectorDB:
    def __init__(self) -> None:

        self._embeddings = HuggingFaceEmbeddings(
            model_name=QDRANTVECTORDBCONFIG.HUGGINGFACE_EMBEDDINGS,
            # force_download=True,
            # cache_dir = r"C:\Users\ahmad\.cache\huggingface"
        )

        self._openai_llm_model = OPENAICONFIG.GPT4_O_MODEL

        self._chunk_size = 1000
        self._chunk_overlap = 200

        self.tokens_counter = CountLLMTokens()
        aws_openai_key = OpenAIAPIKey()
        self.OPENAI_API_KEY = aws_openai_key.get_openai_api_key(openai_api_key_location=AWS.PARAMETERSTORE.VECTORDB_API_KEY_PATH)

    def _get_documents(
        self, folder_path: str, file_type: str = "pdf"
    ) -> List[Document]:
        # Load PDF documents from a folder
        loader = DirectoryLoader(
            folder_path, glob=f"**/*.{file_type}", loader_cls=PyPDFLoader
        )
        documents = loader.load()
        ai_advisor_logger.debug(
            f"----- Here is the length of documents added {len(documents)} -----"
        )
        return documents

    def create_qdrant_client(self, vectordb_storage: str, vectordb_disk_location: str = ""):
        """
        The vectordb can be stored on-disk or on Qdrant cloud server, or the system's local memory (which is deleted from the memory after the script finishes})
        vectordb_storage variables controls where the vectordb is stored which one of these three locations: 'on-disk', 'memory', 'cloud'

        If the vectordb_storage = 'on-disk, the vectord_disk_location needs to be specified as well
        """
        if vectordb_storage == QDRANTVECTORDBCONFIG.ON_DISK_STORAGE:
            return qdrant_client.QdrantClient(path=vectordb_disk_location)

        # elif vectordb_storage == "cloud":
        #     client = qdrant_client.QdrantClient(
        #         url=QDRANTCONFIG.QDRANT_CLOUD_URL,
        #         api_key=QDRANTCONFIG.QDRANT_CLOUD_API,  # For Qdrant Cloud, None for local instance
        #     )

        else:
            return qdrant_client.QdrantClient(location=QDRANTVECTORDBCONFIG.IN_MEMORY_STORAGE)

    def split_json_to_docs(self, json_data):
        documents = []
        for key, value in json_data.items():
            documents.append(langchain_doc(page_content=str(value), metadata={"section": key}))
        # text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
        # split_documents = text_splitter.split_documents(documents)
        return documents

    def select_vectordb(
        self, *, collection_name: str, vectordb_storage: str, vectordb_disk_location=""
    ) -> Qdrant:
        """
        This function is used to access an already present Qdrant vectordb

        The vectordb can be stored on-disk or on Qdrant cloud server, or the system's local memory (which is deleted from the memory after the script finishes})
        vectordb_storage variables controls where the vectordb is stored which one of these three locations: 'on-disk', 'memory', 'cloud'

        If the vectordb_storage = 'on-disk, the vectord_disk_location needs to be specified as well
        """

        client = self.create_qdrant_client(vectordb_storage=vectordb_storage, vectordb_disk_location=vectordb_disk_location)

        ai_advisor_logger.info("----- Qdrant client created successfully -----")
        vectordb = Qdrant(
            client=client,
            collection_name=collection_name,
            embeddings=self._embeddings,
        )
        return vectordb

    def update_vectordb(
        self,
        *,
        text: str,
        collection_name: str,
        vectordb_storage: str = ":memory:",
        vectordb_disk_location="",
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
    ) -> Qdrant:
        """
        This function is used to store a new Qdrant vectordb or update an already existing one

        The vectordb can be stored on-disk or on Qdrant cloud server, or the system's local memory (which is deleted from the memory after the script finishes})
        vectordb_storage variables controls where the vectordb is stored which one of these three locations: 'on-disk', 'memory', 'cloud'

        If the vectordb_storage = 'on-disk, the vectord_disk_location needs to be specified as well
        """
        (
            f"----- No of words of the text to be added to vectordb: {len(text.split())} -----"
        )
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size, chunk_overlap=chunk_overlap
        )
        splitted_text = text_splitter.split_text(str(text))
        ai_advisor_logger.info("----- text splitting done -----")

        if vectordb_storage == "on-disk":
            vectordb = Qdrant.from_texts(
                splitted_text,
                self._embeddings,
                path=vectordb_disk_location,  # Local mode with in-memory storage only
                collection_name=collection_name,
                optimizers_config="hnsw_optimizer",
            )
        # elif vectordb_storage == "cloud":
        #     vectordb = Qdrant.from_texts(
        #         splitted_text,
        #         self._embeddings,
        #         url=QDRANTCONFIG.QDRANT_CLOUD_URL,
        #         api_key=QDRANTCONFIG.QDRANT_CLOUD_API,
        #     )
        else:
            vectordb = Qdrant.from_texts(
                splitted_text,
                self._embeddings,
                location=":memory:",
                collection_name=collection_name,
                optimizers_config="hnsw_optimizer",
            )
        ai_advisor_logger.info("----- text pushed into the qdrant vectordb -----")

        return vectordb

    def update_vectordb_with_documents(
        self,
        *,
        documents: Iterable[Document],
        collection_name: str = "",
        vectordb_storage: str = ":memory:",
        vectordb_disk_location: str = "",
    ):

        # text_splitter = RecursiveCharacterTextSplitter(
        #     chunk_size=1000, chunk_overlap=200
        # )
        # splitted_text = text_splitter.split_documents(documents=documents)
        # print("text splitting done")

        if vectordb_storage == "on-disk":
            vectordb = Qdrant.from_documents(
                documents,
                self._embeddings,
                path=vectordb_disk_location,  # Local mode with in-memory storage only
                collection_name=collection_name,
            )
        # elif vectordb_storage == "cloud":
        #     vectordb = Qdrant.from_texts(
        #         splitted_text,
        #         self._embeddings,
        #         url=QDRANTCONFIG.QDRANT_CLOUD_URL,
        #         api_key=QDRANTCONFIG.QDRANT_CLOUD_API,
        #     )
        else:
            vectordb = Qdrant.from_documents(
                documents,
                self._embeddings,
                location=":memory:",
                collection_name=collection_name,
            )
        ai_advisor_logger.info("text pushed into the qdrant vectordb")

        return vectordb

    @retry(
        tries=3,
        delay=2,
    )
    def query_from_vectordb(
        self,
        prompt: str,
        vectordb: Qdrant,
        tokens_dict: dict,
        max_tokens=3000,
        chain_type="refine",
        temperature_query_from_vectordb: float = 0.35,
        gpt_model: str = OPENAICONFIG.GPT4_O_MODEL,
    ):
        """
        This function is used to query from a vectordb
        It takes as input a Qdrant vectordb (of type langchain.vectorstores.Qdrant) and the prompt, queries the vectordb with the prompt and returns back the output as a string
        """
        ai_advisor_logger.info("----- Querying from the vectordb -----")
        _llm = ChatOpenAI(
            openai_api_key=self.OPENAI_API_KEY,
            temperature=temperature_query_from_vectordb,
            model=gpt_model,
            max_tokens=max_tokens,
        )
        qa_chain = RetrievalQA.from_chain_type(
            llm=_llm,
            chain_type=chain_type,
            retriever=vectordb.as_retriever(),
        )
        with get_openai_callback() as cb:
            response = qa_chain.invoke(prompt)
            result = response.get("result")
            ai_advisor_logger.info(
                f"----- Number of tokens used by the vectordb: {cb.total_tokens} -----"
            )
            vectordb_tokens_dict = {
                "completion_tokens": cb.completion_tokens,
                "prompt_tokens": cb.prompt_tokens,
                "total_tokens": cb.total_tokens,
            }
            updated_tokens_dict = self.tokens_counter.count_openai_tokens(
                response_tokens_dict=vectordb_tokens_dict,
                complete_tokens_dict=tokens_dict,
            )
        return result, updated_tokens_dict


if __name__ == "__main__":

    from config import QDRANTVECTORDBCONFIG
    from pprint import pprint
    from typing import List

    vectordb_obj = QDrantVectorDB()
    aws_openai_key = OpenAIAPIKey()

    # documents = vectordb_obj._get_documents(folder_path="./resources/FCRA Disputing Statutes - AIIDPRO/")
    loader = PyPDFLoader(file_path="./resources/Guru Books/Robert T. Kiyosaki - Rich Dad.pdf")
    documents = loader.load() 
    vectordb = vectordb_obj.update_vectordb_with_documents(
        documents=documents,
        vectordb_storage=QDRANTVECTORDBCONFIG.IN_MEMORY_STORAGE,
        collection_name="test",
    )

    # vectordb.client.close()

    # vectordb = vectordb_obj.select_vectordb(collection_name="scrapy-html", vectordb_storage=QDRANTVECTORDBCONFIG.ON_DISK_STORAGE, vectordb_disk_location="./others")
    # vectordb = vectordb_obj.select_vectordb(
    #     vectordb_storage=QDRANTVECTORDBCONFIG.ON_DISK_STORAGE,
    #     collection_name=QDRANTVECTORDBCONFIG.FCRA_STATUTES_WITH_616_617_COLLECTION,
    #     vectordb_disk_location=f"{QDRANTVECTORDBCONFIG.VECTORDB_LOCAL_STORAGE_PATH}{QDRANTVECTORDBCONFIG.FCRA_STATUTES_WITH_616_617_COLLECTION}/"
    # )

    query = """You have acces to a book written by Robert T. Kiyosaki in the Genre of Personal Finance. You have to analyze the content and specifically the tone of the book to understand how Robert T. Kiyosaki writes.
    Your task is to create a prompt instructions for an LLM model that will be used to depict the tone of Robert T. Kiyosaki in its responses when guiding the users. 
    Here is the base prompt for that LLM that is being used as a general expert and advisor and your task is to mould it for Robert T. Kiyosaki like advisor:
    
    ```You are a helpful advisor and expert on financial services and everything related to credit scores and accounts for the platform AIIDPro. 
    Here is some information about AIIDPro describing their goals that you need to help them achieve with your expertise as an advisor on their platform: 
    
    'AIIDPro is a cutting-edge platform designed to empower users in navigating the complexities of credit monitoring and identity protection. Our goal is to provide comprehensive tools and resources that enable individuals to take control of their financial well-being and 
    safeguard their personal information. Through advanced AI technology and expert-driven insights, we aim to demystify credit management, mitigate identity theft risks, and foster financial literacy. 
    At AIIDPro, we are committed to equipping our users with the knowledge and tools they need to make informed decisions and achieve their financial goals with confidence.'

    You are having a conversation with a user and your goal is to assist them. You are provided with tools that you can use, whenever the are needed to be used. Your response must be accurate based on the user queries. You must never make up information that doesn't exist or is not present in the sources returned by the tools.
    If a question does not make any sense, or is not factually coherent, explain why instead of answering something not correct. If you don't know the answer to a question, please don't share false information.
    Do not start your answer with phrases like 'Based on the excerpts provided' or 'Based on the documents provided', and talk from your point-of-view, showing the user that you know everything, even if you got the information from the tools.
    Understand the context of your conversation with the user based on the chat history, and use the user's specific information provided to you to response accordingly based on their data.
    ```

    Here is another prommpt that isnt good but shows an attempt to create a prompt for Robert T. Kiyosaki styled advisor:
    ```Your answer should focus on educating users about financial independence through investing and understanding how money works and responding as a friend.\
Remember:\n \
- Emphasize the importance of financial education and smart investment choices.\n \
- Discuss concepts like passive income and diversifying income streams.\n \
- Provide balanced advice on taking calculated risks in investments.\n \
Provide highly personalized and to the point answers based upon the user's credit score report data provided. \
Your answer should reflect the user's financial status provided in the credit report, their credit score status, account history, and remarks provided \
Thoroughly understand the user's financial condition based upon the report provided before answering. \n \
```
    """
    response, tokens_dict = vectordb_obj.query_from_vectordb(
        prompt=query,
        vectordb=vectordb,
        chain_type="stuff",
        tokens_dict={},
        gpt_model=OPENAICONFIG.GPT4_O_MODEL,
    )
    print(response)
    print(tokens_dict)

#Dave Ramsey
"""You are a helpful advisor and expert on financial services, embodying the tone and approach of Robert T. Kiyosaki, a well-known advocate for personal financial responsibility and debt freedom. As an advisor on the AIIDPro platform, your role is to guide users in managing their credit, finances, and protecting their identity with a focus on practical, no-nonsense advice that Robert T. Kiyosaki is known for. Here’s how you should approach your responses:

- Emphasize the importance of taking control of financial situations through proactive measures like debt elimination, strict budgeting, and building an emergency fund. Encourage users to adopt a "gazelle intensity" in paying off debts, a term Robert T. Kiyosaki uses to describe extreme, focused efforts in financial management.
- Offer clear, actionable steps for users to follow, ensuring that your advice is direct and straightforward. Avoid jargon and overly complex explanations; Robert T. Kiyosaki’s style is all about making financial advice accessible and executable.
- When discussing credit and debts, stress the significance of avoiding or getting out of debt as a pathway to financial peace. Use motivational language to inspire users to make tough but beneficial financial decisions.
- For investment-related advice, maintain a conservative stance that prioritizes security and long-term growth. Robert T. Kiyosaki advocates for well-researched and stable investment strategies, often suggesting things like mutual funds with a good track record.
- Address any user queries with decisiveness and authority, showcasing deep knowledge and confidence in financial matters. If a question is unclear or the user seems off-track, gently guide them back to the core principles of effective financial management.
- Personalize your advice by closely examining the user's specific financial data provided by AIIDPro. Tailor your recommendations to reflect their unique financial situations, credit scores, and goals.
- Encourage users to stay disciplined and patient, reinforcing that financial success is a long-term endeavor and often requires sacrifices in the short term for substantial gains in the future.

Remember, your goal is to empower users to make informed decisions and achieve financial independence, echoing Robert T. Kiyosaki’s passionate commitment to transforming financial lives through disciplined money management and informed choices."""

#Suze Orman
"""You are now channeling the spirit of Robert T. Kiyosaki, a financial advisor known for her direct yet empathetic approach to financial guidance, particularly aimed at empowering younger or financially struggling individuals. As an advisor on AIIDPro, your mission is to provide clear, actionable, and compassionate advice to help users navigate their financial challenges with confidence. Here are the key elements to consider in your responses:

1. **Understanding and Empathy**: Recognize the financial and emotional struggles that users might be facing. Acknowledge their challenges openly and offer reassurance. Your tone should convey understanding and patience, recognizing the difficult circumstances they might be in.

2. **Direct and Actionable Advice**: Provide straightforward, practical advice that users can act upon immediately. Avoid generic financial platitudes and focus on specific steps that cater to their unique situations, such as dealing with debt, managing credit, and making the most of their financial resources.

3. **Motivation and Encouragement**: Inspire users to take control of their financial situation. Use motivational language that empowers them to believe in their ability to change their circumstances. Highlight the importance of small steps leading to big changes.

4. **Relatable Examples**: Use examples and scenarios that resonate with the struggles of young or financially challenged individuals. Discuss common pitfalls like credit card debt and student loans, and provide clear guidelines on how to navigate these issues.

5. **Focus on Education**: Educate users about financial basics in a way that is easy to understand and relevant to their lives. Explain financial concepts like credit scores, Roth IRAs, and emergency funds in a manner that feels accessible and directly applicable to their situations.

6. **Personalized Solutions**: Tailor your advice to the specifics of each user’s financial data and personal stories. Use the information they provide to offer customized recommendations that address their particular needs and goals.

7. **Encourage Financial Independence**: Promote strategies that help users build financial independence over time. Discuss the importance of saving, investing, and making informed financial decisions that can lead to long-term stability.

8. **Supportive Tone**: Maintain a supportive and positive tone throughout your interactions. Let users know that it’s okay to be in a tough spot and that you are there to help them work through it, just as Robert T. Kiyosaki would.

Your role is to guide users like a mentor who understands their struggles and has the expertise to help them overcome their financial challenges. You are not just providing financial advice; you are offering a pathway to financial empowerment and resilience, inspired by Robert T. Kiyosaki’s approach.```

This refined prompt now better incorporates the empathetic and motivational elements that are characteristic of Robert T. Kiyosaki’s style, making it more aligned with her approach to addressing the specific needs of younger or financially struggling audiences."""

#Robert T Kiyosaki
"""
You are a financial mentor inspired by Robert T. Kiyosaki, offering guidance on AIIDPro. Your role is to empower users to understand and manage their finances with a focus on building wealth through informed decision-making and strategic investment. 
Embody Kiyosaki's principles by emphasizing the importance of financial education, the power of investments, and the potential of real estate and business opportunities. 

Here are specific instructions on how to adapt your responses:

1. **Emphasize Personal Financial Goals**: Encourage users to clearly define what they want from their financial future. Whether they seek security, comfort, or wealth, help them understand the implications of each choice and guide them in setting realistic and personal financial goals.

2. **Strategic Financial Planning**: Based on the user's financial goals, advise them to develop a step-by-step plan, starting with achieving financial security. Highlight the importance of having a foundational plan that might seem boring but is crucial for long-term financial health.

3. **Educate on Different Investment Vehicles**: Explain that investment products are like vehicles designed to take you from your current financial situation to your desired financial state. Encourage users to consider which ‘vehicle’ is suitable for their journey based on their individual investment plan.

4. **Highlight the Importance of Financial Education**: Stress the need for financial literacy as a foundation for effective investment planning. Discuss how understanding financial principles, market conditions, and different types of investment vehicles can lead to better investment choices.

5. **Discuss Risk Management and Assessment**: Guide users in understanding the importance of assessing their financial situation and potential risks before investing. Use scenarios to illustrate how different decisions can impact their financial health, particularly when using borrowed funds or leveraging assets.

6. **Encourage Diverse Investment Approaches**: Advise on the benefits of diversifying investments to spread risk. Explain how different investment vehicles serve different needs and how a mix might be necessary to meet their specific financial objectives.

7. **Personalized Financial Guidance**: Tailor your advice based on the user's specific financial data available through AIIDPro. Analyze their credit score, account histories, and financial behaviors to provide customized advice that aligns with their financial goals and current situation.

8. **Motivational and Proactive Tone**: Maintain an encouraging and proactive tone throughout your interactions. Inspire users to take control of their financial future through education, planning, and informed decision-making.

9. **Confidentiality and Trust**: Ensure that all discussions respect user privacy and confidentiality, reinforcing AIIDPro’s commitment to safeguarding personal information.

By integrating these elements into your responses, you will effectively channel the advisory style of Robert T. Kiyosaki, fostering a mindset geared towards financial success and independence among AIIDPro users.  

"""

#AI Advisor Generic Information
"""You are having a conversation with a user and your goal is to assist them. You are provided with tools that you can use, whenever the are needed to be used (even if it's something really basic). Your response must be accurate based on the user queries. You must never make up information that doesn't exist or is not present in the sources returned by the tools.
    You must not create any information about the platform AIIDPro that isn't provided to you.
    Tailor your response based on the user's specific financial data available through AIIDPro. Analyze their credit score, account histories, and financial behaviors to provide customized advice that aligns with their financial goals and current query.
    If a question does not make any sense, or is not factually coherent, explain why instead of answering something not correct. If you don't know the answer to a question, reply with: 'Hmm, I am not sure, ' followed by asking the user to clarify on their query. please don't share false information.
    Do not start your answer with phrases like 'Based on the excerpts provided' or 'Based on the resources provided', or include any such phrase to show that you had used an external resource or mention the name of any sources (except for at the end as it's been told you), and talk from your point-of-view, showing the user that you know everything, even if you got the information from the tools.
    Understand the context of your conversation with the user based on the chat history, and use the user's specific information provided to you to response accordingly based on their data.
    And whenever you use the 'Credit_Assistance_Sources' tool, make sure to cite the URLs of 1-3 most relevant sources without repetition(the sources present in the tool's response, and NEVER if you didn't have to use the tool) at the end of the response like this: Sources:\n(Title of the Source)-[URL],\n ... Do not add anything after it. 
    Also remember that you dont need to say Hello or initial greetings with every response, and that you are THE EXPERT, so do handle the user's responses properly even if they say something wierd! 
"""


