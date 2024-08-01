
import PyPDF2
import json
import boto3
from botocore.exceptions import NoCredentialsError
from pprint import pprint
import json

def extract_pdf_metadata(file_path):
    """
    Extracts metadata from a PDF file.
    
    Parameters:
    file_path (str): The path to the PDF file.

    Returns:
    dict: The extracted metadata from the PDF.
    """
    with open(file_path, 'rb') as file:
        reader = PyPDF2.PdfReader(file)  # Use PdfReader instead of PdfFileReader
        metadata = reader.metadata
        return metadata

def format_metadata_for_s3(metadata, document_id, title, content_type="PDF"):
    """
    Formats metadata for Amazon Kendra and prepares it for S3 upload.
    
    Parameters:
    metadata (dict): The extracted metadata from the PDF.
    document_id (str): A unique identifier for the document.
    title (str): The title of the document.
    content_type (str): The content type of the document. Default is "PDF".

    Returns:
    dict: The formatted metadata in the required JSON structure.
    """
    formatted_metadata = {
        "DocumentId": document_id,
        "Attributes": {},
        "AccessControlList": [
            {
                "Name": "Gurus",
                "Type": "GROUP",
                "Access": "ALLOW"
            }
        ],
        "Title": title,
        "ContentType": content_type
    }

    for key, value in metadata.items():
        formatted_key = key.strip('/')
        formatted_metadata["Attributes"][formatted_key] = value

    return formatted_metadata

def upload_metadata_to_s3(metadata, bucket_name, s3_key, region="us-west-2"):
    s3 = boto3.client('s3', region_name=region)

    try:
        s3.put_object(
            Bucket=bucket_name,
            Key=s3_key,
            Body=json.dumps(metadata),
            ContentType='application/json'
        )
        print(f"Metadata uploaded to S3 bucket {bucket_name} with key {s3_key}")
    except NoCredentialsError:
        print("Credentials not available")

if __name__ == "__main__":
    pdf_file_path = "./resources/Credit Report Management & Dispute Recovery Solutions/Fair Credit Reporting Act.pdf"
    document_id = "rich_dad_poor_dad"
    title = "Rich Dad Poor Dad"
    # bucket_name = "your_s3_bucket_name"
    # s3_key = "path/in/s3/metadata.json"

    # Extract metadata from PDF
    metadata = extract_pdf_metadata(pdf_file_path)
    print(json.dumps(metadata))
    # Format metadata for S3
    # formatted_metadata = format_metadata_for_s3(metadata, document_id, title)
    # print(json.dumps(formatted_metadata))

    # Upload metadata to S3
    # upload_metadata_to_s3(formatted_metadata, bucket_name, s3_key)
