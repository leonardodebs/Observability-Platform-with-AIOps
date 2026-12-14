import pytest
from unittest.mock import AsyncMock, patch, MagicMock
import json


class TestBedrockService:
    @pytest.mark.asyncio
    async def test_analyze_log_returns_mock_when_not_configured(self):
        from api.services.bedrock import bedrock_service

        result = await bedrock_service.analyze_log(
            "Connection timeout",
            "api",
            "ERROR"
        )

        assert result is not None
        assert result.severity_score == 5
        assert "Unable to analyze" in result.root_cause

    @pytest.mark.asyncio
    async def test_analyze_log_calls_bedrock_api(self, mock_bedrock_response):
        from api.services.bedrock import bedrock_service

        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.read.return_value = json.dumps({
            "content": [{
                "text": json.dumps(mock_bedrock_response)
            }]
        }).encode()
        mock_client.invoke_model = MagicMock(return_value={"body": mock_response})

        bedrock_service.client = mock_client
        bedrock_service.model_id = "anthropic.claude-3-haiku-20240307-v1-0"

        result = await bedrock_service.analyze_log(
            "Connection timeout",
            "api",
            "ERROR"
        )

        assert result is not None
        assert result.severity_score == mock_bedrock_response["severity_score"]
        assert result.root_cause == mock_bedrock_response["root_cause"]


class TestBedrockPromptBuilding:
    def test_build_prompt_includes_log_details(self):
        from api.services.bedrock import bedrock_service

        prompt = bedrock_service._build_prompt(
            "Test error message",
            "api-service",
            "ERROR"
        )

        assert "Test error message" in prompt
        assert "api-service" in prompt
        assert "ERROR" in prompt
        assert "severity_score" in prompt
        assert "root_cause" in prompt