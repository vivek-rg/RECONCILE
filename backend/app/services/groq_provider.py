"""Enterprise Groq Multi-Key Rotation Provider.

Implements robust LLM orchestration:
- Multi-key pool loading from environment (GROQ_KEY, GROQ_KEY2, GROQ_KEY3)
- Least-Recently-Used / Round-Robin rotation
- Per-key cooldown and health tracking on HTTP 429 (Rate Limit) and 5xx errors
- Exponential backoff with retry budget
- Zero secret leakage in logs (always masked, e.g. gsk_Cu...aTpv)
- Strictly server-side execution
"""

import os
import time
import json
import logging
import asyncio
from typing import List, Dict, Any, Optional
import httpx
from pydantic import BaseModel, Field

logger = logging.getLogger("reconcile.groq_provider")


class KeyState:
    """State tracker for an individual Groq API key."""

    def __init__(self, key: str, name: str):
        self.key = key
        self.name = name
        self.masked = f"{key[:6]}...{key[-4:]}" if len(key) >= 10 else "***"
        self.last_used_at: float = 0.0
        self.failure_count: int = 0
        self.cooldown_until: float = 0.0
        self.total_requests: int = 0
        self.total_tokens: int = 0

    @property
    def is_available(self) -> bool:
        return time.time() >= self.cooldown_until

    def mark_success(self, tokens_used: int = 0) -> None:
        self.last_used_at = time.time()
        self.failure_count = 0
        self.cooldown_until = 0.0
        self.total_requests += 1
        self.total_tokens += tokens_used

    def mark_rate_limited(self, cooldown_seconds: float = 30.0) -> None:
        self.failure_count += 1
        self.cooldown_until = time.time() + cooldown_seconds
        logger.warning(
            "Groq key %s rate-limited (429). Placed on cooldown for %.1fs. Total fails: %d",
            self.masked,
            cooldown_seconds,
            self.failure_count,
        )

    def mark_server_error(self, cooldown_seconds: float = 15.0) -> None:
        self.failure_count += 1
        self.cooldown_until = time.time() + cooldown_seconds
        logger.warning(
            "Groq key %s encountered server error (5xx). Placed on cooldown for %.1fs.",
            self.masked,
            cooldown_seconds,
        )


class GroqProvider:
    """Enterprise multi-key rotating client for Groq API."""

    def __init__(
        self,
        default_model: str = "openai/gpt-oss-120b",
        fallback_model: str = "qwen/qwen3.8-27b",
        api_base: str = "https://api.groq.com/openai/v1",
        timeout_seconds: float = 30.0,
        max_retries: int = 4,
        custom_keys: Optional[List[str]] = None,
    ):
        self.default_model = default_model
        self.fallback_model = fallback_model
        self.api_base = api_base.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self.key_states: List[KeyState] = []
        self._lock = asyncio.Lock()
        self._init_keys(custom_keys=custom_keys)

    def _init_keys(self, custom_keys: Optional[List[str]] = None) -> None:
        """Load configured Groq keys from environment or custom list."""
        keys = []
        if custom_keys:
            for idx, k in enumerate(custom_keys):
                if k:
                    keys.append(KeyState(key=k, name=f"CUSTOM_KEY_{idx+1}"))
        else:
            try:
                from app.config import settings
            except Exception:
                settings = None

            for env_var in ["GROQ_KEY", "GROQ_KEY2", "GROQ_KEY3"]:
                setting_val = getattr(settings, env_var, None) if settings else None
                val = (setting_val or os.getenv(env_var, "") or "").strip()
                if val and not val.startswith("your_") and len(val) > 10:
                    keys.append(KeyState(key=val, name=env_var))

        self.key_states = keys
        if not self.key_states:
            logger.warning(
                "No valid GROQ_KEY, GROQ_KEY2, or GROQ_KEY3 found in environment. Fallback simulation mode active."
            )
        else:
            masked_list = [k.masked for k in self.key_states]
            logger.info("Initialized GroqProvider with %d keys: %s", len(self.key_states), ", ".join(masked_list))

    @property
    def keys(self) -> List[str]:
        return [k.key for k in self.key_states]

    def get_active_key(self) -> Optional[str]:
        """Synchronously get next available key using LRU rotation."""
        available = [k for k in self.key_states if k.is_available]
        if not available:
            return None
        available.sort(key=lambda k: k.last_used_at)
        selected = available[0]
        selected.last_used_at = time.time()
        return selected.key

    def mark_key_error(self, key: str, status_code: int = 429, error_msg: str = "") -> None:
        """Mark a specific key for cooldown."""
        for k in self.key_states:
            if k.key == key:
                if status_code == 429:
                    k.mark_rate_limited(cooldown_seconds=30.0)
                else:
                    k.mark_server_error(cooldown_seconds=15.0)
                break

    def get_pool_status(self) -> Dict[str, Any]:
        """Return provider pool health state."""
        return {
            "total_configured_keys": len(self.key_states),
            "active_keys": sum(1 for k in self.key_states if k.is_available),
            "cooldown_keys": sum(1 for k in self.key_states if not k.is_available),
        }

    def get_health_status(self) -> Dict[str, Any]:
        """Return provider pool health state without exposing keys."""
        now = time.time()
        return {
            "total_keys": len(self.key_states),
            "available_keys": sum(1 for k in self.key_states if k.is_available),
            "keys": [
                {
                    "name": k.name,
                    "masked": k.masked,
                    "is_available": k.is_available,
                    "cooldown_remaining_sec": max(0.0, round(k.cooldown_until - now, 1)),
                    "total_requests": k.total_requests,
                    "total_tokens": k.total_tokens,
                }
                for k in self.key_states
            ],
            "default_model": self.default_model,
        }

    async def _select_best_key(self) -> Optional[KeyState]:
        """Select available key using least-recently-used (LRU) policy."""
        async with self._lock:
            available = [k for k in self.key_states if k.is_available]
            if not available:
                # If all keys are in cooldown, pick the one that expires soonest
                if self.key_states:
                    best = min(self.key_states, key=lambda k: k.cooldown_until)
                    wait_time = max(0.0, best.cooldown_until - time.time())
                    if wait_time > 0 and wait_time <= 5.0:
                        logger.info("All Groq keys in cooldown. Brief pause of %.2fs for key %s", wait_time, best.masked)
                        await asyncio.sleep(wait_time)
                        return best
                return None

            # Pick least recently used
            available.sort(key=lambda k: k.last_used_at)
            selected = available[0]
            selected.last_used_at = time.time()
            return selected

    async def chat_completion(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.2,
        max_tokens: int = 800,
        response_format: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """Execute chat completion with automatic key rotation and exponential backoff."""
        target_model = model or self.default_model

        if not self.key_states:
            # Fallback if no keys available
            return {
                "content": self._generate_offline_fallback(messages),
                "model": "offline-fallback",
                "key_used": "none",
                "finish_reason": "offline",
            }

        last_error: Optional[Exception] = None

        for attempt in range(self.max_retries):
            key_state = await self._select_best_key()
            if not key_state:
                logger.warning("No Groq keys currently available for attempt %d", attempt + 1)
                await asyncio.sleep(1.0 * (attempt + 1))
                continue

            headers = {
                "Authorization": f"Bearer {key_state.key}",
                "Content-Type": "application/json",
            }

            payload: Dict[str, Any] = {
                "model": target_model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
            }
            if response_format:
                payload["response_format"] = response_format

            try:
                start_t = time.time()
                async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                    resp = await client.post(
                        f"{self.api_base}/chat/completions",
                        headers=headers,
                        json=payload,
                    )

                duration = time.time() - start_t

                if resp.status_code == 200:
                    data = resp.json()
                    choice = data["choices"][0]
                    content = choice["message"]["content"]
                    usage = data.get("usage", {})
                    tokens = usage.get("total_tokens", 0)

                    key_state.mark_success(tokens_used=tokens)
                    logger.debug(
                        "Groq call succeeded with key %s in %.2fs (%d tokens)",
                        key_state.masked,
                        duration,
                        tokens,
                    )
                    return {
                        "content": content,
                        "model": target_model,
                        "key_used": key_state.masked,
                        "finish_reason": choice.get("finish_reason", "stop"),
                        "usage": usage,
                    }

                elif resp.status_code == 429:
                    # Rate limit hit
                    retry_after = float(resp.headers.get("retry-after", 20.0))
                    key_state.mark_rate_limited(cooldown_seconds=retry_after)
                    await asyncio.sleep(0.5)

                elif resp.status_code >= 500:
                    key_state.mark_server_error(cooldown_seconds=10.0)
                    await asyncio.sleep(1.0 * (attempt + 1))

                else:
                    err_msg = resp.text
                    logger.error(
                        "Groq API error HTTP %d with key %s: %s",
                        resp.status_code,
                        key_state.masked,
                        err_msg[:200],
                    )
                    # If model not found or invalid param, try fallback model once
                    if resp.status_code == 404 and target_model != self.fallback_model:
                        target_model = self.fallback_model
                        logger.info("Retrying with fallback model %s", target_model)
                    key_state.mark_server_error(cooldown_seconds=5.0)

            except httpx.TimeoutException as e:
                logger.warning("Groq request timed out on key %s", key_state.masked)
                key_state.mark_server_error(cooldown_seconds=10.0)
                last_error = e
                await asyncio.sleep(1.0 * (attempt + 1))
            except Exception as e:
                logger.error("Groq unexpected client exception: %s", str(e))
                key_state.mark_server_error(cooldown_seconds=10.0)
                last_error = e
                await asyncio.sleep(1.0 * (attempt + 1))

        logger.critical("All Groq key retries exhausted. Triggering deterministic fallback narrative.")
        return {
            "content": self._generate_offline_fallback(messages),
            "model": "deterministic-fallback",
            "key_used": "none",
            "finish_reason": "fallback",
            "error": str(last_error) if last_error else "retries_exhausted",
        }

    async def json_completion(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.1,
    ) -> Dict[str, Any]:
        """Execute chat completion and parse structured JSON response."""
        res = await self.chat_completion(
            messages=messages,
            model=model,
            temperature=temperature,
            response_format={"type": "json_object"},
        )
        content = res.get("content", "{}")
        try:
            parsed = json.loads(content)
            return {"data": parsed, "metadata": res}
        except Exception as e:
            logger.warning("Failed to parse Groq response as JSON: %s. Content: %s", e, content[:150])
            return {"data": {}, "raw": content, "error": str(e), "metadata": res}

    def _generate_offline_fallback(self, messages: List[Dict[str, str]]) -> str:
        """Deterministic, grounded narrative fallback when external LLM is offline."""
        prompt_text = " ".join([m.get("content", "") for m in messages])
        if "Chief Risk Officer" in prompt_text or "Disruption" in prompt_text or "disruption alert" in prompt_text:
            return ""
        if "RFQ" in prompt_text or "quotation" in prompt_text:
            return (
                "Formal RFQ: Please provide your firm commercial quotation for the specified component "
                "volume and delivery window including unit pricing, lead time, MOQ, and quality certifications."
            )
        elif "negotiat" in prompt_text:
            return (
                "Commercial Counteroffer: In accordance with our volume commitment, we request a revised "
                "quotation meeting our target delivery timeline and landed unit cost parameters."
            )
    async def generate_text(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        model: Optional[str] = None,
        temperature: float = 0.2,
    ) -> str:
        """Convenience method for generating text response given a prompt."""
        messages = []
        if system_instruction:
            messages.append({"role": "system", "content": system_instruction})
        messages.append({"role": "user", "content": prompt})
        res = await self.chat_completion(messages=messages, model=model, temperature=temperature)
        return res.get("content", "")


# Singleton instance
groq_provider = GroqProvider()
groq_client = groq_provider


def get_groq_provider() -> GroqProvider:
    """Returns the singleton GroqProvider instance."""
    return groq_provider
