# OpenAI usage and development provenance

Codex was used to develop TrialBridge. The submission path uses the OpenAI Responses API with Structured Outputs through `src/llm/openai_client.py`. It extracts rule scopes, evidence and structured assessments and records the configured model, schema, request hash, whether the result came from the cache, and available token counts. The OpenAI embedding option uses the Embeddings API in `src/embeddings.py` and records its model and usage. App and CLI commands disclose the provider used for each run.

Temporary development used Gemini 3.5 Flash-Lite and the open-source MiniLM embedding model as requested. Their outputs belong in the separate development directories under `.trialbridge/`. The event brief specifies OpenAI only. Confirm eligibility with organizers given this development usage. Run the OpenAI path and prepare separate evidence before representing a submission as OpenAI-backed.

[OpenAI Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs) · [OpenAI embeddings](https://developers.openai.com/api/docs/guides/embeddings) · [Google's development model card](https://aistudio.google.com/docs/models/gemini-3.5-flash-lite)
