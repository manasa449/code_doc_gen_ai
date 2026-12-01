import json
from main import app

def test_generate_endpoint():
    client = app.test_client()
    payload = {
        "user_prompt": "Explain this code",
        "program_code": "print('hello')"
    }
    response = client.post("/generate", 
                           data=json.dumps(payload),
                           content_type='application/json')
    
    assert response.status_code == 200
    data = response.get_json()
    assert data["user_prompt"] == "Explain this code"
    assert data["program_code"] == "print('hello')"
    print("Verification Successful: Response matches request payload.")

if __name__ == "__main__":
    test_generate_endpoint()
