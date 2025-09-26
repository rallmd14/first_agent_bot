import os
from config import MAX_CHARS
import subprocess
from google.genai import types

schema_get_files_info = types.FunctionDeclaration(
    name="get_files_info",
    description="Lists files in the specified directory along with their sizes, constrained to the working directory.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "directory": types.Schema(
                type=types.Type.STRING,
                description="The directory to list files from, relative to the working directory. If not provided, lists files in the working directory itself.",
            ),
        },
    ),
)

schema_get_file_content = types.FunctionDeclaration(
    name="get_file_content",
    description="Lists file content, constrained to the working directory.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "file_path": types.Schema(
                type=types.Type.STRING,
                description="The file that is retrieved that gets its content displayed to the user, relative to the working directory. If not provided, errors out.",
            ),
        },
    ),
)

schema_run_python_file = types.FunctionDeclaration(
    name="run_python_file",
    description="Runs a python program, constrained to the working directory.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "file_path": types.Schema(
                type=types.Type.STRING,
                description="The python file that will get run, relative to the working directory. If not provided, errors out.",
            ), 
        },
    ),
)

schema_write_file = types.FunctionDeclaration(
    name="write_file",
    description="Writes a file with the given output of an interaction with AI agent, constrained to the working directory.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "file_path": types.Schema(
                type=types.Type.STRING,
                description="The file that will be created, relative to the working directory. If not provided, errors out.",
            ), "content": types.Schema(
		type=types.Type.STRING,
		description="The content that will inevitably make its way into the specified file output",
		),
        },
    ),
)

def get_files_info(working_directory, directory="."):
	full_path_to_directory = os.path.join(working_directory, directory)
	abs_path_to_directory = os.path.abspath(full_path_to_directory)
	if not abs_path_to_directory.startswith(os.path.abspath(working_directory)):
		return f'Error: Cannot list "{directory}" as it is outside the permitted working directory'
	if not os.path.isdir(abs_path_to_directory):
		return f'Error: "{directory}" is not a directory'
	output_string_list = []
	try:
		for item in os.listdir(abs_path_to_directory):
			file_size = os.path.getsize(os.path.join(abs_path_to_directory, item))
			is_dir = os.path.isdir(os.path.join(abs_path_to_directory, item))
			output_string_list.append(f"- {item}: file_size={file_size} bytes, is_dir={is_dir}")
		output_string = "\n".join(output_string_list)
		return output_string
	except Exception as e:
		return f"Error: {e}"

def get_file_content(working_directory, file_path):
	abs_path_to_directory = os.path.abspath(working_directory)
	new_file_path = os.path.join(working_directory, file_path)
	abs_path_to_file = os.path.abspath(new_file_path)
	if not abs_path_to_file.startswith(abs_path_to_directory):
		return f'Error: Cannot read "{file_path}" as it is outside the permitted working directory'
	if not os.path.isfile(abs_path_to_file):
		return f'Error: File not found or is not a regular file: "{file_path}"'
	try:
		with open(abs_path_to_file, "r") as f:
			file_content_string = f.read(MAX_CHARS+1)
		if len(file_content_string) > MAX_CHARS:
			file_content_string = file_content_string[:MAX_CHARS] + f"[...File '{file_path}' truncated at {MAX_CHARS} characters]"
		return file_content_string
	except Exception as e:
		return f"Error: {e}"

def write_file(working_directory, file_path, content):
	abs_path_to_directory = os.path.abspath(working_directory)
	new_file_path = os.path.join(working_directory, file_path)
	abs_path_to_file = os.path.abspath(new_file_path)
	if not abs_path_to_file.startswith(abs_path_to_directory):
		return f'Error: Cannot write to "{file_path}" as it is outside the permitted working directory'
	file_path_list = abs_path_to_file.split("/")
	file_path_check = "/"
	for i in range(0, len(file_path_list)-1):
		file_path_check += file_path_list[i] + "/"
	if not os.path.exists(file_path_check):
		os.makedirs(file_path_check)
	try:
		with open(abs_path_to_file, "w") as f:
			f.write(content)
		return f'Successfully wrote to "{file_path}" ({len(content)} characters written)'
	except Exception as e:
		return f"Error: {e}"

def run_python_file(working_directory, file_path, arg=[]):
	abs_path_to_directory = os.path.abspath(working_directory)
	new_file_path = os.path.join(working_directory, file_path)
	abs_path_to_file = os.path.abspath(new_file_path)
	if not abs_path_to_file.startswith(abs_path_to_directory):
		return f'Error: Cannot execute "{file_path}" as it is outside the permitted working directory'
	if not os.path.exists(abs_path_to_file):
		return f'Error: File "{file_path}" not found.'
	if not abs_path_to_file.endswith(".py"):
		return f'Error: "{file_path}" is not a Python file.'
	try:
		list_of_args = ["python"]
		list_of_args.append(abs_path_to_file)
		for item in arg:
			list_of_args.append(item)
		result = subprocess.run(list_of_args, timeout = 30, capture_output = True, cwd=abs_path_to_directory, text = True)
		if result.returncode != 0:
			return f'STDOUT: {result.stdout} STDERR: {result.stderr} Process exited with code {result.returncode}'
		elif result.stdout is None:
			return "No output produced."
		else:
			return f'STDOUT: {result.stdout} STDERR: {result.stderr}'
	except Exception as e:
		return f"Error: executing Python file: {e}"

def call_function(function_call_part, verbose=False):
	kwargs = dict(function_call_part.args)
	kwargs["working_directory"] = "./calculator"
	wd = kwargs.pop("working_directory", "./calculator")
	if function_call_part.name != "get_files_info":
		file_path = kwargs.pop("file_path", None)

	if verbose:
		print(f"Calling function: {function_call_part.name}({function_call_part.args})")
	else:
		print(f" - Calling function: {function_call_part.name}")
	match function_call_part.name:
		case "write_file":
			content = kwargs.pop("content")
			function_result = write_file(working_directory = wd, file_path=file_path, content=content)
		case "run_python_file":
			cli_args = kwargs.pop("args","")
			function_result = run_python_file(working_directory=wd, file_path=file_path, arg=cli_args, **kwargs)
		case "get_file_content":
			function_result = get_file_content(working_directory=wd, file_path=file_path)
		case "get_files_info":
			directory = kwargs.pop("directory", ".")
			function_result = get_files_info(working_directory=wd, directory = directory)
		case __:
			return types.Content(role="tool", parts=[types.Part.from_function_response(name=function_call_part.name,response={"error": f"Unknown function: {function_call_part.name}"},)],)
	return types.Content(role="tool", parts=[types.Part.from_function_response(name=function_call_part.name,response={"result": function_result},)],)
