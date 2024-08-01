from typing import Dict, List, Union
import boto3
from botocore.exceptions import BotoCoreError, ClientError
from app.config import AWS


class KendraClient:
    def __init__(self, region_name: str = AWS.REGION):
        self.client = boto3.client("kendra", region_name=region_name)

    def retrieve_results(
        self,
        index_id: str,
        query_text: str,
        results_to_retrieve: int = 10,
        category_filter: str = None,
        author_filter: str = None,
        data_source_id: Union[str, List[str]] = None
    ) -> Dict:
        try:
            # Define the query request
            query_request = {
                "IndexId": index_id,
                "QueryText": query_text,
                "PageSize": results_to_retrieve,
            }

            filters = []

            # Add category filter if provided
            if category_filter:
                filters.append({
                    "ContainsAny": {
                        "Key": "Category",
                        "Value": {"StringListValue": [category_filter]}
                    }
                })

             # Add author filter if provided
            if author_filter:
                filters.append({
                    'EqualsTo': {
                        'Key': 's3_Author',
                        'Value': {
                            'StringValue': author_filter
                        }
                    }
                })

            # Add data source filter if provided
            if data_source_id:
                if isinstance(data_source_id, str):
                    data_source_id = [data_source_id]
                data_source_filters = [{
                    'EqualsTo': {
                        'Key': '_data_source_id',
                        'Value': {
                            'StringValue': data_source_id
                        }
                    }
                } for data_source_id in data_source_id]
                filters.append({'OrAllFilters': data_source_filters})

            # Combine filters using AndAllFilters
            if filters:
                query_request['AttributeFilter'] = {'AndAllFilters': filters}

            # Retrieve results
            response = self.client.retrieve(**query_request)

            return response
        except (BotoCoreError, ClientError) as error:
            print(f"Error retrieving results from Kendra: {error}")
            return {}


if __name__ == "__main__":
    # Construct the request
    pass
