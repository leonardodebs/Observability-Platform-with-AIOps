import json
import logging
from datetime import datetime
from typing import Optional

import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)


class BedrockAnalysisResult:
    def __init__(
        self,
        severity_score: int,
        root_cause: str,
        recommended_action: str
    ):
        self.severity_score = severity_score
        self.root_cause = root_cause
        self.recommended_action = recommended_action


class BedrockService:
    def __init__(self):
        self.client = None
        self.model_id = None
        self.region = None

    def init(
        self,
        region: str = "us-east-1",
        model_id: str = "anthropic.claude-3-haiku-20240307-v1-0",
        aws_access_key_id: Optional[str] = None,
        aws_secret_access_key: Optional[str] = None
    ) -> None:
        self.region = region
        self.model_id = model_id

        kwargs = {
            "region_name": region,
            "service_name": "bedrock-runtime"
        }

        if aws_access_key_id and aws_secret_access_key:
            kwargs["aws_access_key_id"] = aws_access_key_id
            kwargs["aws_secret_access_key"] = aws_secret_access_key

        self.client = boto3.client(**kwargs)
        logger.info(f"Bedrock service initialized with model {model_id}")

    def _build_prompt(self, log_message: str, service: str, severity: str) -> str:
        return f"""You are an expert SRE (Site Reliability Engineer) analyzing application logs.
Your task is to analyze the following log entry and provide insights.

Log Details:
- Service: {service}
- Severity: {severity}
- Message: {log_message}

Analyze this log and provide a JSON response with:
1. severity_score: An integer 1-10 representing the severity of the issue (1=low, 10=critical)
2. root_cause: A brief hypothesis of what's causing this issue (max 200 chars)
3. recommended_action: What should the on-call engineer do to address this (max 300 chars)

Respond ONLY with valid JSON, no other text:
{{
    "severity_score": <1-10>,
    "root_cause": "<hypothesis>",
    "recommended_action": "<action>"
}}
"""

    async def analyze_log(
        self,
        log_message: str,
        service: str,
        severity: str
    ) -> Optional[BedrockAnalysisResult]:
        if not self.client:
            logger.warning("Bedrock client not initialized, returning mock result")
            return BedrockAnalysisResult(
                severity_score=5,
                root_cause="Unable to analyze - service not configured",
                recommended_action="Check AWS Bedrock configuration"
            )

        try:
            prompt = self._build_prompt(log_message, service, severity)

            body = json.dumps({
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": 500,
                "messages": [
                    {
                        "role": "user",
                        "content": prompt
                    }
                ]
            })

            response = self.client.invoke_model(
                modelId=self.model_id,
                contentType="application/json",
                accept="application/json",
                body=body
            )

            response_body = json.loads(response["body"].read())
            content = response_body["content"][0]["text"]

            result = json.loads(content)
            return BedrockAnalysisResult(
                severity_score=int(result.get("severity_score", 5)),
                root_cause=result.get("root_cause", "Unknown"),
                recommended_action=result.get("recommended_action", "No action recommended")
            )

        except ClientError as e:
            logger.error(f"Bedrock API error: {e}")
            return None
        except (json.JSONDecodeError, KeyError, ValueError) as e:
            logger.error(f"Failed to parse Bedrock response: {e}")
            return None


bedrock_service = BedrockService()


async def analyze_log(
    log_message: str,
    service: str,
    severity: str
) -> Optional[BedrockAnalysisResult]:
    return await bedrock_service.analyze_log(log_message, service, severity)


def init_bedrock(
    region: str = "us-east-1",
    model_id: str = "anthropic.claude-3-haiku-20240307-v1-0",
    aws_access_key_id: Optional[str] = None,
    aws_secret_access_key: Optional[str] = None
) -> None:
    bedrock_service.init(region, model_id, aws_access_key_id, aws_secret_access_key)