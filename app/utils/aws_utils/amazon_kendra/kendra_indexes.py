import json
from app.utils.aws_utils.amazon_kendra.kendra_client import KendraClient
from app.utils.aws_utils.amazon_kendra.kendra_parser import KendraParser
from app.config import AWS


class KendraIndexes:
    def __init__(self, index_id: str):
        self.index_id = index_id
        self.client = KendraClient()

    def query_from_kendra(
        self, 
        query_text: str, 
        results_to_retrieve: int = AWS.KENDRA.RELEVANT_RESULTS_TO_RETURN, 
        category_filter: str = None, 
        author_filter: str = None,
        data_source_id: str = None
    ) -> str:
        response = self.client.retrieve_results(
            self.index_id, query_text, results_to_retrieve, category_filter=category_filter, author_filter=author_filter, data_source_id=data_source_id
        )
        if not response:
            return json.dumps({"error": "No response from Kendra"})

        parser = KendraParser()
        results = parser.parse_response(response)
        results_dict = parser.parse_results_to_json(results)
        return json.dumps(results_dict, indent=4)


class CreditAssistantSourcesIndex(KendraIndexes):
    def __init__(self):
        super().__init__(AWS.KENDRA.CREDIT_ASSISTANT_SOURCES_INDEX)

    def return_relevant_index_data(self, query: str, author_filter: str = None, data_source_id: str = None) -> str:
        return self.query_from_kendra(query_text=query, author_filter=author_filter, data_source_id=data_source_id)



if __name__ == "__main__":
    
    business_loans_index = CreditAssistantSourcesIndex()

    query = "credit card cashback rewards for llow credit scores"
    query = "mortgage loans for credit scores of 584"
    # query = "https://www.unitedcapitalsource.com"

    data = json.loads(business_loans_index.return_relevant_index_data(
        query, 
        data_source_id=[
            AWS.KENDRA.WEB_URLS_DATA_SOURCE_ID, 
            AWS.KENDRA.NERD_WALLET_SOURCE_ID
        ],  
    ))
    print(data)
    # filtered_results = [
    #     {
    #         "document_title": info["document_title"],
    #         "content": info["content"],
    #         "ScoreConfidence": info["score"]["ScoreConfidence"]
    #     }
    #     for info in data["relevant_information"]
    # ]

    # print(json.dumps(filtered_results,))

    # import boto3

    # # Initialize the IAM client
    # iam = boto3.client("iam", region_name="us-east-1")

    # # Replace with the actual user name
    # user_name = 'ahmad.bashir'

    # # List groups for the user
    # response = iam.list_groups_for_user(UserName=user_name)

    # # Extract Group IDs (names)
    # group_ids = [group['GroupName'] for group in response['Groups']]

    # print("Group IDs:", group_ids)