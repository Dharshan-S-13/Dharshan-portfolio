import google.generativeai as genai
import config
import json
import re

# Configure Google Gemini API if a key is provided
if not config.MOCK_AI_MODE:
    try:
        genai.configure(api_key=config.GEMINI_API_KEY)
    except Exception as e:
        print(f"Warning: Failed to configure Gemini API client: {e}")
        config.MOCK_AI_MODE = True

def generate_explanation_and_correction(code, error_type, error_message, line_number):
    """
    Calls Gemini API to explain the code error and suggest corrected code.
    If in mock mode, returns pre-defined high-quality beginner-friendly answers.
    """
    if config.MOCK_AI_MODE:
        return get_mock_explanation(code, error_type, error_message, line_number)

    try:
        # We use the standard gemini-2.5 model or similar
        model = genai.GenerativeModel("gemini-1.5-flash")
        
        prompt = f"""
You are an encouraging, supportive AI programming tutor helping a beginner college student.
The student has submitted some Python code that caused an error.

--- STUDENT CODE ---
{code}
--- END CODE ---

--- ERROR DETAILS ---
Error Type: {error_type}
Original Message: {error_message}
Line Number: {line_number}
---------------------

Please analyze this error and provide:
1. A beginner-friendly explanation. Explain:
   - What went wrong?
   - Why did it happen?
   - Which line caused the problem?
   - How can the student fix it?
   Use bold text or lists to make it very easy to read. Do not use advanced jargon.
2. A corrected version of the code. Provide ONLY the complete corrected script.
3. Identify the core learning concept tag. Choose the most appropriate tag from this list:
   - "Syntax Errors" (for general syntax syntax errors, typos)
   - "Python Indentation" (for indentation issues)
   - "Variables and Scope" (for NameError or local scope issues)
   - "Data Types" (for TypeError, ValueError, KeyError, AttributeError)
   - "Lists and Indexing" (for IndexError)
   - "Loops and Conditions" (for ZeroDivisionError or loop conditions)

You must respond ONLY with a JSON object in this format:
{{
  "explanation": "Your explanation here. Keep paragraphs short and friendly.",
  "corrected_code": "The complete corrected python code here.",
  "concept_tag": "One of the concept tags listed above"
}}
"""
        response = model.generate_content(
            prompt,
            generation_config={"response_mime_type": "application/json"}
        )
        
        result = json.loads(response.text.strip())
        return {
            "explanation": result.get("explanation", "Could not generate explanation."),
            "corrected_code": result.get("corrected_code", code),
            "concept_tag": result.get("concept_tag", "Syntax Errors")
        }
    except Exception as e:
        print(f"Gemini API Error: {e}. Falling back to offline mode.")
        return get_mock_explanation(code, error_type, error_message, line_number)

def generate_chat_reply(code, error_type, error_message, chat_history, new_message):
    """
    Generates a conversational reply to student follow-up questions.
    """
    if config.MOCK_AI_MODE:
        return get_mock_chat_reply(error_type, new_message)

    try:
        model = genai.GenerativeModel("gemini-1.5-flash")
        
        # Build chat history context
        history_context = ""
        for msg in chat_history:
            role_label = "Student" if msg["role"] == "user" else "Tutor"
            history_context += f"{role_label}: {msg['message']}\n"
            
        prompt = f"""
You are an encouraging, supportive AI programming tutor helping a beginner college student.
The student is asking a follow-up question about an error they encountered.

--- ORIGINAL CODE ---
{code}
--- ERROR DETAILS ---
Error: {error_type}: {error_message}
---------------------

--- CONVERSATION HISTORY ---
{history_context}
----------------------------

Student's New Question: "{new_message}"

Please respond directly to the student's question in a supportive, educational manner. Help them understand the concept rather than just giving away answers. Keep your response brief, clear, and beginner-friendly.
"""
        response = model.generate_content(prompt)
        return response.text.strip()
    except Exception as e:
        print(f"Gemini Chat Error: {e}. Falling back to offline mode.")
        return get_mock_chat_reply(error_type, new_message)

# ----------------------------------------------------
# RULE-BASED OFFLINE SIMULATIONS (MOCKS)
# ----------------------------------------------------
def get_mock_explanation(code, error_type, error_message, line_number):
    """Generates standard learning recommendations and explanations offline."""
    if error_type == "IndentationError":
        return {
            "explanation": (
                "**What went wrong?**<br>"
                "Python uses spaces (indentation) to group statements together. The code was not indented properly.<br><br>"
                "**Why did it happen?**<br>"
                f"On line {line_number}, Python expected an indented block (usually 4 spaces) after defining a function or block, but found a line that starts too early.<br><br>"
                "**How to fix it:**<br>"
                "Add 4 spaces (or press the TAB key once) at the beginning of the line inside your function block."
            ),
            "corrected_code": code.replace("print(", "    print("),
            "concept_tag": "Python Indentation"
        }
    elif error_type == "NameError":
        # Guess variable name
        var_name = "variable"
        match = re.search(r"name '(\w+)' is not defined", error_message)
        if match:
            var_name = match.group(1)
        return {
            "explanation": (
                "**What went wrong?**<br>"
                f"You used a variable named `{var_name}`, but Python doesn't know what that is yet!<br><br>"
                "**Why did it happen?**<br>"
                "Variables must be defined (created) by assigning them a value (e.g. `x = 5`) before you try to use or print them. If there's a typo in the name, this error also happens.<br><br>"
                "**How to fix it:**<br>"
                f"Define `{var_name}` with a value before line {line_number or 1}, or check for spelling typos."
            ),
            "corrected_code": f"{var_name} = \"some value\"\n" + code,
            "concept_tag": "Variables and Scope"
        }
    elif error_type == "TypeError":
        return {
            "explanation": (
                "**What went wrong?**<br>"
                "You tried to perform an action on data types that don't match (like adding a word and a number together).<br><br>"
                "**Why did it happen?**<br>"
                "Python does not automatically combine different types (like String and Integer). For example, `\"Age: \" + 20` causes a TypeError.<br><br>"
                "**How to fix it:**<br>"
                "Convert the number to a string using `str()` (e.g., `str(20)`) or adjust your math operators."
            ),
            "corrected_code": code, # Return code as-is if unsure
            "concept_tag": "Data Types"
        }
    elif error_type == "IndexError":
        return {
            "explanation": (
                "**What went wrong?**<br>"
                "You tried to look up an item in a list using an index number, but that index doesn't exist.<br><br>"
                "**Why did it happen?**<br>"
                "In Python, list indexes start counting at 0. If a list has 3 items, the available positions are 0, 1, and 2. Asking for index 3 triggers this IndexError.<br><br>"
                "**How to fix it:**<br>"
                "Check the size of your list using `len(your_list)` and ensure the index is smaller than the list length."
            ),
            "corrected_code": code,
            "concept_tag": "Lists and Indexing"
        }
    elif error_type == "ZeroDivisionError":
        return {
            "explanation": (
                "**What went wrong?**<br>"
                "You tried to divide a number by zero, which is mathematically impossible!<br><br>"
                "**Why did it happen?**<br>"
                "Python cannot calculate divisions where the denominator evaluates to 0.<br><br>"
                "**How to fix it:**<br>"
                "Add an `if` conditional check to make sure the denominator variable is not zero before dividing."
            ),
            "corrected_code": code,
            "concept_tag": "Loops and Conditions"
        }
    else:
        # Default fallback
        return {
            "explanation": (
                f"**What went wrong?**<br>"
                f"Your code raised a `{error_type}` during analysis.<br><br>"
                f"**Original message:** `{error_message}`<br><br>"
                "**How to fix it:**<br>"
                "Review the statement causing this issue, check for typos, and ensure proper types are used."
            ),
            "corrected_code": code,
            "concept_tag": "Syntax Errors"
        }

def get_mock_chat_reply(error_type, new_message):
    """Simulates conversational helper offline."""
    msg_lower = new_message.lower()
    if "why" in msg_lower:
        return "This error occurs because Python evaluates code line-by-line. If it encounters a symbol, variable name, or indentation that doesn't follow standard rules, it stops running immediately to prevent unpredictable behavior."
    elif "example" in msg_lower:
        if error_type == "IndentationError":
            return "Here is a quick example of correct vs incorrect indentation:\n\n```python\n# INCORRECT\ndef hello():\nprint(\"Hi\") # IndentationError\n\n# CORRECT\ndef hello():\n    print(\"Hi\") # Clean and works!\n```"
        elif error_type == "NameError":
            return "Here is a quick example of a definition fix:\n\n```python\n# INCORRECT\nprint(score) # NameError: score not defined\n\n# CORRECT\nscore = 100\nprint(score) # Works!\n```"
        else:
            return "Sure! Try checking the data types or variables used on the line listed in the error panel. Make sure they are declared before they are accessed."
    elif "fix" in msg_lower or "how" in msg_lower:
        return "To fix it, look at the line number in the panel, find where that line begins, and make sure it has correct spacing, spelling, and is defined earlier in the file."
    else:
        return "I am here to help you learn! Try asking me 'Give me another example' or 'Why did this happen?' for detailed walkthroughs."
