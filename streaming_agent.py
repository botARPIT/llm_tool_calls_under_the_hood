from ollama import chat, ChatResponse
from tools import add, get_weather
from tools_schema import tools
messages = [
    {'role': 'system', 'content': 'Yor are a helpful assistant'},
]

while True: 
    user_message = input("User: ")
    if user_message.lower() in ['exit', 'quit']:
        break
    messages.append({'role': 'user', 'content': f'{user_message}'})
    response: ChatResponse = chat(
    model="granite4.1:3b",
    messages=messages,
    stream=True,
    tools=tools
    )
    llm_response = []
    tool_message = []
    result = None
    print("Agent: ", end='', flush=True)
   
    for chunk in response:
        user_res = chunk['message']['content']
        if user_res != '':
            print(user_res, end='', flush=True)
            llm_response.append(user_res)
            

        if "tool_calls" in chunk:
            print("Inside tool calls")
            for tool_call in chunk['tool_calls']:
                func_name = tool_call.function.name
                args = tool_call.function.arguments
                if func_name == "add_tool":
                    result = add(**args)
                


    messages.append({'role': 'assistant', 'content': "".join(llm_response)})
    messages.append({'role': 'tool_calls', 'content': "".join(tool_message)})
    messages.append({'role': 'tool', 'content': str(result)})
    print()  # Print a newline after the response

