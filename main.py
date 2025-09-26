import os
import sys
from dotenv import load_dotenv
from google import genai
from google.genai import types
from functions.main_functions import schema_get_files_info, schema_get_file_content, schema_run_python_file, schema_write_file, call_function

system_prompt = """
You are a helpful AI coding agent.

When a user asks a question or makes a request, make a function call plan. You can perform the following operations:

- List files and directories
- Read file contents
- Execute Python files with optional arguments
- Write or overwrite files

All paths you provide should be relative to the working directory. You do not need to specify the working directory in your function calls as it is automatically injected for security reasons.
"""

available_functions = types.Tool(
    function_declarations=[
        schema_get_files_info, schema_get_file_content, schema_run_python_file, schema_write_file
    ]
)

def main(prompt, print_items):
	load_dotenv()
	api_key = os.environ.get("GEMINI_API_KEY")
	client = genai.Client(api_key=api_key)
	i = 0
	messages = [types.Content(role="user", parts=[types.Part(text=prompt)]),]
	try:
		while i < 20:
			response = client.models.generate_content(model='gemini-2.0-flash-001', contents=messages, config=types.GenerateContentConfig(tools=[available_functions], system_instruction=system_prompt),)
			for item in response.candidates:
				messages.append(item.content)
			if response.function_calls:
				for item in response.function_calls:
					function_call_variable = genai.types.FunctionCall(name=item.name, args=item.args)
					result = call_function(function_call_variable, print_items)
					messages.append(result)
					if not result.parts[0].function_response.response:
						print(f"Error: No response was returned from function call")
						sys.exit(1)
					if print_items:
						resp = result.parts[0].function_response.response
						text = resp.get("result") or resp.get("error") or ""
						print(f"-> {text}")
			elif response.text:
				print(f"{response.text}")
				break
			i+=1
	except Exception as e:
		print(f"Error: {e}")			
	if print_items:
		print(f"User prompt: {prompt}\nPrompt tokens: {response.usage_metadata.prompt_token_count}\nResponse tokens: {response.usage_metadata.candidates_token_count}")
	return 0

if __name__ == "__main__":
	if len(sys.argv) < 2:
		print("error: missing prompt")
		sys.exit(1)
	verbose_check = sys.argv[len(sys.argv)-1]
	print(f"{verbose_check}")
	if sys.argv[len(sys.argv)-1] == "--verbose":
		prompt = " ".join(sys.argv[1:len(sys.argv)-1])
		main(prompt, True)
	else:
		prompt = " ".join(sys.argv[1:])
		main(prompt, False)
