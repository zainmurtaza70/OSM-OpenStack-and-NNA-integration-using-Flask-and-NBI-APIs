import requests
import re

# URL and payload
url = 'https://OSM IP: OSM Port/osm/admin/v1/tokens'
headers = {'Content-Type': 'application/json'}
data = {
    "username": "admin",
    "password": "admin",
    "project_id": "admin"
}

# Make the POST request with SSL verification disabled
response = requests.post(url, headers=headers, json=data, verify=False)

# Check if the request was successful
if response.status_code == 200:
    # Print the raw response content for debugging
    print("Response content:", response.text)

    # Use regex to extract the value of 'id'
    match = re.search(r'id:\s*([a-zA-Z0-9_-]+)', response.text)
    if match:
        bearer_tok = match.group(1)
        print("Bearer Token:", bearer_tok)
    else:
        print("Failed to find the 'id' in the response.")
else:
    print(f"Request failed with status code: {response.status_code}")

