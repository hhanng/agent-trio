import os

from core.loop import Call, Reply


class GeminiLLM:
    def __init__(self, model=None):
        from google import genai
        from google.genai import types

        key = os.getenv("GEMINI_API_KEY")
        if not key:
            raise SystemExit("No GEMINI_API_KEY found. Put it in .env, or add --demo to run without a key.")
        self.types = types
        self.model = model or os.getenv("GEMINI_MODEL") or "gemini-3.8-flash"
        self.client = genai.Client(
            api_key=key,
            http_options=types.HttpOptions(
                timeout=120_000,
                retry_options=types.HttpRetryOptions(attempts=4),
            ),
        )

    def to_contents(self, history):
        t = self.types
        contents = []
        for turn in history:
            if turn["role"] == "user":
                contents.append(t.Content(role="user", parts=[t.Part(text=turn["text"])]))
            elif turn["role"] == "model":
                contents.append(turn["reply"].raw)
            else:
                parts = [
                    t.Part(function_response=t.FunctionResponse(id=c.id, name=c.name, response=out))
                    for c, out in turn["results"]
                ]
                contents.append(t.Content(role="user", parts=parts))
        return contents

    def build_config(self, system, tools):
        t = self.types
        config = {"system_instruction": system}
        if tools:
            config["tools"] = [
                t.Tool(
                    function_declarations=[
                        t.FunctionDeclaration(
                            name=x.name,
                            description=x.description,
                            parameters_json_schema=x.schema() if x.params else None,
                        )
                        for x in tools
                    ]
                )
            ]
            config["automatic_function_calling"] = t.AutomaticFunctionCallingConfig(disable=True)
        return t.GenerateContentConfig(**config)

    def parse(self, response):
        if not response.candidates or not response.candidates[0].content:
            return None
        content = response.candidates[0].content
        parts = content.parts or []
        text = "".join(p.text for p in parts if p.text and not p.thought)
        calls = [
            Call(p.function_call.name, dict(p.function_call.args or {}), p.function_call.id)
            for p in parts
            if p.function_call
        ]
        return Reply(text, calls, content) if text or calls else None

    def generate(self, system, history, tools):
        for _ in range(3):
            response = self.client.models.generate_content(
                model=self.model,
                contents=self.to_contents(history),
                config=self.build_config(system, tools),
            )
            reply = self.parse(response)
            if reply:
                return reply
        raise RuntimeError("Gemini returned an empty answer 3 times.")


class ScriptedLLM:
    """Replays fixed answers. Used by the demos and tests, so neither needs an API key."""

    def __init__(self, script):
        self.script = list(script)
        self.requests = []

    def generate(self, system, history, tools):
        self.requests.append({"system": system, "history": list(history), "tools": [t.name for t in tools]})
        if not self.script:
            return Reply("Script finished.")
        step = self.script.pop(0)
        if isinstance(step, str):
            return Reply(step)
        return Reply(calls=[Call(name, args) for name, args in step])
