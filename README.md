# Tool Calling Agent from Scratch

A minimal Python implementation of a **tool-calling agent** built from scratch.

This project demonstrates the fundamental mechanics behind an LLM agent that can:

* Receive a user request.
* Decide whether a tool is required.
* Request one or more tools with structured arguments.
* Execute those tools in Python.
* Return tool results to the model.
* Continue the conversation using those results.
* Produce a final natural-language response.

The implementation intentionally keeps the architecture simple so that the core agent loop is easy to understand and extend.

---

## Architecture

The agent follows this basic loop:

```text
                    ┌─────────────────┐
                    │      User       │
                    └────────┬────────┘
                             │
                             ▼
                    ┌─────────────────┐
                    │      LLM        │
                    └────────┬────────┘
                             │
                    Tool calls requested?
                       /             \
                     No               Yes
                     │                 │
                     ▼                 ▼
              Final response     Execute Python
                                      │
                                      ▼
                                Tool result
                                      │
                                      ▼
                              Add result to
                            conversation history
                                      │
                                      ▼
                                   LLM
                                      │
                                      ▼
                              Final response
```

The important distinction is:

> **The LLM decides what tool to call. The application executes the tool.**

The model does not directly execute Python functions.

---

## Project Structure

```text
.
├── agent.py
├── tools.py
├── tools_schema.py
└── README.md
```

### `agent.py`

Contains the main agent loop.

Responsibilities:

* Maintain conversation history.
* Send messages and tool definitions to the model.
* Read tool calls from the model response.
* Execute the requested Python functions.
* Add tool results back into the conversation.
* Stop when the model returns a normal response.

### `tools.py`

Contains the actual implementations of the tools.

Currently it provides:

* `add`
* `get_weather`

### `tools_schema.py`

Contains the tool definitions exposed to the model.

The schema describes:

* tool name
* description
* parameters
* parameter types
* required arguments

---

## Example Tools

### Add

```python
def add(a, b):
    return a + b
```

The tool allows the model to request:

```text
add(a=15, b=27)
```

The application executes the function:

```python
result = add(a=15, b=27)
```

and receives:

```text
42
```

---

### Get Weather

```python
def get_weather(city):
    return f"The weather in {city} is sunny, 22°C."
```

The model can request:

```text
get_weather(city="Paris")
```

The application executes the function and receives:

```text
The weather in Paris is sunny, 22°C.
```

The current weather implementation is intentionally mocked and does not call an external weather service.

---

## Tool Schema

The model needs a description of the tools it can use.

For example, the `add` tool is described as:

```python
{
    "type": "function",
    "function": {
        "name": "add",
        "description": "Add two numbers",
        "parameters": {
            "type": "object",
            "properties": {
                "a": {
                    "type": "number",
                    "description": "First number"
                },
                "b": {
                    "type": "number",
                    "description": "Second number"
                }
            },
            "required": ["a", "b"]
        }
    }
}
```

This schema does not implement the function.

It simply tells the model:

```text
There is a tool called "add".

It accepts:
    a → number
    b → number

Both parameters are required.
```

The actual implementation lives in `tools.py`.

---

## The Agent Loop

The core of the project is the agent loop:

```python
for _ in range(5):
    response = chat(
        model="...",
        messages=messages,
        tools=tools,
    )

    assistant_msg = response.message

    messages.append(
        assistant_msg.model_dump()
    )

    if not assistant_msg.tool_calls:
        print("Final answer:", assistant_msg.content)
        break

    for tool_call in assistant_msg.tool_calls:
        ...
```

The loop is intentionally limited to five iterations.

This prevents an agent from endlessly calling tools if something goes wrong.

---

## Step 1: Send the User Request

The conversation starts with a system message and a user message:

```python
messages = [
    {
        "role": "system",
        "content": (
            "You are a helpful assistant that can use tools. "
            "When you have enough info, respond naturally."
        )
    },
    {
        "role": "user",
        "content": (
            "What is 15 + 27? Also, what's the weather in Paris?"
        )
    }
]
```

The model receives the available tool definitions along with the conversation.

---

## Step 2: Model Requests Tools

Instead of immediately producing text, the model may return structured tool calls:

```text
Tool call:
    add
Arguments:
    a = 15
    b = 27

Tool call:
    get_weather
Arguments:
    city = Paris
```

The assistant's normal `content` may therefore be empty because the model is asking the application to perform actions.

---

## Step 3: Execute the Tools

The application extracts the tool name and arguments:

```python
func_name = tool_call.function.name
args = tool_call.function.arguments
```

Then it executes the corresponding Python function:

```python
if func_name == "add":
    result = add(**args)

elif func_name == "get_weather":
    result = get_weather(**args)
```

For example:

```python
add(a=15, b=27)
```

returns:

```text
42
```

---

## Step 4: Return the Tool Result

The result is added to the conversation:

```python
messages.append({
    "role": "tool",
    "content": str(result)
})
```

This is important.

The model needs to see the result of its tool call before it can generate an informed final response.

The conversation effectively becomes:

```text
User
  │
  ▼
Assistant → call add(15, 27)
  │
  ▼
Tool → 42
  │
  ▼
Assistant → call get_weather("Paris")
  │
  ▼
Tool → "The weather in Paris is sunny, 22°C."
  │
  ▼
Assistant → final response
```

---

## Step 5: Generate the Final Response

After the tool results have been added to the conversation, the model is called again.

This time it has enough information to respond naturally.

For example:

```text
15 + 27 is 42.

The weather in Paris is sunny and 22°C.
```

The exact wording depends on the model.

---

## Why Conversation History Matters

Every assistant response and tool result needs to be preserved.

The application does this with:

```python
messages.append(assistant_msg.model_dump())
```

and:

```python
messages.append({
    "role": "tool",
    "content": str(result)
})
```

Without this history, the model would not know:

* which tools it previously requested,
* what those tools returned,
* what the user originally asked,
* what information it already has.

The conversation history is therefore the agent's working context.

---

## Tool Dispatching

The simple implementation uses conditional logic:

```python
if func_name == "add":
    result = add(**args)

elif func_name == "get_weather":
    result = get_weather(**args)

else:
    result = f"Unknown tool: {func_name}"
```

This is easy to understand but doesn't scale well.

As more tools are added, a registry is cleaner.

For example:

```python
tool_registry = {
    "add": add,
    "get_weather": get_weather,
}
```

The tool can then be resolved dynamically:

```python
func = tool_registry.get(func_name)

if func is None:
    result = f"Unknown tool: {func_name}"
else:
    result = func(**args)
```

This makes it much easier to add additional capabilities.

---

## Example

Given the user request:

```text
What is 15 + 27? Also, what's the weather in Paris?
```

The model might produce:

```text
ToolCall(
    name="add",
    arguments={
        "a": 15,
        "b": 27
    }
)

ToolCall(
    name="get_weather",
    arguments={
        "city": "Paris"
    }
)
```

The application executes:

```python
add(15, 27)
```

and:

```python
get_weather("Paris")
```

The results are:

```text
42
```

and:

```text
The weather in Paris is sunny, 22°C.
```

Those results are then returned to the model, which produces the final answer.

---

## Key Concepts

### Tool Definition

Describes what the model is allowed to request.

```text
Tool schema
    │
    ├── name
    ├── description
    └── parameters
```

### Tool Implementation

The actual Python function:

```python
def add(a, b):
    return a + b
```

### Tool Call

The model's request to execute a function:

```text
add(a=15, b=27)
```

### Tool Execution

The application executes:

```python
add(15, 27)
```

### Tool Result

The function returns:

```text
42
```

### Agent Loop

The result goes back to the model:

```text
User
 ↓
LLM
 ↓
Tool call
 ↓
Python function
 ↓
Tool result
 ↓
LLM
 ↓
Final response
```

---

## Current Limitations

This project is intentionally minimal.

### Mock Weather Tool

The weather function currently returns hard-coded information:

```python
def get_weather(city):
    return f"The weather in {city} is sunny, 22°C."
```

It should be replaced with a real API if actual weather data is required.

### Manual Tool Dispatch

The current implementation uses `if/elif` statements.

A tool registry is recommended as the number of tools grows.

### No Argument Validation

Tool arguments currently come directly from the model.

A production implementation should validate arguments before executing a tool.

### No Tool Error Handling

Production agents should handle:

* invalid arguments
* Python exceptions
* unavailable services
* network failures
* malformed tool calls
* tool timeouts

### Fixed Loop Limit

The example uses:

```python
for _ in range(5):
```

A production agent should have configurable limits and more robust stopping conditions.

---

## Possible Extensions

This basic implementation can evolve into a much more capable agent.

```text
Current
   │
   ├── add
   └── get_weather
```

Potential extensions:

```text
Tool Calling Agent
│
├── Calculator
├── Web Search
├── Weather
├── File System
├── Database
├── HTTP/API
├── Code Execution
├── Git
└── Custom Business Tools
```
---

## Mental Model

The easiest way to understand a tool-calling agent is:

```text
The model is the brain.
The tools are the hands.
The Python application is the control system.
The conversation history is the memory/context.
```

The model **does not perform the external action itself**.

Instead:

```text
        "I need the weather in Paris"
                    │
                    ▼
                  LLM
                    │
                    │ tool call
                    ▼
          get_weather("Paris")
                    │
                    ▼
              Python code
                    │
                    ▼
        "Sunny, 22°C"
                    │
                    ▼
                  LLM
                    │
                    ▼
            Final response
```

That separation is the fundamental building block for tool-using agents.
