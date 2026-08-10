import subprocess
import os
import re
import sys

# A list of disallowed modules and functions to enforce basic static isolation
DANGEROUS_PATTERNS = [
    (r"\bimport\s+(os|sys|subprocess|socket|shutil|requests|urllib|builtins|importlib|ctypes|pty)\b", "Importing system or network modules is disabled."),
    (r"\bfrom\s+(os|sys|subprocess|socket|shutil|requests|urllib|builtins|importlib|ctypes|pty)\b", "Importing system or network modules is disabled."),
    (r"\b(eval|exec|open|compile|__import__)\b", "Dynamic execution and file operations are disabled."),
]

def run_code_safely(code):
    """
    Executes student code in a sandboxed subprocess.
    Enforces security checks, limits execution time, and captures runtime errors.
    
    Returns:
        dict: Result status, output, or error details (type, message, line number).
    """
    # 1. Pre-execution static security checks
    for pattern, warning in DANGEROUS_PATTERNS:
        if re.search(pattern, code):
            return {
                "status": "error",
                "error_type": "SecurityRestrictionError",
                "error_message": f"Security Alert: {warning}",
                "line_number": 1,
                "concept_tag": "System Security & Sandboxing"
            }
            
    # 2. Write code to a temporary run file in the current directory
    temp_filename = "_temp_student_code.py"
    with open(temp_filename, "w", encoding="utf-8") as f:
        f.write(code)
        
    try:
        # 3. Run code in subprocess
        # -I (isolated mode): ignores environment variables and user site-packages
        # -S: skips importing site module on startup (disables custom site packages)
        result = subprocess.run(
            [sys.executable, "-I", "-S", temp_filename],
            capture_output=True,
            text=True,
            timeout=2.0 # 2 seconds execution time limit
        )
        
        # Check if the execution had stderr (runtime exception)
        if result.returncode != 0:
            return parse_runtime_error(result.stderr)
            
        return {
            "status": "success",
            "output": result.stdout,
            "error_type": None,
            "error_message": None,
            "line_number": None,
            "concept_tag": None
        }
        
    except subprocess.TimeoutExpired:
        return {
            "status": "error",
            "error_type": "TimeoutError",
            "error_message": "Execution timed out (Max limit: 2 seconds). Your code might contain an infinite loop or wait for inputs.",
            "line_number": None,
            "concept_tag": "Loops and Conditions"
        }
    except Exception as e:
        return {
            "status": "error",
            "error_type": type(e).__name__,
            "error_message": str(e),
            "line_number": None,
            "concept_tag": "Runtime Errors"
        }
    finally:
        # Clean up the temporary file
        if os.path.exists(temp_filename):
            try:
                os.remove(temp_filename)
            except Exception:
                pass

def parse_runtime_error(stderr):
    """
    Parses Python traceback string to extract error type, message, and line number.
    """
    lines = stderr.strip().split("\n")
    if not lines:
        return {
            "status": "error",
            "error_type": "RuntimeError",
            "error_message": "Unknown runtime error occurred.",
            "line_number": None,
            "concept_tag": "Runtime Errors"
        }
    
    # Traceback lines usually end with:
    # File "_temp_student_code.py", line X, in ...
    #   code line
    # ExceptionName: message
    error_type = "RuntimeError"
    error_message = lines[-1]
    line_number = None
    
    # Attempt to extract line number from the traceback
    # Traceback line format: File "_temp_student_code.py", line 4, in <module>
    line_pattern = r'File "[^"]+", line (\d+)'
    for line in reversed(lines):
        match = re.search(line_pattern, line)
        if match:
            line_number = int(match.group(1))
            break
            
    # Attempt to split error name and message
    # e.g., "ZeroDivisionError: division by zero"
    if ":" in lines[-1]:
        parts = lines[-1].split(":", 1)
        error_type = parts[0].strip()
        error_message = parts[1].strip()
        
    # Map to learning topic
    concept_map = {
        "NameError": "Variables and Scope",
        "TypeError": "Data Types",
        "IndexError": "Lists and Indexing",
        "ZeroDivisionError": "Loops and Conditions",
        "KeyError": "Data Types",
        "AttributeError": "Data Types",
        "ModuleNotFoundError": "Syntax Errors"
    }
    concept_tag = concept_map.get(error_type, "Runtime Errors")
    
    return {
        "status": "error",
        "error_type": error_type,
        "error_message": error_message,
        "line_number": line_number,
        "concept_tag": concept_tag
    }
