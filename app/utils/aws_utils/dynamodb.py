import boto3
from botocore.exceptions import NoCredentialsError, PartialCredentialsError
from app.config import AWS, MEMORY_RETRIEVERS
from app.utils.log import ai_advisor_logger
from langchain.memory.chat_memory import BaseChatMemory
from boto3.dynamodb.conditions import Key
from app.config import AWS
from boto3.dynamodb.conditions import Key

class DynamoDBClient:
    
    def __init__(self, table_name, region_name=AWS.REGION):
        self.dynamodb = boto3.resource('dynamodb', region_name=region_name)
        self.table = self.dynamodb.Table(table_name)

    def upload_data(
        self, 
        user_id: str, 
        chat_id: str, 
        chat_history: list[dict]
    ):
        try:
            # Use update_item to either update or create the item
            self.table.update_item(
                Key={
                    'user-id': user_id,
                    'chat-id': chat_id
                },
                UpdateExpression="SET chat_history = list_append(if_not_exists(chat_history, :empty_list), :new_history)",
                ExpressionAttributeValues={
                    ':new_history': chat_history,
                    ':empty_list': []
                },
                ReturnValues="ALL_NEW"
            )
            ai_advisor_logger.info(f"Data successfully uploaded or updated for user-id: {user_id}, chat-id: {chat_id}")
        except NoCredentialsError:
            ai_advisor_logger.error("Credentials not available.")
        except PartialCredentialsError:
            ai_advisor_logger.error("Incomplete credentials provided.")
        except Exception as e:
            ai_advisor_logger.error(f"An error occurred: {e}")
            
    def get_data(
        self, 
        user_id: str, 
        chat_id: str = None
    ):
        try:
            if chat_id:
                # Retrieve a specific item based on user_id and chat_id
                response = self.table.get_item(
                    Key={
                        'user-id': user_id,
                        'chat-id': chat_id
                    }
                )
                if 'Item' in response:
                    ai_advisor_logger.info(f"Data successfully retrieved for user-id: {user_id}, chat-id: {chat_id}")
                    return response['Item']
                else:
                    ai_advisor_logger.info(f"No data found for user-id: {user_id}, chat-id: {chat_id}")
                    return None
            else:
                # Retrieve all items for the given user_id
                response = self.table.query(
                    KeyConditionExpression=Key('user-id').eq(user_id)
                )
                if 'Items' in response and response['Items']:
                    ai_advisor_logger.info(f"Data successfully retrieved for user-id: {user_id} with multiple chat-ids")
                    return response['Items']
                else:
                    ai_advisor_logger.info(f"No data found for user-id: {user_id}")
                    return None
        except NoCredentialsError:
            ai_advisor_logger.error("Credentials not available.")
        except PartialCredentialsError:
            ai_advisor_logger.error("Incomplete credentials provided.")
        except Exception as e:
            ai_advisor_logger.error(f"An error occurred: {e}")
            return None
    
    def get_chat_history(self, user_id):
        try:
            response = self.table.query(
                KeyConditionExpression=Key('user-id').eq(user_id)
            )
            if 'Items' in response:
                ai_advisor_logger.info(f"Data successfully restrieved for user-id: {user_id}")
                for item in response['Items']:
                    item.pop('user-id', None)  # Removes 'user-id' key if it exists
                return response['Items']
            else:
                ai_advisor_logger.info(f"No data found for user-id: {user_id}")
                return []
        except NoCredentialsError:
            ai_advisor_logger.error("Credentials not available.")
        except PartialCredentialsError:
            ai_advisor_logger.error("Incomplete credentials provided.")
        except Exception as e:
            ai_advisor_logger.error(f"An error occurred: {e}")
            return []



class RetrieveDynamoDBMemory:
    def __init__(self, table_name: str = AWS.DYNAMODB.CHAT_HISTORY_TABLE_NAME, region_name: str = AWS.REGION) -> None:
        self.dynamodb_client = DynamoDBClient(
            table_name=table_name,
            region_name=region_name
        )

    def retrieve_and_save_dynamodb_memory(
        self,
        user_id: str,
        chat_id: str,
        memory: BaseChatMemory,
        windowed_memory: bool = False,
    ) -> tuple[BaseChatMemory, list]:
        dynamodb_chat_data = self.dynamodb_client.get_data(user_id, chat_id)
        if dynamodb_chat_data:
            chat_history_list = dynamodb_chat_data["chat_history"]
            if windowed_memory:
                chat_history_list = chat_history_list[-MEMORY_RETRIEVERS.ITERATIONS_TILL_MEMORY_CHANGE:]
            for chat in chat_history_list:
                memory.save_context(
                    {"input": chat["input"]},
                    {"response": chat["response"]}
                )
        else:
            chat_history_list = []
            memory = memory
        return memory, chat_history_list
    
    def retrieve_chat_history(self, user_id: str) -> list:
        chat_history = self.dynamodb_client.get_chat_history(user_id)
        if chat_history is None:
            return []
        return chat_history


if __name__ == "__main__":
    table_name = AWS.DYNAMODB.CHAT_HISTORY_TABLE_NAME
    dynamodb_handler = DynamoDBClient(table_name)

    # Example data
    user_id = '120db8d6-8cef-4671-adb3-e0329565e4c9'
    chat_id = '2024-07-02T14:30:32.760405'


    history = (dynamodb_handler.get_data(user_id))
    print(len(history))

    # dynamodb_handler.upload_data(
    #     user_id=user_id,
    #     chat_id=chat_id,
    #     chat_history=[{
    #         "input": "Test input 1",
    #         "response": "Test response 1"
    #     }]
    # )



