import http.client
import json
import time
import sys

def wait_for_server(host, port, retries=10, delay=1):
    for i in range(retries):
        try:
            conn = http.client.HTTPConnection(host, port)
            conn.request("GET", "/")
            response = conn.getresponse()
            if response.status == 200:
                print("Server is up!")
                conn.close()
                return True
        except Exception as e:
            print(f"Waiting for server... ({i+1}/{retries})")
            time.sleep(delay)
    return False

def test_api():
    host = "localhost"
    port = 8000
    conn = http.client.HTTPConnection(host, port)
    
    headers = {"Content-type": "application/json"}
    
    # 1. Create Project
    print("\n--- Testing Create Project ---")
    project_data = {
        "name": "Test Project",
        "description": "A project for testing",
        "start_date": "2023-01-01",
        "end_date": "2023-12-31",
        "status": "Active"
    }
    conn.request("POST", "/projects/", json.dumps(project_data), headers)
    response = conn.getresponse()
    data = response.read().decode()
    print(f"Status: {response.status}")
    print(f"Response: {data}")
    
    if response.status != 200:
        print("Failed to create project")
        return False
        
    project = json.loads(data)
    project_id = project["id"]
    
    # 2. Create Task
    print("\n--- Testing Create Task ---")
    task_data = {
        "title": "Test Task",
        "description": "A task for testing",
        "status": "Pending",
        "project_id": project_id
    }
    conn.request("POST", "/tasks/", json.dumps(task_data), headers)
    response = conn.getresponse()
    data = response.read().decode()
    print(f"Status: {response.status}")
    print(f"Response: {data}")
    
    if response.status != 200:
        print("Failed to create task")
        return False

    task = json.loads(data)
    task_id = task["id"]

    # 3. List Projects
    print("\n--- Testing List Projects ---")
    conn.request("GET", "/projects/", headers=headers)
    response = conn.getresponse()
    data = response.read().decode()
    print(f"Status: {response.status}")
    print(f"Response: {data}")
    
    if response.status != 200:
        print("Failed to list projects")
        return False

    # 4. List Tasks
    print("\n--- Testing List Tasks ---")
    conn.request("GET", f"/tasks/?project_id={project_id}", headers=headers)
    response = conn.getresponse()
    data = response.read().decode()
    print(f"Status: {response.status}")
    print(f"Response: {data}")

    if response.status != 200:
        print("Failed to list tasks")
        return False

    # 5. Delete Task
    print("\n--- Testing Delete Task ---")
    conn.request("DELETE", f"/tasks/{task_id}", headers=headers)
    response = conn.getresponse()
    response.read() # Consume response body
    print(f"Status: {response.status}")
    if response.status != 200:
        print("Failed to delete task")
        return False

    # 6. Delete Project
    print("\n--- Testing Delete Project ---")
    conn.request("DELETE", f"/projects/{project_id}", headers=headers)
    response = conn.getresponse()
    print(f"Status: {response.status}")
    if response.status != 200:
        print("Failed to delete project")
        return False

    conn.close()
    return True

if __name__ == "__main__":
    if not wait_for_server("localhost", 8000):
        print("Server failed to start")
        sys.exit(1)
        
    if test_api():
        print("\nAll tests passed!")
        sys.exit(0)
    else:
        print("\nSome tests failed!")
        sys.exit(1)
