"""
This module is used to get resources that are stored inside AWS Systems Manager -> Parameter Store
"""

import os
import boto3
from app.config import AWS
from dotenv import load_dotenv

load_dotenv()

class ParameterStoreClient:
    def __init__(self) -> None:
        boto3_session = boto3.Session(region_name=AWS.REGION, aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'), aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY') )
        self.ssm_client = boto3_session.client("ssm")
    def get_ssm_parameter(self, parameter_name):
        """This function takes in the name (location) of the parameter present in Parameter Store in AWS and returns its value"""
        try:
            # Get parameter value
            response = self.ssm_client.get_parameter(Name=parameter_name, WithDecryption=True)

            # Return the parameter value
            return response["Parameter"]["Value"]

        except self.ssm_client.exceptions.ParameterNotFound:
            return f"Parameter '{parameter_name}' not found."

        except Exception as e:
            return f"An error occurred: {e}"


class OpenAIAPIKey(ParameterStoreClient):
    def __init__(self) -> None:
        super().__init__()


    def get_openai_api_key(self, openai_api_key_location: str):
        return self.get_ssm_parameter(parameter_name=openai_api_key_location)



if __name__ == "__main__":
    obj = OpenAIAPIKey()
    print(obj.get_openai_api_key())


