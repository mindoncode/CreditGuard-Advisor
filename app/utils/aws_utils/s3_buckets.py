import boto3
from app.config import AWS
from app.utils.log import ai_advisor_logger



class S3Client:
    
    def __init__(self, region_name: str = AWS.REGION) -> None:
        self.s3_client = boto3.client("s3", region_name=region_name)

    def list_all_files(
        self,
        bucket_name: str,
        folder_prefix: str,
    ):
        list_of_files = []
        # List files in the specified folder
        try:
            response = self.s3_client.list_objects_v2(Bucket=bucket_name, Prefix=folder_prefix)
            # Check if 'Contents' key is in the response
            if 'Contents' in response:
                for obj in response['Contents']:
                    list_of_files.append(obj['Key'])
                return list_of_files
            else:
                ai_advisor_logger.warning("No files found in the specified folder.")
                return []
        except Exception as e:
            ai_advisor_logger.error(f"Error listing files: {e}")

    def get_s3_resource(
        self,
        bucket_name: str,
        file_key: str
    ):
        # Access the file contents
        try:
            response = self.s3_client.get_object(Bucket=bucket_name, Key=file_key)
            file_content = response['Body'].read().decode('utf-8')  # Assuming the file is a text file
            return file_content
        except Exception as e:
            ai_advisor_logger.error(f"Error accessing file: {e}")





