import requests
from concurrent.futures import ThreadPoolExecutor

URL = "http://127.0.0.1:8000/api/v1/quotes/Q-1001/send"


def submit_quote():
    response = requests.post(URL)
    return response.status_code, response.json()


with ThreadPoolExecutor(max_workers=2) as executor:
    results = list(executor.map(
        lambda _: submit_quote(),
        range(2)
    ))

for result in results:
    print(result)