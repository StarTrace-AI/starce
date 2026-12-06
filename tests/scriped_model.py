from collections.abc import Sequence

from pydantic_ai.messages import ModelMessage, ModelResponse, TextPart
from pydantic_ai.models import ModelRequestParameters
from pydantic_ai.models.function import FunctionModel


class ScriptedModel(FunctionModel):
    """按照预设剧本逐次返回响应的模型，用于精确测试 Agent 循环。"""

    def __init__(self, script: Sequence[ModelResponse]):
        self._script = list(script)
        self._cursor = 0
        super().__init__(self._respond)

    def _respond(
        self,
        messages: list[ModelMessage],
        info: ModelRequestParameters,
    ) -> ModelResponse:
        if self._cursor >= len(self._script):
            return ModelResponse(parts=[TextPart("Script exhausted.")])
        response = self._script[self._cursor]
        self._cursor += 1
        return response
