from typing import List, Dict
from dataclasses import asdict
from typing import List, Dict
from dataclasses import dataclass, field
from typing import List, Dict, Optional


@dataclass
class KendraResult:
    document_title: str
    document_uri: Optional[str] = None
    document_excerpt: Optional[str] = None
    document_attributes: List[Dict[str, str]] = field(default_factory=list)
    document_id: Optional[str] = None
    score: Optional[Dict[str, str]] = None
    content: Optional[str] = None



class KendraParser:
    @staticmethod
    def parse_response(response: Dict) -> List[KendraResult]:
        results = []
        for item in response.get("ResultItems", []):
            result = KendraResult(
                document_title=item.get("DocumentTitle", "N/A"),
                document_uri=item.get("DocumentURI"),
                document_excerpt=item.get("DocumentExcerpt", {}).get("Text"),
                document_attributes=item.get("DocumentAttributes", []),
                document_id=item.get("Id"),
                score=item.get("ScoreAttributes"),
                content=item.get("Content"),
            )
            results.append(result)
        return results

    @staticmethod
    def parse_results_to_json(results: List[KendraResult]) -> Dict:
        results_list = []
        for result in results:
            result_dict = asdict(result)
            # Remove keys with value None or empty list
            result_dict = {
                k: v for k, v in result_dict.items() if v not in [None, [], "N/A"]
            }
            results_list.append(result_dict)
        return {"relevant_information" : results_list}



