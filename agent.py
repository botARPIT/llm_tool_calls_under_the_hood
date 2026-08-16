from ollama import chat, ChatResponse
from tools import add, get_weather
from tools_schema import tools

# ---------- The Agent Loop ----------
messages = [
    {"role": "system", "content": "You are a helpful assistant that can use tools. When you have enough info, respond naturally."},
    {"role": "user", "content": "What is 15 + 27? Also, what's the weather in Paris?"}
]

# We'll limit the loop to 5 iterations to prevent infinite spinning
for _ in range(5):
    # Call the model
    response: ChatResponse = chat(
        model="granite4.1:3b",
        messages=messages,
        tools=tools,
    )

    # Get the assistant's message from the response
    assistant_msg = response.message
    # Append it to our conversation history (important!)
    messages.append(assistant_msg.model_dump())  # or just assistant_msg (dict)

    # Check if the model wants to call tools
    if not assistant_msg.tool_calls:
        # No more tools – final answer is in assistant_msg.content
        print("Final answer:", assistant_msg.content)
        break

    # Process each tool call
    for tool_call in assistant_msg.tool_calls:
        func_name = tool_call.function.name
        args = tool_call.function.arguments   # already a dict, no need to json.loads

        # Execute the corresponding Python function
        if func_name == "add":
            result = add(**args)  # equivalent to add(a=15, b=27)
        elif func_name == "get_weather":
            result = get_weather(**args)
        else:
            result = f"Unknown tool: {func_name}"

        # Append the tool result as a 'tool' message
        messages.append({
            "role": "tool",
            "content": str(result)
        })

else:
    # If we exit the loop without breaking (i.e., too many iterations)
    print("Loop limit reached – returning last assistant message.")
    print(messages[-1].content if hasattr(messages[-1], 'content') else messages[-1]['content'])