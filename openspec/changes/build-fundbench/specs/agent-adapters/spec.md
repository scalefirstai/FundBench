## ADDED Requirements

### Requirement: Base agent protocol
The system SHALL define a `BaseAgent` Protocol with an async method `run(prompt: str, max_tokens: int) -> AgentResponse`. The `AgentResponse` MUST contain `content: str`, `tool_calls: list[dict]`, `usage: TokenUsage` (with `input_tokens` and `output_tokens`), and `elapsed_seconds: float`.

#### Scenario: Agent protocol compliance
- **WHEN** a new agent adapter class implements `async def run(self, prompt: str, max_tokens: int) -> AgentResponse`
- **THEN** it satisfies the `BaseAgent` Protocol and can be used by the task harness without modification

#### Scenario: Token usage tracking
- **WHEN** an agent completes a task
- **THEN** the `AgentResponse.usage` SHALL contain accurate `input_tokens` and `output_tokens` counts as reported by the provider's API

### Requirement: Claude agent adapter
The system SHALL provide a `ClaudeAgent` class that calls the Anthropic API using the `anthropic` Python SDK. It MUST read the API key from `ANTHROPIC_API_KEY` environment variable and accept a model name parameter (defaulting to `claude-opus-4-6`).

#### Scenario: Claude task execution
- **WHEN** `ClaudeAgent(model="claude-opus-4-6").run(prompt, max_tokens=50000)` is called
- **THEN** it sends the prompt to the Anthropic messages API, returns the response content, token usage, and elapsed time in an `AgentResponse`

#### Scenario: Claude API key missing
- **WHEN** `ClaudeAgent` is instantiated without `ANTHROPIC_API_KEY` set
- **THEN** it SHALL raise a `ConfigurationError` with a message indicating the missing environment variable

### Requirement: OpenAI agent adapter
The system SHALL provide an `OpenAIAgent` class that calls the OpenAI API using the `openai` Python SDK. It MUST read the API key from `OPENAI_API_KEY` environment variable and accept a model name parameter.

#### Scenario: OpenAI task execution
- **WHEN** `OpenAIAgent(model="gpt-4o").run(prompt, max_tokens=50000)` is called
- **THEN** it sends the prompt to the OpenAI chat completions API, returns the response content, token usage, and elapsed time in an `AgentResponse`

#### Scenario: OpenAI API key missing
- **WHEN** `OpenAIAgent` is instantiated without `OPENAI_API_KEY` set
- **THEN** it SHALL raise a `ConfigurationError` with a message indicating the missing environment variable

### Requirement: Agent registry and selection
The system SHALL provide an agent registry that maps model name strings to agent adapter classes. The benchmark runner uses this registry to instantiate the correct agent from the `--model` CLI argument.

#### Scenario: Select agent by model name
- **WHEN** the benchmark runner receives `--model claude-opus-4-6`
- **THEN** the registry returns a `ClaudeAgent` instance configured with that model name

#### Scenario: Unknown model name
- **WHEN** the registry receives an unrecognized model name
- **THEN** it SHALL raise an `UnknownModelError` listing all registered model patterns

#### Scenario: Register custom agent
- **WHEN** a researcher implements a custom `BaseAgent` and calls `registry.register("my-model-*", MyAgent)`
- **THEN** subsequent calls with `--model my-model-v1` SHALL instantiate `MyAgent`
