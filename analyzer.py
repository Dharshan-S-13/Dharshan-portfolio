import ast
import traceback

def analyze_syntax(code):
    """
    Parses Python code statically without executing it.
    Detects SyntaxError, IndentationError, and TabError.
    
    Returns:
        dict: A dictionary containing validation status, error types, lines, and tags.
    """
    try:
        ast.parse(code)
        return {
            "status": "success",
            "error_type": None,
            "error_message": None,
            "line_number": None,
            "offset": None,
            "concept_tag": None
        }
    except IndentationError as ie:
        # Indentation errors (subclass of SyntaxError)
        return {
            "status": "error",
            "error_type": type(ie).__name__, # "IndentationError", "TabError", etc.
            "error_message": ie.msg,
            "line_number": ie.lineno,
            "offset": ie.offset,
            "concept_tag": "Python Indentation"
        }
    except SyntaxError as se:
        # Standard syntax errors (e.g., missing colons, invalid syntax)
        # We classify name/attribute typos or syntax issues
        return {
            "status": "error",
            "error_type": "SyntaxError",
            "error_message": se.msg,
            "line_number": se.lineno,
            "offset": se.offset,
            "concept_tag": "Syntax Errors"
        }
    except Exception as e:
        # Catch-all fallback
        return {
            "status": "error",
            "error_type": type(e).__name__,
            "error_message": str(e),
            "line_number": getattr(e, 'lineno', 1),
            "offset": getattr(e, 'offset', 0),
            "concept_tag": "Syntax Errors"
        }
