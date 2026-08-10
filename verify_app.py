import urllib.request
import urllib.error
import json

BASE_URL = "http://127.0.0.1:5000"

def test_endpoint(path, data=None):
    url = f"{BASE_URL}{path}"
    req_data = None
    headers = {}
    
    if data is not None:
        req_data = json.dumps(data).encode("utf-8")
        headers = {"Content-Type": "application/json"}
        
    req = urllib.request.Request(url, data=req_data, headers=headers, method="GET" if data is None else "POST")
    
    try:
        with urllib.request.urlopen(req) as response:
            res_body = response.read().decode("utf-8")
            return response.status, json.loads(res_body) if "json" in response.headers.get("Content-Type", "") else res_body
    except urllib.error.HTTPError as e:
        res_body = e.read().decode("utf-8")
        try:
            return e.code, json.loads(res_body)
        except Exception:
            return e.code, res_body

def run_tests():
    print("--- STARTING WEB APP ENDPOINT TESTS ---")
    
    # 1. Test homepage
    try:
        status, body = test_endpoint("/")
        print(f"[SUCCESS] Homepage fetched. Status: {status}")
    except Exception as e:
        print(f"[FAIL] Homepage: {e}")
        return

    # 2. Test analyze syntax error code
    bad_syntax_code = """def my_func()
    print("missing colon")
"""
    status, result = test_endpoint("/api/analyze", {"code": bad_syntax_code, "language": "python"})
    if status == 200 and result.get("status") == "error":
        print(f"[SUCCESS] Code analysis successfully detected syntax error! Error Type: {result.get('error_type')}, Concept: {result.get('concept_tag')}")
        submission_id = result.get("submission_id")
    else:
        print(f"[FAIL] Syntax error test: Code {status}, Result: {result}")
        return

    # 3. Test analyze runtime error code
    runtime_error_code = """x = 5
y = 0
result = x / y
"""
    status, result = test_endpoint("/api/analyze", {"code": runtime_error_code, "language": "python"})
    if status == 200 and result.get("status") == "error":
        print(f"[SUCCESS] Code analysis successfully detected ZeroDivisionError! Error Type: {result.get('error_type')}, Concept: {result.get('concept_tag')}")
    else:
        print(f"[FAIL] Runtime error test: Code {status}, Result: {result}")
        return

    # 4. Test analyze clean code
    clean_code = """def add(a, b):
    return a + b

print(add(2, 3))
"""
    status, result = test_endpoint("/api/analyze", {"code": clean_code, "language": "python"})
    if status == 200 and result.get("status") == "success":
        print(f"[SUCCESS] Clean code executed safely. Output: {result.get('output').strip()}")
    else:
        print(f"[FAIL] Clean code test: Code {status}, Result: {result}")
        return

    # 5. Test follow-up chat message
    status, chat_res = test_endpoint("/api/chat", {"submission_id": submission_id, "message": "Why is a colon required?"})
    if status == 200 and "reply" in chat_res:
        print(f"[SUCCESS] Chat follow-up working! Reply length: {len(chat_res['reply'])} characters.")
    else:
        print(f"[FAIL] Chat follow-up test: Code {status}, Result: {chat_res}")
        return

    # 6. Test Dashboard stats
    status, stats = test_endpoint("/api/dashboard")
    if status == 200 and "total_submissions" in stats:
        print(f"[SUCCESS] Dashboard stats read successfully: Submissions={stats['total_submissions']}, Errors={stats['total_errors']}, Weaknesses Count={len(stats['weaknesses'])}")
    else:
        print(f"[FAIL] Dashboard test: Code {status}, Result: {stats}")
        return

    # 7. Test History items
    status, history = test_endpoint("/api/history")
    if status == 200 and "history" in history:
        print(f"[SUCCESS] History endpoint read successfully: Submissions count={len(history['history'])}")
    else:
        print(f"[FAIL] History test: Code {status}, Result: {history}")
        return

    print("--- ALL BACKEND ENDPOINTS VERIFIED & WORK CORRECTLY! ---")

if __name__ == "__main__":
    run_tests()
