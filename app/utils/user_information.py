from app.config import AWS, QDRANTVECTORDBCONFIG, CREDITREPORTS
from app.utils.aws_utils.s3_buckets import S3Client
from app.utils.langchain_utils.vectordb import QDrantVectorDB
import json



class CreditReportParser:
    def __init__(self) -> None:
        self.s3_client = S3Client()


    def extract_credit_report_institute_name(self, credit_report_s3_key: str):

        return credit_report_s3_key.split("/")[-2]


    def get_user_credit_report_from_s3(self, credit_report_s3_key: str):
        return self.s3_client.get_s3_resource(
            bucket_name=AWS.S3.USER_REPORTS_S3_BUCKET,
            file_key=credit_report_s3_key
        )

    def parse_identityiq_credit_report(
        self,
        user_credit_report: list[dict],
        output_folder_path: str = None,
    ):
        """This function is used to filter the user credit report to extract only the data to be used as user information"""
        data = user_credit_report[0] #The credit report is enclosed as a list with one item -> credit report dict
        filtered_credit_report = {}
        filtered_account_history = {}

        filtered_credit_report["public_information"] = data["public_information"]
        filtered_credit_report["inquiries"] = data["inquiries"]
        filtered_credit_report["summary"] = data["summary"]
        filtered_credit_report["credit_score"] = data["credit_score"]
        filtered_credit_report["personal_information"] = data["personal_information"] #Dummy for testing, to be removed once user data comes from server

        account_history: dict[str, dict] = data["account_history"]
        for bank_name, bank_details in account_history.items():
            for key, value in bank_details.items():
                is_open = True
                if key != "original_account_name" and key != "two_year_payment_history":
                    account_status = value.get("account_status")
                    if account_status not in ["Open", "open", "Negative", "negative"]:
                        is_open = False
                        break
            if is_open:
                filtered_account_history[bank_name] = bank_details
        filtered_credit_report["account_history"] = filtered_account_history

        if output_folder_path:
            with open(output_folder_path, "w+", encoding="utf-8") as f:
                json.dump(filtered_credit_report, f, indent=2)
        
        return json.dumps(filtered_credit_report, indent=2)
    

    def parse_privacy_guard_credit_report(
        self,
        user_credit_report: list[dict],
        output_folder_path: str = None,
    ):
        filtered_credit_report = user_credit_report
        if output_folder_path:
            with open(output_folder_path, "w+", encoding="utf-8") as f:
                json.dump(filtered_credit_report, f, indent=2)
        
        return json.dumps(filtered_credit_report, indent=2)


    def parse_smart_credit_credit_report(
        self,
        user_credit_report: list[dict],
        output_folder_path: str = None,
    ):
        filtered_credit_report = user_credit_report
        if output_folder_path:
            with open(output_folder_path, "w+", encoding="utf-8") as f:
                json.dump(filtered_credit_report, f, indent=2)
        
        return json.dumps(filtered_credit_report, indent=2)



class UserCreditReport:
    def __init__(self) -> None:
        self.credit_report_parser = CreditReportParser()

    def get_user_information(self, credit_report_s3_key: str ):
        """This function is used to return the user credit report in the form of a json string"""
        credit_report_institute = self.credit_report_parser.extract_credit_report_institute_name(credit_report_s3_key=credit_report_s3_key)

        if credit_report_s3_key is not None:
            user_credit_report = json.loads(self.credit_report_parser.get_user_credit_report_from_s3(credit_report_s3_key=credit_report_s3_key)) #Uncomment when using production
        else:
        #Reading credit report from local directory for testing purpose
            with open("./app/resources/Credit Reports/1716484661798.69_report.json", "r", encoding="utf-8") as f:
                user_credit_report = json.load(f)

        if credit_report_institute == CREDITREPORTS.IDENTITYIQ:
            return self.credit_report_parser.parse_identityiq_credit_report(user_credit_report=user_credit_report)
    
        elif credit_report_institute == CREDITREPORTS.PRIVACY_GUARD:
            return self.credit_report_parser.parse_privacy_guard_credit_report(user_credit_report=user_credit_report)
        
        elif credit_report_institute == CREDITREPORTS.SMART_CREDIT:
            return self.credit_report_parser.parse_smart_credit_credit_report(user_credit_report=user_credit_report)


    def get_user_name_from_credit_report(self, credit_report: dict):
        personal_information = credit_report["personal_information"]
        transunion_data = personal_information["TransUnion"]
        user_name = transunion_data["name"]
        return user_name


class VectorDBUserCreditReport(UserCreditReport):
    def __init__(self) -> None:
        super().__init__()
        self.qdrant_client = QDrantVectorDB()
        
    def store_credit_report_in_vectordb(
        self,
        credit_report_s3_key: str
    ):
        user_credit_report = self.get_user_information(credit_report_s3_key=credit_report_s3_key)
        split_documents = self.qdrant_client.split_json_to_docs(json_data=json.loads(user_credit_report))
        vectordb = self.qdrant_client.update_vectordb_with_documents(
            documents=split_documents,
            collection_name=f"credit-report-collection",
            vectordb_storage=QDRANTVECTORDBCONFIG.IN_MEMORY_STORAGE
        )
        return vectordb
        

if __name__ == "__main__":
    
    obj = CreditReportParser()
    with open("./app/others/privacy_guard.json", "r", encoding="utf-8") as f:
        data = json.load(f)

    # obj.parse_credit_report(user_credit_report=data, output_folder_path="./app/others/privacy_guard_filtered.json")

    x = "credit-reports/38571ce6-a527-4c7d-8f18-7f56a42eb9e9-test/IdentityIQ/1724613926288.494_report.json"
    x = "credit-reports/38571ce6-a527-4c7d-8f18-7f56a42eb9e9-test/privacy-guard/1724526136643.253_report.json"
    x = "credit-reports/38571ce6-a527-4c7d-8f18-7f56a42eb9e9-test/smart-credit/1724346915679.1301_report.json"

    print(obj.extract_credit_report_institute_name(credit_report_s3_key=x))




