import requests
import re
from flask import Flask, jsonify, request

app = Flask(__name__)

# Global list to store created VM IDs (Network Service instances)
vm_ids = []

# Function to get the bearer token
def get_bearer_token():
    url = 'https://OSM IP: OSM Port/osm/admin/v1/tokens'
    headers = {'Content-Type': 'application/json'}
    data = {
        "username": "admin",
        "password": "admin",
        "project_id": "admin"
    }

    # Make the POST request to get the bearer token
    response = requests.post(url, headers=headers, json=data, verify=False)

    if response.status_code == 200:
        print("Response content:", response.text)

        # Use regex to extract the value of 'id'
        match = re.search(r'id:\s*([a-zA-Z0-9_-]+)', response.text)
        if match:
            bearer_tok = match.group(1)
            return bearer_tok
        else:
            print("Failed to find the 'id' in the response.")
            return None
    else:
        print(f"Request failed with status code: {response.status_code}")
        return None

# Function to instantiate a VM using the id of the VM
def instantiate_vm(bearer_tok, vm_name, vm_id):
    url = f"https://OSM IP: OSM Port/osm/nslcm/v1/ns_instances/{vm_id}/instantiate"
    headers = {
        "accept": "application/json",
        "Authorization": f"Bearer {bearer_tok}",
        "Content-Type": "application/json"
    }
    payload = {
        "nsName": vm_name,
        "nsdId": "ad482d19-4f3d-48ba-8e47-67faf618828e",
        "vimAccountId": "f267a234-2dec-4e10-a4b9-9f1b8a94e0de",
        "nsDescription": f"Creating {vm_name} via code when a post request is sent to /osm.",
        "additionalParamsForNs": {"additionalProp1": {}}
    }

    # Send the instantiation request
    response = requests.post(url, headers=headers, json=payload, verify=False)

    return response

# Function to terminate the NS instance
def terminate_vm(bearer_tok, vm_id):
    url = f"https://OSM IP: OSM Port/osm/nslcm/v1/ns_instances/{vm_id}/terminate"
    headers = {
        "accept": "application/json",
        "Authorization": f"Bearer {bearer_tok}",
        "Content-Type": "application/json"
    }
    payload = {
        "timeout_ns_terminate": 100,
        "autoremove": True,
        "skip_terminate_primitives": True
    }

    # Send the termination request
    response = requests.post(url, headers=headers, json=payload, verify=False)

    return response

# Function to delete the NS instance
def delete_vm(bearer_tok, vm_id):
    url = f"https://OSM IP: OSM Port/osm/nslcm/v1/ns_instances/{vm_id}"
    headers = {
        "accept": "application/json",
        "Authorization": f"Bearer {bearer_tok}"
    }

    # Send the deletion request
    response = requests.delete(url, headers=headers, verify=False)

    return response

# Route to handle /osm_create request
@app.route('/osm_create', methods=['POST'])
def osm_create():
    # Get the bearer token
    bearer_tok = get_bearer_token()
    if not bearer_tok:
        return jsonify({"error": "Failed to get bearer token"}), 500

    # Prepare the VM creation requests (Hardcoded for VM1 and VM2)
    vms = [
        {
            "nsName": "VM1_APP1",
            "nsdId": "ad482d19-4f3d-48ba-8e47-67faf618828e",
            "vimAccountId": "f267a234-2dec-4e10-a4b9-9f1b8a94e0de",
            "nsDescription": "Creating First VM via code for VM1."
        },
        {
            "nsName": "VM2_APP2",
            "nsdId": "ad482d19-4f3d-48ba-8e47-67faf618828e",
            "vimAccountId": "f267a234-2dec-4e10-a4b9-9f1b8a94e0de",
            "nsDescription": "Creating Second VM via code for VM2."
        }
    ]

    # List to hold the responses for each VM creation request
    results = []

    # Loop through each hardcoded VM and create it
    for vm in vms:
        # Prepare the second POST request to /osm/nslcm/v1/ns_instances for each VM
        url = "https://OSM IP: OSM Port/osm/nslcm/v1/ns_instances"
        headers = {
            "accept": "application/json",
            "Authorization": f"Bearer {bearer_tok}",
            "Content-Type": "application/json"
        }

        # Payload for the VM
        payload = {
            "nsName": vm["nsName"],
            "nsdId": vm["nsdId"],
            "vimAccountId": vm["vimAccountId"],
            "nsDescription": vm["nsDescription"],
            "additionalParamsForNs": {"additionalProp1": {}}
        }

        # Send the second POST request for each VM
        response = requests.post(url, headers=headers, json=payload, verify=False)

        # Append the result of each VM creation
        if response.status_code == 201:
            vm_id = response.json()["id"]
            results.append({"status": "Success wait for 1 minutes before proceeding as VM is being setup for you", "vm": vm["nsName"], "id": vm_id, "details": response.json()})

            # Store the VM ID in the global list (vm_ids)
            vm_ids.append(vm_id)

            # Now instantiate the VM
            instantiate_response = instantiate_vm(bearer_tok, vm["nsName"], vm_id)
            if instantiate_response.status_code == 202:
                results[-1]["instantiate_status"] = "success"
            else:
                results[-1]["instantiate_status"] = "failed"
                results[-1]["instantiate_error"] = instantiate_response.text
        else:
            results.append({"status": "failed", "vm": vm["nsName"], "error": response.text})

    # Return the results for all VM creation and instantiation requests
    return jsonify(results), 200

# Route to handle /osm_delete request
@app.route('/osm_delete', methods=['DELETE'])
def osm_delete():
    global vm_ids  # Use the global vm_ids list to access created VM IDs
    # Get the bearer token
    bearer_tok = get_bearer_token()
    if not bearer_tok:
        return jsonify({"error": "Failed to get bearer token"}), 500

    if not vm_ids:
        return jsonify({"error": "No VMs created yet to delete"}), 400

    # Process each VM in the vm_ids list
    results = []
    for vm_id in vm_ids:
        # Terminate the VM (NS instance)
        terminate_response = terminate_vm(bearer_tok, vm_id)
        if terminate_response.status_code == 202:
            # After termination, delete the VM (NS instance)
            delete_response = delete_vm(bearer_tok, vm_id)
            if delete_response.status_code == 204:
                results.append({"vm_id": vm_id, "status": "terminated and deleted"})
            else:
                results.append({"vm_id": vm_id, "status": "failed to delete", "error": delete_response.text})
        else:
            results.append({"vm_id": vm_id, "status": "failed to terminate", "error": terminate_response.text})

    # Clear the vm_ids list after deletion
    vm_ids.clear()

    return jsonify(results), 200

# Run the Flask app
if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5001)

