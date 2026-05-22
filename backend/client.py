"""MiMo API client — async streaming with reasoning trace."""

import json
import time
import httpx
from typing import AsyncGenerator, Optional
from dataclasses import dataclass, field


REASONING_MODES = {
    "default": "",
    "step-by-step": "Think step by step. Show your complete reasoning process before giving the final answer.",
    "socratic": "Use the Socratic method. Ask yourself clarifying questions, challenge assumptions, and reason through contradictions before concluding.",
    "adversarial": "First build the strongest possible argument FOR the premise. Then build the strongest AGAINST. Finally, synthesize both perspectives into a balanced conclusion.",
    "eli5": "Explain your reasoning as if teaching a curious 10-year-old. Use simple analogies and concrete examples.",
    "academic": "Reason with academic rigor. Cite relevant principles, define terms precisely, use formal logical structure, and acknowledge limitations.",
    "creative": "Think creatively and explore unconventional angles. Use metaphors, analogies, and lateral thinking to arrive at novel insights.",
    "concise": "Be direct and concise. Skip preamble, state key points, give the answer. No filler.",
}


@dataclass
class StreamEvent:
    """Typed event from streaming response."""
    type: str  # reasoning, answer, done, error
    content: str = ""
    data: dict = field(default_factory=dict)


@dataclass
class ChatResponse:
    """Complete chat response."""
    answer: str = ""
    reasoning: str = ""
    model: str = ""
    tokens_used: int = 0
    reasoning_tokens: int = 0
    completion_tokens: int = 0
    elapsed_ms: float = 0


class MiMoClient:
    """Async client for MiMo API."""

    def __init__(self, api_base: str, api_key: str, model: str = "mimo-v2.5-pro"):
        self.api_base = api_base.rstrip("/")
        self.api_key = api_key
        self.model = model

    async def stream_chat(
        self,
        messages: list[dict],
        temperature: float = 0.7,
        max_tokens: int = 8192,
    ) -> AsyncGenerator[StreamEvent, None]:
        """Stream chat completion with reasoning trace."""
        payload = {
            "model": self.model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "stream": True,
        }
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }

        reasoning_parts = []
        answer_parts = []
        start_time = time.time()

        try:
            async with httpx.AsyncClient(timeout=180) as client:
                async with client.stream(
                    "POST",
                    f"{self.api_base}/chat/completions",
                    json=payload,
                    headers=headers,
                ) as resp:
                    if resp.status_code != 200:
                        body = await resp.aread()
                        yield StreamEvent(type="error", content=f"HTTP {resp.status_code}: {body.decode()}")
                        return

                    async for line in resp.aiter_lines():
                        if not line.startswith("data: "):
                            continue
                        data_str = line[6:].strip()
                        if data_str == "[DONE]":
                            break
                        try:
                            chunk = json.loads(data_str)
                        except json.JSONDecodeError:
                            continue

                        delta = chunk.get("choices", [{}])[0].get("delta", {})
                        usage = chunk.get("usage", {})

                        reasoning_content = delta.get("reasoning_content")
                        if reasoning_content:
                            reasoning_parts.append(reasoning_content)
                            yield StreamEvent(type="reasoning", content=reasoning_content)
                            continue

                        content = delta.get("content")
                        if content:
                            answer_parts.append(content)
                            yield StreamEvent(type="answer", content=content)

            elapsed = (time.time() - start_time) * 1000
            tokens = usage.get("total_tokens", 0) if usage else 0
            reasoning_tok = usage.get("reasoning_tokens", 0) if usage else 0
            completion_tok = usage.get("completion_tokens", 0) if usage else 0

            yield StreamEvent(
                type="done",
                data={
                    "answer": "".join(answer_parts),
                    "reasoning": "".join(reasoning_parts),
                    "model": self.model,
                    "tokens_used": tokens,
                    "reasoning_tokens": reasoning_tok,
                    "completion_tokens": completion_tok,
                    "elapsed_ms": round(elapsed, 1),
                },
            )

        except httpx.ConnectError as e:
            yield StreamEvent(type="error", content=f"Connection failed: {e}")
        except httpx.TimeoutException:
            yield StreamEvent(type="error", content="Request timed out (180s)")
        except Exception as e:
            yield StreamEvent(type="error", content=f"Error: {e}")

    def build_messages(
        self,
        user_message: str,
        history: list[dict],
        system_prompt: str = "",
        reasoning_mode: str = "default",
    ) -> list[dict]:
        """Build message array for API call."""
        messages = []

        mode_system = REASONING_MODES.get(reasoning_mode, "")
        combined_system = system_prompt
        if mode_system:
            combined_system = f"{system_prompt}\n\n{mode_system}" if system_prompt else mode_system
        if combined_system:
            messages.append({"role": "system", "content": combined_system})

        for msg in history:
            messages.append({"role": msg["role"], "content": msg["content"]})

        messages.append({"role": "user", "content": user_message})
        return messages
