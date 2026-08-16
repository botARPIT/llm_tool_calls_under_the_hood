# This file defines the actual implementations of the tools that can be called by the LLM. Each tool is implemented as a Python function that takes the required parameters and returns a result.
def add(a, b):
    return a + b

def get_weather(city):
    return f"The weather in {city} is sunny, 22°C."